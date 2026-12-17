import requests, time
H = {"User-Agent": ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
     "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"),
 "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,*/*;q=0.8",
 "Accept-Language": "en-US,en;q=0.9", "Upgrade-Insecure-Requests": "1",
 "Sec-Fetch-Dest": "document", "Sec-Fetch-Mode": "navigate", "Sec-Fetch-Site": "none", "Sec-Fetch-User": "?1"}
U = "https://www.snapchat.com/@allfaisal9"

# A: bare
try:
    print("A bare:", requests.get(U, headers=H, timeout=25).status_code)
except Exception as e: print("A ERR", e)
time.sleep(3)
# B: prime homepage then profile (same session, cookies carried)
try:
    s = requests.Session(); s.headers.update(H)
    h0 = s.get("https://www.snapchat.com/", timeout=25)
    print("B home:", h0.status_code, "cookies:", list(s.cookies.keys()))
    time.sleep(2)
    r = s.get(U, headers={"Referer": "https://www.snapchat.com/", "Sec-Fetch-Site": "same-origin"}, timeout=25)
    print("B profile:", r.status_code, "len", len(r.text), "NEXT", "__NEXT_DATA__" in r.text, "flight", "__next_f" in r.text)
except Exception as e: print("B ERR", e)
time.sleep(3)
# C: priming via the add/ path + referer
try:
    s = requests.Session(); s.headers.update(H)
    s.get("https://www.snapchat.com/", timeout=25)
    r = s.get(U, headers={"Referer": "https://www.snapchat.com/explore", "Sec-Fetch-Site": "same-origin"}, timeout=25)
    print("C profile:", r.status_code)
except Exception as e: print("C ERR", e)
time.sleep(3)
# D: mobile UA bare
try:
    mh = dict(H); mh["User-Agent"] = ("Mozilla/5.0 (Linux; Android 13; SM-S918B) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/131.0.0.0 Mobile Safari/537.36")
    print("D mobile bare:", requests.get(U, headers=mh, timeout=25).status_code)
except Exception as e: print("D ERR", e)
