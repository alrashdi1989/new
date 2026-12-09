import json
import requests

UA = ("Mozilla/5.0 (Linux; Android 13; SM-S918B) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/120.0.0.0 Mobile Safari/537.36")
H = {"User-Agent": UA, "Accept": "application/json, text/plain, */*",
     "Content-Type": "application/json",
     "Origin": "https://fastdl.app", "Referer": "https://fastdl.app/"}

def post(path, body, host="https://api-wh.fastdl.app"):
    try:
        r = requests.post(host + path, headers=H, json=body, timeout=40)
        print(f"\n### POST {host}{path} {body} -> {r.status_code} ct={r.headers.get('content-type')} server={r.headers.get('server')}")
        print(r.text[:1200])
        return r
    except Exception as e:
        print(f"\n### POST {path} ERR {e!r}")
        return None

# 1. plain-HTTP profile calls (the phone's path)
post("/api/v2/instagram/userInfo", {"username": "nasa"})
r = post("/api/v2/instagram/posts", {"username": "nasa", "maxId": ""})
# 2. single post/reel
post("/api/convert", {"target_url": "https://www.instagram.com/p/BsOGulcndj-/"})

# 3. if posts worked, show how many items + extract direct cdn urls + pagination cursor
if r is not None and r.status_code == 200:
    try:
        d = r.json()["result"]
        items = d.get("items", [])
        print(f"\nPOSTS items={len(items)} hasNext={d.get('hasNext')} nextMaxId={str(d.get('nextMaxId'))[:30]}")
        for it in items[:2]:
            media = it.get("media", [])
            print("  item", it.get("id"), it.get("type"), "media=", len(media),
                  [(m.get("type"), (m.get("url") or "")[:60]) for m in media[:2]])
    except Exception as e:
        print("parse err", repr(e))
