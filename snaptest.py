import sys, requests
import snapext, avatars
UA=("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/128.0 Safari/537.36")
for u in (sys.argv[1:] or ["dr_majoood","balhaf123"]):
    url=avatars._snapchat_avatar(u)
    ok=False
    if url:
        r=requests.get(url,headers={"User-Agent":UA},timeout=30,stream=True); b=r.raw.read(2048) or b""
        ok=(r.status_code==200 and len(b)>200)
        print("@%s avatar: HTTP %s type=%s bytes=%d"%(u,r.status_code,r.headers.get("content-type"),len(b)))
    else:
        print("@%s avatar: none"%u)
