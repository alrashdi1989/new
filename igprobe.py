"""Can a PUBLIC Instagram profile be listed with NO login (no cookies)?"""
import sys
import gallery_dl
from gallery_dl import config, extractor
config.clear()
users = sys.argv[1:] or ["natgeo", "nasa"]
print("gallery-dl", gallery_dl.version.__version__)
for u in users:
    url = f"https://www.instagram.com/{u}/"
    try:
        ex = extractor.find(url); ex.initialize()
        n = 0
        for msg in ex:
            if msg[0].name if hasattr(msg[0],'name') else True:
                n += 1
            if n >= 3: break
        print(f"@{u}: anonymous -> got {n}+ items  OK")
    except Exception as e:
        print(f"@{u}: anonymous -> {type(e).__name__}: {str(e)[:90]}")
