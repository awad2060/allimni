"""
ينزّل «الأربعون النووية» من ويكي مصدر (نص قديم ملك عام) ويطلّع متن كل حديث ومصدره في tools/arbaeen.json
الاستخدام: python get_arbaeen.py
"""
import json
import re
import urllib.parse
import urllib.request
from pathlib import Path

URL = "https://ar.wikisource.org/w/index.php?title=" + urllib.parse.quote("الأربعون_النووية") + "&action=raw"
raw = urllib.request.urlopen(urllib.request.Request(URL, headers={"User-Agent": "allimni-builder/1.0"}), timeout=60).read().decode("utf-8")

ORD = ["الأول", "الثاني", "الثالث", "الرابع", "الخامس", "السادس", "السابع", "الثامن", "التاسع", "العاشر"]
parts = re.split(r"^=+\s*(الحديث[^=\n]*?)\s*=+\s*$", raw, flags=re.M)
items = []
for i in range(1, len(parts), 2):
    title, body = parts[i].strip(), parts[i + 1]
    body = body.split("شرح وفوائد")[0]
    body = re.sub(r"<[^>]+>|\{\{[^}]*\}\}|'''?|\[\[(?:[^|\]]*\|)?([^\]]*)\]\]", r"\1", body)
    body = "\n".join(ln.strip() for ln in body.splitlines() if ln.strip() and not ln.startswith("=")).strip()
    if not body:
        continue
    m = re.search(r"\(\s*(رواه[^)]*|حديث[^)]*)\)\s*\.?\s*$", body.split("\n")[-1])
    src = m.group(1).strip() if m else ""
    items.append({"n": len(items) + 1, "title": title, "text": body, "src": src})

out = Path(__file__).resolve().parent / "arbaeen.json"
out.write_text(json.dumps(items, ensure_ascii=False, indent=1), encoding="utf-8")
print(f"تم: {len(items)} حديث ← {out}")
for it in items:
    print(it["n"], it["title"], "|", it["src"][:60])
