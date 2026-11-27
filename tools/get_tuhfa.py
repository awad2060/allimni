"""
ينزّل متن «تحفة الأطفال والغلمان في تجويد القرآن» للشيخ سليمان الجمزوري (ملك عام) من ويكي مصدر،
ويقسّمه على أبوابه بيت بيت في tools/tuhfa.json
الاستخدام: python get_tuhfa.py
"""
import json
import re
import urllib.parse
import urllib.request
from pathlib import Path

UA = {"User-Agent": "allimni-builder/1.0"}


def get(url):
    return urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60).read().decode("utf-8")


# find the page
api = "https://ar.wikisource.org/w/api.php?action=query&list=search&format=json&srlimit=8&srsearch=" + urllib.parse.quote("تحفة الأطفال الجمزوري")
hits = [h["title"] for h in json.loads(get(api))["query"]["search"]]
print("search:", hits)
title = next((h for h in hits if "تحفة الأطفال" in h), hits[0])
raw = get("https://ar.wikisource.org/w/index.php?title=" + urllib.parse.quote(title.replace(" ", "_")) + "&action=raw")
Path(__file__).with_name("tuhfa_raw.txt").write_text(raw, encoding="utf-8")
print("title:", title, "| chars:", len(raw))
print(raw[:1500])
