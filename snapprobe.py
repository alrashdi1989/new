import requests

USERS = ["allfaisal9", "q_uq", "dr_majoood"]
GDL_UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:128.0) Gecko/20100101 Firefox/128.0"  # gallery-dl default-ish
CHROME = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
          "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36")

def test(label, headers, user):
    url = "https://www.snapchat.com/@" + user
    try:
        r = requests.get(url, headers=headers, timeout=25)
        has_next = '__NEXT_DATA__' in r.text
        print(f"  [{label}] @{user}: {r.status_code}  len={len(r.text)}  __NEXT_DATA__={has_next}  server={r.headers.get('server')}  cf={r.headers.get('cf-ray') is not None}")
        return r.status_code
    except Exception as e:
        print(f"  [{label}] @{user}: ERR {e!r}")
        return None

for u in USERS:
    print(f"=== @{u} ===")
    test("gdl-firefox", {"User-Agent": GDL_UA}, u)
    test("chrome-ua", {"User-Agent": CHROME}, u)
    test("chrome-full", {"User-Agent": CHROME,
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,*/*;q=0.8",
        "Accept-Language": "en-US,en;q=0.9", "Accept-Encoding": "gzip, deflate, br",
        "Upgrade-Insecure-Requests": "1", "Sec-Fetch-Dest": "document",
        "Sec-Fetch-Mode": "navigate", "Sec-Fetch-Site": "none"}, u)
