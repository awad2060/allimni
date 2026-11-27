"""
محرر أصوات «علّمني» — بيشتغل على جهازك بس (127.0.0.1).
شغّله من «افتح محرر الأصوات.bat» وهيفتح في المتصفح.

- يعرض كل أصوات التطبيق
- تكتب نطق بديل وتجرّب بصوت أم ترتيل (ElevenLabs) قبل ما تحفظ
- أو تسجّل بالمايك / ترفع ملف صوت
- بعد الحفظ بيحدّث www/audio و pronounce.json ويعيد بناء التطبيق
"""
import base64
import hashlib
import json
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

HERE = Path(__file__).resolve().parent
AUDIO = HERE.parent / "www" / "audio"
VOICE_TOOLS = Path(r"D:\مشروع تعليمي على روح ام ترتيل\الأدوات")
sys.path.insert(0, str(VOICE_TOOLS))
import make_audio as m  # noqa: E402

PORT = 8766
SETTINGS = m.load_settings()
LOCK = threading.Lock()
MODELS = ["eleven_v3", "eleven_multilingual_v2", "eleven_flash_v2_5", "eleven_turbo_v2_5"]
CLIPS = json.loads((HERE / "clips.json").read_text(encoding="utf-8-sig"))
KEYS = {c["key"] for c in CLIPS}
PRON_FILE = HERE / "pronounce.json"
MAN_FILE = AUDIO / "manifest.json"


def load(p):
    return json.loads(p.read_text(encoding="utf-8-sig")) if p.exists() else {}


def save_json(p, data):
    p.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")


def tts(text, model):
    url = f"https://api.elevenlabs.io/v1/text-to-speech/{SETTINGS['voice_id']}?output_format=mp3_44100_64"
    body = json.dumps({"text": text, "model_id": model, "voice_settings": SETTINGS["voice_settings"]}).encode("utf-8")
    req = urllib.request.Request(url, data=body, method="POST", headers={
        "xi-api-key": SETTINGS["api_key"], "Content-Type": "application/json", "Accept": "audio/mpeg"})
    try:
        with urllib.request.urlopen(req, timeout=120) as r:
            return r.read()
    except urllib.error.HTTPError as e:
        raise RuntimeError(f"ElevenLabs رجّع خطأ {e.code}: {e.read().decode('utf-8', 'replace')[:300]}")
    except urllib.error.URLError as e:
        raise RuntimeError(f"مش قادر أوصل لـ ElevenLabs (النت؟): {e.reason}")


def rebuild():
    subprocess.run([sys.executable, str(HERE / "build.py")], cwd=str(HERE), capture_output=True)


class H(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def send(self, code, body, ctype="application/json; charset=utf-8"):
        if isinstance(body, (dict, list)):
            body = json.dumps(body, ensure_ascii=False).encode("utf-8")
        elif isinstance(body, str):
            body = body.encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def body(self):
        n = int(self.headers.get("Content-Length") or 0)
        return json.loads(self.rfile.read(n).decode("utf-8") or "{}")

    def do_GET(self):
        u = urllib.parse.urlparse(self.path)
        try:
            if u.path == "/":
                return self.send(200, (HERE / "voice_editor.html").read_bytes(), "text/html; charset=utf-8")
            if u.path == "/api/clips":
                man, pron = load(MAN_FILE), load(PRON_FILE)
                out = []
                for c in CLIPS:
                    p = pron.get(c["key"])
                    out.append({**c, "file": man.get(c["key"]),
                                "say": (p.get("text") if isinstance(p, dict) else p) or "",
                                "model": (p.get("model") if isinstance(p, dict) else "") or ""})
                return self.send(200, {"clips": out, "models": MODELS, "default_model": SETTINGS["model_id"]})
            if u.path.startswith("/audio/"):
                name = Path(urllib.parse.unquote(u.path[7:])).name
                f = AUDIO / name
                if not f.exists():
                    return self.send(404, {"error": "مش موجود"})
                ctype = "audio/mpeg" if f.suffix == ".mp3" else "audio/webm" if f.suffix == ".webm" else "audio/" + f.suffix[1:]
                return self.send(200, f.read_bytes(), ctype)
            self.send(404, {"error": "not found"})
        except Exception as e:  # noqa: BLE001
            self.send(400, {"error": str(e)})

    def do_POST(self):
        u = urllib.parse.urlparse(self.path)
        try:
            data = self.body()
            if u.path == "/api/try":
                text = (data.get("text") or "").strip()
                model = data.get("model") or SETTINGS["model_id"]
                if not text:
                    return self.send(400, {"error": "اكتب النطق الأول"})
                if model not in MODELS:
                    return self.send(400, {"error": "موديل مش معروف"})
                return self.send(200, tts(text, model), "audio/mpeg")
            if u.path == "/api/save":
                key = data.get("key")
                if key not in KEYS:
                    return self.send(400, {"error": "صوت مش معروف"})
                audio = base64.b64decode(data["audio"])
                ext = data.get("ext") or ".mp3"
                if ext not in (".mp3", ".webm", ".ogg", ".wav", ".m4a"):
                    return self.send(400, {"error": "نوع ملف مش مسموح"})
                with LOCK:
                    man, pron = load(MAN_FILE), load(PRON_FILE)
                    old = man.get(key)
                    name = "v" + hashlib.sha1(key.encode("utf-8")).hexdigest()[:12] + "-" + str(int(time.time()))[-6:] + ext
                    (AUDIO / name).write_bytes(audio)
                    man[key] = name
                    if old and old != name and (AUDIO / old).exists() and old not in man.values():
                        (AUDIO / old).unlink()
                    original = next(c["text"] for c in CLIPS if c["key"] == key)
                    say, model = (data.get("say") or "").strip(), data.get("model") or ""
                    if data.get("source") == "tts" and (say and say != original or model and model != SETTINGS["model_id"]):
                        pron[key] = {"text": say or original, "model": model} if model and model != SETTINGS["model_id"] else (say or original)
                    elif data.get("source") == "tts":
                        pron.pop(key, None)
                    else:
                        pron[key] = {"recorded": True}
                    save_json(MAN_FILE, man)
                    save_json(PRON_FILE, pron)
                    rebuild()
                return self.send(200, {"ok": True, "file": name})
            self.send(404, {"error": "not found"})
        except Exception as e:  # noqa: BLE001
            self.send(400, {"error": str(e)})


if __name__ == "__main__":
    srv = ThreadingHTTPServer(("127.0.0.1", PORT), H)
    url = f"http://127.0.0.1:{PORT}/"
    print("محرر الأصوات شغّال على:", url)
    print("سيب الشباك ده مفتوح. اقفله لما تخلّص.")
    threading.Timer(0.8, lambda: webbrowser.open(url)).start()
    srv.serve_forever()
