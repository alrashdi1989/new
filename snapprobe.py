import snapext, requests
from gallery_dl import extractor
snapext.register()
ex = extractor.find("snapfull:allfaisal9")
ex.initialize()
s = ex.session
print("default UA:", (s.headers.get("User-Agent") or "")[:50])
s.headers.update(snapext.SNAP_HEADERS)
print("after update UA:", (s.headers.get("User-Agent") or "")[:50])
print("session has Sec-Fetch-Mode:", s.headers.get("Sec-Fetch-Mode"))
try:
    r = ex.request("https://www.snapchat.com/@allfaisal9", fatal=False)
    print("via self.request status:", r.status_code)
    print("SENT:", {k: r.request.headers.get(k) for k in
          ["User-Agent","Accept","Sec-Fetch-Mode","Sec-Fetch-Dest","Sec-Fetch-Site","Upgrade-Insecure-Requests"]})
except Exception as e:
    print("self.request ERR", repr(e))
rr = requests.get("https://www.snapchat.com/@allfaisal9", headers=snapext.SNAP_HEADERS, timeout=25)
print("raw requests status:", rr.status_code)
