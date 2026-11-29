#!/usr/bin/env python3
"""Lädt Brawler-Porträts aus dem Brawl-Stars-Fandom-Wiki (Datei "<Name> Portrait.png"),
schneidet sie quadratisch zu und speichert sie als icons/b/<name>.webp (128 px) für den Schnellmodus.
Aufruf: SSL_CERT_FILE=/root/.ccr/ca-bundle.crt python3 scripts/update_portraits.py [--alle]
Ohne --alle werden nur fehlende Bilder geladen."""
import io, json, os, re, sys, urllib.parse, urllib.request
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "icons", "b")
API = "https://brawlstars.fandom.com/api.php"
UA = {"User-Agent": "draft-coach-portraits/1.0"}

def names():
    src = open(os.path.join(ROOT, "core.js"), encoding="utf-8").read()
    raw = re.search(r"const RAW = `(.*?)`", src, re.S).group(1)
    return [l.split("|")[0].strip() for l in raw.strip().splitlines() if "|" in l]

norm = lambda n: re.sub(r"[^a-z0-9]", "", n.lower())

def get(url):
    return urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60).read()

def main():
    os.makedirs(OUT, exist_ok=True)
    todo = [n for n in names() if "--alle" in sys.argv or not os.path.exists(os.path.join(OUT, norm(n) + ".webp"))]
    miss = []
    for i in range(0, len(todo), 40):
        part = todo[i:i + 40]
        q = {"action": "query", "format": "json", "prop": "imageinfo", "iiprop": "url",
             "titles": "|".join(f"File:{n} Portrait.png" for n in part)}
        d = json.loads(get(API + "?" + urllib.parse.urlencode(q)))
        norm_map = {x["to"]: x["from"] for x in d["query"].get("normalized", [])}
        urls = {}
        for p in d["query"]["pages"].values():
            if p.get("imageinfo"):
                urls[norm_map.get(p["title"], p["title"])] = p["imageinfo"][0]["url"]
        for n in part:
            u = urls.get(f"File:{n} Portrait.png")
            if not u:
                miss.append(n); continue
            im = Image.open(io.BytesIO(get(u))).convert("RGBA")
            w, h = im.size; s = min(w, h)
            im = im.crop(((w - s) // 2, 0, (w - s) // 2 + s, s)).resize((128, 128), Image.LANCZOS)
            bg = Image.new("RGBA", im.size, (38, 35, 63, 255)); bg.alpha_composite(im)
            bg.convert("RGB").save(os.path.join(OUT, norm(n) + ".webp"), "WEBP", quality=80)
            print("ok", n)
    if miss:
        print("FEHLT:", ", ".join(miss))

if __name__ == "__main__":
    main()
