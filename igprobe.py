"""How MANY posts can anonymous (no-login) Instagram return from a public
profile before it stops / hits a login wall?"""
import gallery_dl
from gallery_dl import config, extractor
from gallery_dl.extractor.common import Message
config.clear()
print("gallery-dl", gallery_dl.version.__version__)
for u in ["natgeo", "nasa"]:
    url = f"https://www.instagram.com/{u}/"
    posts = 0; err = None
    try:
        ex = extractor.find(url); ex.initialize()
        for msg in ex:
            if msg[0] == Message.Url or msg[0] == Message.Queue:
                posts += 1
            if posts >= 80:   # stop counting; we just want to know if it paginates
                break
    except Exception as e:
        err = f"{type(e).__name__}: {str(e)[:100]}"
    print(f"@{u}: anonymous posts/media seen = {posts}" + (f"  then {err}" if err else "  (no error)"))
