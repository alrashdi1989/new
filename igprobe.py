import re, json, sys
import requests

UA = ("Mozilla/5.0 (Linux; Android 13; SM-S918B) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/120.0.0.0 Mobile Safari/537.36")

def show(tag, s, n=2500):
    print(f"\n===== {tag} =====")
    print(s[:n])
    print(f"----- ({len(s)} chars) -----")

s = requests.Session()
s.headers.update({"User-Agent": UA, "Accept-Language": "en-US,en;q=0.9"})

# 1. Homepage
try:
    r = s.get("https://fastdl.app/en", timeout=30)
    print("HOME status", r.status_code, "cookies", dict(s.cookies))
    html = r.text
    show("HOME HTML head", html, 1500)
    # endpoint hints
    for pat in (r'ajaxSearch', r'api/\w+', r'/api[\w/]*', r'action="[^"]+"',
                r'fetch\(["\'][^"\']+', r'[\w.]+\.php'):
        m = set(re.findall(pat, html))
        if m:
            print(f"  HTML hint {pat}: {list(m)[:8]}")
    # scripts
    scripts = re.findall(r'<script[^>]+src="([^"]+)"', html)
    print("SCRIPTS:", scripts[:12])
except Exception as e:
    print("HOME ERR", repr(e))
    scripts, html = [], ""

# 2. Grep app JS for endpoint + token logic
for js in scripts:
    if js.startswith("/"):
        js = "https://fastdl.app" + js
    if not js.startswith("http"):
        continue
    if not any(k in js for k in ("app", "main", "index", "fastdl", "chunk")):
        continue
    try:
        jr = s.get(js, timeout=30)
        body = jr.text
        hits = {}
        for pat in (r'ajaxSearch', r'/api[\w/]*', r'[\w.]+\.php',
                    r'ajax[A-Za-z]*', r'["\'][^"\']*convert[^"\']*["\']',
                    r'url:\s*["\'][^"\']+["\']', r'k_exp|k_token|vt|_token'):
            m = set(re.findall(pat, body))
            if m:
                hits[pat] = list(m)[:6]
        if hits:
            print(f"\nJS {js} ({len(body)} chars):")
            for k, v in hits.items():
                print("   ", k, "->", v)
    except Exception as e:
        print("JS ERR", js, repr(e))

# 3. Try the classic ajaxSearch endpoint with a public target
targets = [
    ("profile", "https://www.instagram.com/nasa/"),
    ("post", "https://www.instagram.com/nasa/"),  # replaced below if we find a reel
]
endpoints = ["https://fastdl.app/api/ajaxSearch",
             "https://v3.fastdl.app/api/ajaxSearch",
             "https://fastdl.app/wp-json/aio-dl/video-data/"]
for ep in endpoints:
    for label, turl in targets[:1]:
        try:
            r = s.post(ep,
                       data={"q": turl, "t": "media", "lang": "en", "url": turl},
                       headers={"X-Requested-With": "XMLHttpRequest",
                                "Referer": "https://fastdl.app/en",
                                "Origin": "https://fastdl.app"},
                       timeout=40)
            print(f"\nPOST {ep} [{label}] -> {r.status_code} ct={r.headers.get('content-type')}")
            show("RESP", r.text, 3000)
        except Exception as e:
            print(f"POST {ep} ERR", repr(e))
