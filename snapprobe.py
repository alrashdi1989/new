import re, json, requests
HEADERS = {"User-Agent": ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
           "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"),
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.9", "Accept-Encoding": "gzip, deflate, br",
    "Upgrade-Insecure-Requests": "1", "Sec-Fetch-Dest": "document",
    "Sec-Fetch-Mode": "navigate", "Sec-Fetch-Site": "none"}
_FLIGHT = re.compile(r'self\.__next_f\.push\(\[1,\s*"((?:[^"\\]|\\.)*)"\]\)')
def flight_text(html):
    out=[]
    for c in _FLIGHT.findall(html):
        try: out.append(json.loads('"'+c+'"'))
        except Exception: pass
    return "".join(out)

r = requests.get("https://www.snapchat.com/@allfaisal9", headers=HEADERS, timeout=25)
f = flight_text(r.text)
print("flight len", len(f))
# keys present
for k in ['snapUrls','snapUrl','mediaUrl','snapMediaType','snapId','timestampInSec',
          'storySnapList','snapList','snaps','"url"','largeThumbnail','mediaType',
          'spotlightStories','spotlightHighlights','curatedHighlights','savedHighlights',
          'highlights','"story"','storyTitle','mediaUrls','media"','"type"','"id"','playback']:
    print(f"  {k!r}: {f.count(k)}")
# context around a cf-st media url (full-size .1325 likely video/image)
for pat in [r'cf-st\.sc-cdn\.net/d/[^"\\]+\.1325', r'cf-st\.sc-cdn\.net/d/[^"\\]+\.400']:
    m = re.search(pat, f)
    if m:
        s=max(0,m.start()-260); print(f"\nCTX {pat}:\n", f[s:m.end()+40])
        break
