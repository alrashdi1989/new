"""Inspect Snapchat flight (self.__next_f.push) structure to repair the parser."""
import json, re, sys
import requests
UA=("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/128.0 Safari/537.36")
USERS=sys.argv[1:] or ["dr_majoood","balhaf123"]
FLIGHT=re.compile(r'self\.__next_f\.push\(\[1,\s*"((?:[^"\\]|\\.)*)"\]\)')
def flight_text(html):
    out=[]
    for c in FLIGHT.findall(html):
        try: out.append(json.loads('"'+c+'"'))
        except ValueError: pass
    return "".join(out)
for u in USERS:
    print("\n===== @%s ====="%u)
    html=requests.get("https://www.snapchat.com/@"+u,headers={"User-Agent":UA},timeout=30).text
    f=flight_text(html)
    print("flight chars:",len(f))
    for m in ['"playback"','"snapList"','"mediaUrl"','"snapUrls"','"sequence"','"items"',
              '"kind"','"dateMs"','"timestampInSec"','"spotlight"','"story"','"snapId"',
              '"snapMediaType"','"storyType"','cf-st.sc-cdn.net','bolt-gcdn','"src"']:
        c=f.count(m)
        if c: print("  %-20s x%d"%(m,c))
    # find a real media url
    med=re.findall(r'https://[a-z0-9.-]*sc-cdn\.net/[^"\\\s]+',f)
    print("cdn urls in flight:",len(med))
    for mm in med[:2]: print("   ",mm[:90])
    # window around first 'playback' or 'snapList'
    for key in ('"playback"','"snapList"','"snapUrls"','"mediaUrl"','"sequence"'):
        i=f.find(key)
        if i!=-1:
            print("  ctx %s:"%key, f[i-30:i+260].replace("\n"," "))
            break
