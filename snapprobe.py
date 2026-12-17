import requests, time
H = {"User-Agent": ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
     "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"),
 "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,*/*;q=0.8",
 "Accept-Language": "en-US,en;q=0.9", "Upgrade-Insecure-Requests": "1",
 "Sec-Fetch-Dest": "document", "Sec-Fetch-Mode": "navigate", "Sec-Fetch-Site": "none", "Sec-Fetch-User": "?1"}
# fresh accounts I have NOT probed before, to avoid per-account rate-limit noise
for u in ["jsm_9744", "syd6h", "mah624", "teamsnapchat"]:
    try:
        r = requests.get("https://www.snapchat.com/@"+u, headers=H, timeout=25)
        print(f"@{u}: {r.status_code}  len={len(r.text)}  flight={'__next_f' in r.text}")
    except Exception as e:
        print(f"@{u}: ERR {e!r}")
    time.sleep(5)
