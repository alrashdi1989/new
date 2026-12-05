"""Check the Snapchat parser against live profiles; inspect structure if broken."""
import json, re, sys
import requests
import snapext

UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/128.0 Safari/537.36")
USERS = sys.argv[1:] or ["dr_majoood", "balhaf123"]
snapext.register()

for u in USERS:
    print("\n===== @%s =====" % u)
    html = requests.get("https://www.snapchat.com/@"+u,
                        headers={"User-Agent": UA, "Accept-Language":"en-US,en;q=0.9"},
                        timeout=30).text
    print("bytes:", len(html))
    g = snapext.parse_profile(html)
    print("parse_profile -> story:%d spotlight:%d" % (len(g["story"]), len(g["spotlight"])))
    if not (g["story"] or g["spotlight"]):
        # diagnose
        for m in ["__NEXT_DATA__", "self.__next_f.push", '"snapList"', '"playback"',
                  '"story"', '"curatedHighlights"', '"spotlightHighlights"',
                  '"publicProfileInfo"', '"mediaUrl"', 'sc-cdn.net', '"snapUrls"',
                  '"userProfile"', 'application/json']:
            c = html.count(m)
            if c: print("  marker %-24s x%d" % (m, c))
        nd = re.search(r'<script id="__NEXT_DATA__"[^>]*>(.*?)</script>', html, re.S)
        if nd:
            try:
                data = json.loads(nd.group(1))
                pp = (data.get("props") or {}).get("pageProps") or {}
                print("  pageProps keys:", list(pp.keys())[:25])
            except Exception as e:
                print("  NEXT_DATA parse error:", e)
        else:
            print("  no __NEXT_DATA__ block")
            # sample media urls
            for mm in re.findall(r'https://[^"\\]+\.(?:mp4|jpg)[^"\\]*', html)[:2]:
                print("   media-ish:", mm[:80])
