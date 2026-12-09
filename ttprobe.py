import json, re
from playwright.sync_api import sync_playwright
import requests

URLS = [
 "https://www.tiktok.com/@mohd_aljabri1/video/7700871475737152788",
 "https://www.tiktok.com/@scout2015/video/6718335390845095173",
]
UA=("Mozilla/5.0 (Linux; Android 13; SM-S918B) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/120.0.0.0 Mobile Safari/537.36")

def dig(d, path):
    for k in path: d = (d or {}).get(k)
    return d

def run(pw):
    b=pw.chromium.launch(args=["--no-sandbox"])
    ctx=b.new_context(user_agent=UA, viewport={"width":412,"height":915}, is_mobile=True)
    page=ctx.new_page()
    for u in URLS:
        print("\n===== ", u)
        try:
            page.goto(u, wait_until="domcontentloaded", timeout=45000)
        except Exception as e:
            print(" goto err", repr(e)); continue
        page.wait_for_timeout(5000)
        js = page.evaluate("""()=>{
          var el=document.getElementById('__UNIVERSAL_DATA_FOR_REHYDRATION__');
          if(el) return JSON.stringify({src:'universal', txt:el.textContent});
          var sig=document.getElementById('SIGI_STATE');
          if(sig) return JSON.stringify({src:'sigi', txt:sig.textContent});
          return JSON.stringify({src:'none', body:(document.body.innerText||'').slice(0,160)});
        }""")
        o=json.loads(js); print(" script source:", o["src"])
        if o["src"]=="none":
            print("  bot-walled? body:", o.get("body")); continue
        data=json.loads(o["txt"])
        if o["src"]=="universal":
            vd=dig(data, ["__DEFAULT_SCOPE__","webapp.video-detail"])
        else:
            vd=data.get("ItemModule")
        print("  has video-detail:", bool(vd), "keys:", list(vd.keys())[:6] if isinstance(vd,dict) else None)
        item = dig(vd, ["itemInfo","itemStruct"]) if (o["src"]=="universal" and vd) else None
        if not item and isinstance(vd,dict) and o["src"]=="sigi":
            item = list(vd.values())[0] if vd else None
        if not item:
            print("  statusCode:", dig(vd,["statusCode"]) if isinstance(vd,dict) else "?"); 
            print("  raw head:", o["txt"][:200]); continue
        vid=item.get("video") or {}
        play=vid.get("playAddr"); dl=vid.get("downloadAddr")
        print("  id:", item.get("id"), "author:", dig(item,["author","uniqueId"]))
        print("  playAddr set:", bool(play), " downloadAddr set:", bool(dl))
        br=vid.get("bitrateInfo") or []
        print("  bitrateInfo count:", len(br))
        url = dl or play
        if br and not url:
            url = dig(br[0], ["PlayAddr","UrlList"])
            url = url[-1] if url else None
        print("  chosen url head:", (url or "")[:90])
        if url:
            cookies = {c["name"]:c["value"] for c in ctx.cookies()}
            try:
                r=requests.get(url, headers={"User-Agent":UA,"Referer":"https://www.tiktok.com/","Range":"bytes=0-200000"},
                               cookies=cookies, timeout=30, stream=True)
                chunk=next(r.iter_content(65536), b"")
                print("  DOWNLOAD status:", r.status_code, "ct:", r.headers.get("content-type"), "firstbytes:", len(chunk))
            except Exception as e:
                print("  DOWNLOAD err:", repr(e))
    b.close()

with sync_playwright() as pw: run(pw)
