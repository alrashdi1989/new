import requests
try:
    import snapext
except Exception as e:
    print("import snapext err:", repr(e)); raise
HEADERS = {"User-Agent": ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
           "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"),
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.9", "Accept-Encoding": "gzip, deflate, br",
    "Upgrade-Insecure-Requests": "1", "Sec-Fetch-Dest": "document",
    "Sec-Fetch-Mode": "navigate", "Sec-Fetch-Site": "none"}
for u in ["allfaisal9", "dr_majoood", "q_uq"]:
    r = requests.get("https://www.snapchat.com/@"+u, headers=HEADERS, timeout=25)
    g = snapext.parse_profile(r.text)
    print(f"@{u}: status={r.status_code} story={len(g['story'])} spotlight={len(g['spotlight'])}")
    for s in g['story'][:2]:
        print("   story:", s['kind'], s['id'][:12], (s['src'] or '')[:70])
