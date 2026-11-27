"""
ينزّل خطوط التطبيق (Baloo Bhaijaan 2 للعربي وBaloo 2 للإنجليزي، رخصة OFL المفتوحة)
ويحطها جوه www/fonts، عشان التطبيق يشتغل بخطه الصحيح من غير نت.
الاستخدام: python get_fonts.py
"""
import re
import urllib.request
from pathlib import Path

FONTS = Path(__file__).resolve().parent.parent / "www" / "fonts"
CSS_URL = ("https://fonts.googleapis.com/css2?family=Baloo+Bhaijaan+2:wght@500;700;800"
           "&family=Baloo+2:wght@600;800&display=swap")
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0 Safari/537.36"


def get(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": UA}), timeout=60) as r:
        return r.read()


FONTS.mkdir(parents=True, exist_ok=True)
css = get(CSS_URL).decode("utf-8")
n = 0
for url in sorted(set(re.findall(r"url\((https://fonts\.gstatic\.com/[^)]+\.woff2)\)", css))):
    name = "f" + str(abs(hash(url)) % 10**10) + ".woff2"
    name = url.rsplit("/", 1)[-1]
    (FONTS / name).write_bytes(get(url))
    css = css.replace(url, name)
    n += 1
(FONTS / "fonts.css").write_text(css, encoding="utf-8")
print(f"تم: {n} ملف خط في {FONTS}")
