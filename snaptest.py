import sys, requests
import snapext
from gallery_dl import extractor, config
from gallery_dl.extractor.message import Message
UA=("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/128.0 Safari/537.36")
USERS=sys.argv[1:] or ["dr_majoood","balhaf123"]
snapext.register()
for u in USERS:
    print("\n===== @%s ====="%u)
    html=requests.get("https://www.snapchat.com/@"+u,headers={"User-Agent":UA},timeout=30).text
    g=snapext.parse_profile(html)
    print("parse_profile -> story:%d spotlight:%d"%(len(g["story"]),len(g["spotlight"])))
    config.clear(); ex=extractor.find("snapfull:"+u); ex.initialize()
    urls=[m for m in ex if m[0]==Message.Url]
    vids=sum(1 for m in urls if m[2]["extension"]=="mp4")
    print("extractor -> %d media (%d img/%d vid)"%(len(urls),len(urls)-vids,vids))
    for want in ("jpg","mp4"):
        pick=next((m for m in urls if m[2]["extension"]==want),None)
        if not pick: print("  no",want); continue
        r=requests.get(pick[1],headers={"User-Agent":UA},timeout=30,stream=True)
        b=r.raw.read(4096) or b""
        print("  dl %s: HTTP %s type=%s bytes=%d fileid=%s"%(want,r.status_code,r.headers.get("content-type"),len(b),pick[2]["file_id"][:14]))
