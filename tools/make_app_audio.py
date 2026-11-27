"""
يولّد كل أصوات تطبيق «علّمني» بصوت أم ترتيل (ElevenLabs)، ويحطها في www/audio
مع ملف manifest.json اللي التطبيق بيقراه.

بيستخدم نفس الإعدادات بتاعة مشروع الفيديوهات:
    D:\\مشروع تعليمي على روح ام ترتيل\\الأدوات\\settings.json

الاستخدام (من فولدر tools):
    python make_app_audio.py --dry-run          يعرض العدد والتكلفة من غير ما يكلّم ElevenLabs
    python make_app_audio.py --only 5           يجرّب أول ٥ مقاطع بس (للسماع قبل الكل)
    python make_app_audio.py                    يعمل كل المقاطع الناقصة
    python make_app_audio.py --group "الحركات: الفتحة"   جزء واحد بس
    python make_app_audio.py --redo "بَ"         يعيد مقطع معيّن

قائمة المقاطع في clips.json (طالعة من التطبيق نفسه).
لو مقطع اتنطق غلط، اكتب له نطق بديل في pronounce.json، مثلاً:
    { "ar:بْ": "أَبْ" }
المقاطع اللي اتعملت قبل كده مبتتعملش تاني، فمبتدفعش عليها تاني.
"""
import argparse
import hashlib
import json
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
AUDIO = HERE.parent / "www" / "audio"
VOICE_TOOLS = Path(r"D:\مشروع تعليمي على روح ام ترتيل\الأدوات")
sys.path.insert(0, str(VOICE_TOOLS))
import make_audio as m  # noqa: E402  (load_settings من مشروع الفيديوهات)

FORMAT = "mp3_44100_64"   # صغير ومناسب للموبايل


def file_name(key: str) -> str:
    return "v" + hashlib.sha1(key.encode("utf-8")).hexdigest()[:12] + ".mp3"


def tts(text: str, s: dict) -> bytes:
    url = f"https://api.elevenlabs.io/v1/text-to-speech/{s['voice_id']}?output_format={FORMAT}"
    body = json.dumps({"text": text, "model_id": s["model_id"], "voice_settings": s["voice_settings"]}).encode("utf-8")
    req = urllib.request.Request(url, data=body, method="POST", headers={
        "xi-api-key": s["api_key"], "Content-Type": "application/json", "Accept": "audio/mpeg"})
    for attempt in range(3):
        try:
            with urllib.request.urlopen(req, timeout=120) as r:
                return r.read()
        except urllib.error.HTTPError as e:
            msg = e.read().decode("utf-8", "replace")
            if e.code == 429 and attempt < 2:
                time.sleep(5)
                continue
            sys.exit(f"ElevenLabs رجّع خطأ {e.code}:\n{msg}")
        except urllib.error.URLError as e:
            sys.exit(f"مش قادر أوصل لـ ElevenLabs (النت؟): {e.reason}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--only", type=int, default=0, help="أول كام مقطع ناقص بس")
    ap.add_argument("--group", default="", help="اسم الجزء زي ما هو في clips.json")
    ap.add_argument("--redo", default="", help="نص مقطع تعيد عمله")
    ap.add_argument("--redo-all", action="store_true", help="يعيد كل المقاطع (مثلاً بعد تغيير الموديل)")
    args = ap.parse_args()

    clips = json.loads((HERE / "clips.json").read_text(encoding="utf-8-sig"))
    clips = [c for c in clips if c["text"] != "__dedication"]   # الإهداء صوت حقيقي، مش متولّد
    pron_file = HERE / "pronounce.json"
    pron = json.loads(pron_file.read_text(encoding="utf-8-sig")) if pron_file.exists() else {}

    AUDIO.mkdir(parents=True, exist_ok=True)
    man_file = AUDIO / "manifest.json"
    manifest = json.loads(man_file.read_text(encoding="utf-8-sig")) if man_file.exists() else {}

    if args.group:
        clips = [c for c in clips if c["group"] == args.group]
    if args.redo:
        clips = [c for c in clips if c["text"] == args.redo]
        for c in clips:
            manifest.pop(c["key"], None)
    if args.redo_all:
        for c in clips:
            manifest.pop(c["key"], None)
    todo = [c for c in clips if not (c["key"] in manifest and (AUDIO / manifest[c["key"]]).exists())]
    if args.only:
        todo = todo[: args.only]

    def spoken(c):   # pronounce.json: "نص" أو {"text": ..., "model": ...} أو {"recorded": true}
        p = pron.get(c["key"], c["text"])
        return (p.get("text") or c["text"]) if isinstance(p, dict) else p

    def model_for(c, s):
        p = pron.get(c["key"])
        return p.get("model") if isinstance(p, dict) and p.get("model") else s["model_id"]

    todo = [c for c in todo if not (isinstance(pron.get(c["key"]), dict) and pron[c["key"]].get("recorded"))]
    chars = sum(len(spoken(c)) for c in todo)
    print(f"المقاطع الناقصة: {len(todo)}  |  الحروف (التكلفة): {chars}")
    if args.dry_run or not todo:
        for c in todo[:40]:
            print("  🔊", spoken(c), "   ", c["group"])
        if len(todo) > 40:
            print(f"  … و{len(todo) - 40} كمان")
        return

    s = m.load_settings()
    vfile = HERE / "voice.json"   # app-specific model (e.g. eleven_v4)
    if vfile.exists():
        s["model_id"] = json.loads(vfile.read_text(encoding="utf-8-sig")).get("model_id") or s["model_id"]
    print("الموديل:", s["model_id"])
    for n, c in enumerate(todo, 1):
        text = spoken(c)
        print(f"[{n}/{len(todo)}] {text}")
        name = file_name(c["key"])
        (AUDIO / name).write_bytes(tts(text, {**s, "model_id": model_for(c, s)}))
        manifest[c["key"]] = name
        man_file.write_text(json.dumps(manifest, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"\nتم ✅  {len(todo)} مقطع في {AUDIO}")


if __name__ == "__main__":
    main()
