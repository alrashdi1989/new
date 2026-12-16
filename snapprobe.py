import snapext, requests
from gallery_dl import extractor
snapext.register()
ex = extractor.find("snapfull:allfaisal9")
s = ex.session
print("default UA:", s.headers.get("User-Agent"))
s.headers.update(snapext.SNAP_HEADERS)
print("after update UA:", s.headers.get("User-Agent"))
try:
    r = ex.request("https://www.snapchat.com/@allfaisal9", fatal=False)
    print("via self.request:", r.status_code)
    print("SENT headers:", {k: r.request.headers.get(k) for k in
          ["User-Agent","Accept","Accept-Language","Sec-Fetch-Mode","Sec-Fetch-Dest","Sec-Fetch-Site","Upgrade-Insecure-Requests"]})
except Exception as e:
    print("self.request ERR", repr(e))
# raw requests for comparison
rr = requests.get("https://www.snapchat.com/@allfaisal9", headers=snapext.SNAP_HEADERS, timeout=25)
print("raw requests:", rr.status_code)
