import json
from playwright.sync_api import sync_playwright

PROFILE = "https://www.tiktok.com/@mrbeast"
UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36")

def run(pw):
    b = pw.chromium.launch(args=["--no-sandbox"])
    ctx = b.new_context(user_agent=UA, viewport={"width": 1280, "height": 1600})
    page = ctx.new_page()
    api = []
    page.on("response", lambda r: api.append((r.status, r.url[:120]))
            if "/api/post/item_list" in r.url or "/api/user/detail" in r.url else None)
    try:
        page.goto(PROFILE, wait_until="domcontentloaded", timeout=60000)
    except Exception as e:
        print("goto err", repr(e)); b.close(); return
    page.wait_for_timeout(6000)

    # 1) bot-walled? what scopes + secUid
    info = page.evaluate("""() => {
      var el=document.getElementById('__UNIVERSAL_DATA_FOR_REHYDRATION__');
      var out={scopes:null, secUid:null, uniqueId:null};
      if(el){ try{ var d=JSON.parse(el.textContent); var s=d.__DEFAULT_SCOPE__||{};
        out.scopes=Object.keys(s);
        var ud=s['webapp.user-detail']; if(ud){ var u=(ud.userInfo||{}).user||{}; out.secUid=u.secUid; out.uniqueId=u.uniqueId; }
      }catch(e){ out.err=String(e);} }
      return out;
    }""")
    print("SCOPES:", info.get("scopes"))
    print("secUid:", (info.get("secUid") or "")[:40], "uniqueId:", info.get("uniqueId"))

    # 2) what signer globals exist
    globs = page.evaluate("""() => Object.keys(window).filter(function(k){return /acrawler|webmssdk|bogus|signature|byted|_0x|sign/i.test(k);}).slice(0,30)""")
    print("SIGNER GLOBALS:", globs)
    probe_sign = page.evaluate("""() => {
      var r={};
      try{ r.byted_acrawler = typeof window.byted_acrawler; }catch(e){}
      try{ r.acrawler_sign = !!(window.byted_acrawler && window.byted_acrawler.sign); }catch(e){}
      try{ r.acrawler_frontier = !!(window.byted_acrawler && window.byted_acrawler.frontierSign); }catch(e){}
      try{ r.webmssdk = typeof window.webmssdk; }catch(e){}
      return r;
    }""")
    print("SIGN FUNCS:", probe_sign)

    # 3) try the item_list fetch from inside the page (TikTok's own context/cookies)
    secUid = info.get("secUid")
    if secUid:
        res = page.evaluate("""async (secUid) => {
          var base='/api/post/item_list/?aid=1988&app_language=en&app_name=tiktok_web&count=30&cursor=0'
            +'&secUid='+encodeURIComponent(secUid)
            +'&coverFormat=2&post_item_list_request_type=0&channel=tiktok_web&device_platform=web_pc';
          try{
            var r=await fetch(base, {headers:{'accept':'application/json'}, credentials:'include'});
            var t=await r.text();
            var j=null; try{j=JSON.parse(t);}catch(e){}
            return JSON.stringify({status:r.status, len:t.length,
              head:t.slice(0,160),
              items:(j&&j.itemList)?j.itemList.length:0,
              statusCode:j?j.statusCode:null,
              first:(j&&j.itemList&&j.itemList[0])?{id:j.itemList[0].id, play:!!((j.itemList[0].video||{}).playAddr), dl:!!((j.itemList[0].video||{}).downloadAddr)}:null
            });
          }catch(e){return JSON.stringify({err:String(e)});}
        }""", secUid)
        print("ITEM_LIST (raw fetch):", res)
    else:
        print("no secUid -> bot-walled or page didn't expose it")
    print("API seen:", api[:6])
    b.close()

with sync_playwright() as pw:
    run(pw)
