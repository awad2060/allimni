"""
بيعمل صفحة «مراجعة الأصوات.html» فيها كل أصوات التطبيق مقسّمة حسب الجزء، عشان تسمعها وتلاقي الغلط.
الاستخدام: python review_audio.py
"""
import html
import json
from pathlib import Path
from urllib.parse import quote

HERE = Path(__file__).resolve().parent
AUDIO = HERE.parent / "www" / "audio"
clips = json.loads((HERE / "clips.json").read_text(encoding="utf-8-sig"))
manifest = json.loads((AUDIO / "manifest.json").read_text(encoding="utf-8-sig"))

groups = {}
for c in clips:
    groups.setdefault(c["group"], []).append(c)

parts = []
for g, items in groups.items():
    rows = []
    for c in items:
        f = manifest.get(c["key"])
        label = "رسالة الإهداء" if c["text"] == "__dedication" else c["text"]
        player = (f'<audio preload="none" controls src="../www/audio/{quote(f)}"></audio>' if f
                  else '<span class="miss">مفيش صوت</span>')
        rows.append(f'<div class="r"><b dir="auto">{html.escape(label)}</b>{player}</div>')
    parts.append(f'<section><h2>{html.escape(g)} <small>({len(items)})</small> '
                 f'<button onclick="playAll(this)">▶ شغّل الجزء ده</button></h2>{"".join(rows)}</section>')

page = f"""<!doctype html><html lang="ar" dir="rtl"><head><meta charset="utf-8"><title>مراجعة أصوات علّمني</title>
<style>body{{font:18px Tahoma,sans-serif;background:#fff1e6;color:#3a2b4a;max-width:900px;margin:24px auto;padding:0 16px}}
h1{{color:#7b3fe4}}h2{{display:flex;gap:10px;align-items:center;flex-wrap:wrap}}small{{color:#7a6681}}
section{{background:#fffaf6;border-radius:18px;padding:6px 16px 12px;margin:14px 0}}
.r{{display:grid;grid-template-columns:repeat(auto-fill,minmax(250px,1fr));}}
section{{display:block}}.r{{display:flex;align-items:center;justify-content:space-between;gap:10px;border-bottom:1px solid #f0d6c4;padding:4px 0}}
b{{font-size:1.5rem;min-width:90px}}audio{{height:34px}}.miss{{color:#d62839}}
button{{font:700 1rem Tahoma;background:#7b3fe4;color:#fff;border:0;border-radius:10px;padding:6px 12px;cursor:pointer}}
.on{{background:#ffe0cc}}</style></head><body>
<h1>مراجعة أصوات «علّمني»</h1>
<p>اسمع كل جزء. أي مقطع غلط: اكتب نطق بديل له في <code>pronounce.json</code> وشغّل
<code>python make_app_audio.py --redo "المقطع"</code>، أو سجّله من «استوديو الأصوات» في التطبيق.</p>
{"".join(parts)}
<script>
function playAll(btn){{const rows=[...btn.closest('section').querySelectorAll('.r')];let i=0;
const next=()=>{{rows.forEach(r=>r.classList.remove('on'));if(i>=rows.length)return;const r=rows[i++],a=r.querySelector('audio');
if(!a)return next();r.classList.add('on');r.scrollIntoView({{block:'center'}});a.onended=()=>setTimeout(next,500);a.play()}};next()}}
</script></body></html>"""
(HERE / "مراجعة الأصوات.html").write_text(page, encoding="utf-8")
print("تم ✅", HERE / "مراجعة الأصوات.html")
