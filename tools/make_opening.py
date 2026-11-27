"""
بياخد «الافتتاحية» من سكريبت فيديو أم ترتيل ويحطها صوت بداية للتطبيق (www/audio/opening.wav).
بيستخدم الجمل المحفوظة من مشروع الفيديو (من غير ما يصرف رصيد تاني لو الجملة اتعملت قبل كده).

الاستخدام: python make_opening.py
       أو: python make_opening.py "..\\..\\مشروع تعليمي على روح ام ترتيل\\السكريبتات\\عربي\\ع-ت-01 أ ب ت ث.md"
"""
import json
import re
import sys
import wave
from pathlib import Path

HERE = Path(__file__).resolve().parent
AUDIO = HERE.parent / "www" / "audio"
VIDEO = Path(r"D:\مشروع تعليمي على روح ام ترتيل")
sys.path.insert(0, str(VIDEO / "الأدوات"))
import make_audio as m  # noqa: E402

script = Path(sys.argv[1]) if len(sys.argv) > 1 else VIDEO / "السكريبتات" / "عربي" / "ع-ت-01 أ ب ت ث.md"
text = script.read_text(encoding="utf-8-sig")
sec = re.search(r"^##[^\n]*الافتتاحية[^\n]*\n(.*?)(?=^##|\Z)", text, re.S | re.M)
if not sec:
    sys.exit("مش لاقي جزء «الافتتاحية» في السكريبت")
lines = [mm.group(2).strip() for raw in sec.group(1).splitlines()
         if (mm := m.LINE_RE.match(raw)) and mm.group(1) == "صوت" and mm.group(2).strip()]
s = m.load_settings()
vfile = HERE / "voice.json"   # app-specific model (e.g. eleven_v4)
if vfile.exists():
    s["model_id"] = json.loads(vfile.read_text(encoding="utf-8-sig")).get("model_id") or s["model_id"]
print("الموديل:", s["model_id"])
pcm = bytearray(m.silence(0.3))
for ln in lines:
    print("🔊", ln)
    pcm += m.synthesize(ln, s) + m.silence(0.5)
AUDIO.mkdir(parents=True, exist_ok=True)
with wave.open(str(AUDIO / "opening.wav"), "wb") as w:
    w.setnchannels(1)
    w.setsampwidth(2)
    w.setframerate(m.SAMPLE_RATE)
    w.writeframes(bytes(pcm))
man_file = AUDIO / "manifest.json"
man = json.loads(man_file.read_text(encoding="utf-8-sig")) if man_file.exists() else {}
man["ar:__opening"] = "opening.wav"
man_file.write_text(json.dumps(man, ensure_ascii=False, indent=1), encoding="utf-8")
print(f"تم ✅ opening.wav  ({len(pcm) / 2 / m.SAMPLE_RATE:.1f} ثانية)")
