import re, requests

HEADERS = {"User-Agent": ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
           "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"),
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.9", "Accept-Encoding": "gzip, deflate, br",
    "Upgrade-Insecure-Requests": "1", "Sec-Fetch-Dest": "document",
    "Sec-Fetch-Mode": "navigate", "Sec-Fetch-Site": "none"}

for u in ["allfaisal9", "dr_majoood"]:
    print(f"\n=== @{u} ===")
    r = requests.get("https://www.snapchat.com/@"+u, headers=HEADERS, timeout=25)
    h = r.text
    print("status", r.status_code, "len", len(h))
    for marker in ['__NEXT_DATA__', 'self.__next_f', '"playback"', '"snapList"',
                   '"mediaUrl"', '"snapUrls"', 'spotlight', 'curatedHighlights',
                   '"story"', 'bitmoji', '__remixContext', 'window.__INITIAL']:
        print(f"   {marker!r}: {h.count(marker)}")
    # media urls
    urls = set(re.findall(r'https://[a-z0-9.\-]*sc-cdn\.net/[^"\\\s]+', h)) \
         | set(re.findall(r'https://cf-st\.sc-cdn\.net/[^"\\\s]+', h))
    print("   media-ish urls:", len(urls))
    for s in list(urls)[:3]:
        print("     ", s[:110])
    # show context around first playback or snapList if present
    for key in ['"playback"', '"snapList"', '"mediaUrl"']:
        i = h.find(key)
        if i != -1:
            print(f"   ctx {key}:", h[i:i+180].replace("\n"," "))
            break
