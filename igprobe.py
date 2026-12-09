import re, json
import requests

UA = ("Mozilla/5.0 (Linux; Android 13; SM-S918B) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/120.0.0.0 Mobile Safari/537.36")

s = requests.Session()
s.headers.update({"User-Agent": UA, "Accept-Language": "en-US,en;q=0.9"})

home = s.get("https://fastdl.app/en", timeout=30)
html = home.text
# grab _token from the page if present
for pat in (r'name="_token"\s+value="([^"]+)"', r'_token["\']?\s*[:=]\s*["\']([^"\']+)',
            r'csrf-token"\s+content="([^"]+)"'):
    m = re.search(pat, html)
    if m:
        print("PAGE TOKEN", pat, "->", m.group(1)[:40])

app = s.get("https://fastdl.app/js/app.js?id=24c520b9077bca13ac0afac76bae8518", timeout=30).text
print("app.js", len(app), "chars")

def ctx(needle, before=200, after=600):
    i = app.find(needle)
    while i != -1:
        print(f"\n----- ctx '{needle}' @ {i} -----")
        print(app[max(0,i-before):i+after])
        i = app.find(needle, i+1)
        if i > app.find(needle)+5000:  # only first couple
            break

for n in ("/api/v2/instagram", "requestToWorkerHubConvertApi", "workerHubDomain",
          "/api/convert", "/api/captcha", "vt:", "_token"):
    ctx(n)
