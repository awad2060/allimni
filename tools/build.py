"""
بيبني التطبيق النهائي www/index.html من الكود الأصلي src/app.html.
- بيحط الخطوط المحلية (www/fonts) بدل خطوط النت
- بيحدّث قائمة الملفات اللي بتشتغل من غير نت في sw.js

الاستخدام (من فولدر tools):  python build.py
أي تعديل في التطبيق يتعمل في src/app.html، وبعدين تشغّل build.py.
"""
import hashlib
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC, WWW = ROOT / "src", ROOT / "www"

body = (SRC / "app.html").read_text(encoding="utf-8")
body = re.sub(r'<meta name="claude:viewport-fit-sides"[^>]*>\s*', "", body)
body = re.sub(r"<title>.*?</title>\s*", "", body, count=1)
body = re.sub(r'<link rel="stylesheet" href="https://fonts\.googleapis\.com[^"]*">',
              '<link rel="stylesheet" href="fonts/fonts.css">', body, count=1)
import json  # noqa: E402
man_file = WWW / "audio" / "manifest.json"
manifest = json.loads(man_file.read_text(encoding="utf-8-sig")) if man_file.exists() else {}
# the clip list goes inside the page, so sounds also work when index.html is opened straight from disk
body = "<script>window.CLIPS_EMBED = " + json.dumps(manifest, ensure_ascii=False) + ";</script>\n" + body
# الأربعون النووية (tools/arbaeen.json from get_arbaeen.py): the source goes on its own line, not inside the text
arb_file = Path(__file__).resolve().parent / "arbaeen.json"
if arb_file.exists():
    arb = json.loads(arb_file.read_text(encoding="utf-8-sig"))
    for it in arb:
        it["text"] = re.sub(r"\s*\((?:رواه|حديث)[^)]*\)\.?", "", it["text"]).strip()
    body = "<script>window.ARBAEEN = " + json.dumps(arb, ensure_ascii=False) + ";</script>\n" + body
# تحفة الأطفال (tools/tuhfa.json from get_tuhfa.py), without the decorative tatweel
tf_file = Path(__file__).resolve().parent / "tuhfa.json"
if tf_file.exists():
    tf = json.loads(tf_file.read_text(encoding="utf-8-sig"))
    for p in tf:
        for v in p["verses"]:
            v["a"], v["b"] = v["a"].replace("ـ", "").strip(), v["b"].replace("ـ", "").strip()
    body = "<script>window.TUHFA = " + json.dumps(tf, ensure_ascii=False) + ";</script>\n" + body
head = (SRC / "head.html").read_text(encoding="utf-8")
tail = (SRC / "tail.html").read_text(encoding="utf-8")
html = head + "\n" + body + "\n" + tail
(WWW / "index.html").write_text(html, encoding="utf-8")

# offline list for the web (PWA) version
files = sorted("./" + p.relative_to(WWW).as_posix() for p in WWW.rglob("*")
               if p.is_file() and p.name not in ("sw.js",) and not p.name.startswith("_"))
version = hashlib.sha1("".join(files).encode() + html.encode()).hexdigest()[:8]
sw = (WWW / "sw.js").read_text(encoding="utf-8")
sw = re.sub(r"const CACHE = '[^']*';", f"const CACHE = 'allimni-{version}';", sw)
sw = re.sub(r"const FILES = \[.*?\];", "const FILES = ['./', " + ", ".join(f"'{f}'" for f in files) + "];", sw, flags=re.S)
(WWW / "sw.js").write_text(sw, encoding="utf-8")
print(f"تم ✅ www/index.html  |  {len(files)} ملف في sw.js  |  إصدار الكاش {version}")
