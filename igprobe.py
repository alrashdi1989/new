import json, time
from playwright.sync_api import sync_playwright

TARGETS = [("profile", "https://www.instagram.com/nasa/"),
           ("post", "https://www.instagram.com/p/BsOGulcndj-/")]
UA = ("Mozilla/5.0 (Linux; Android 13; SM-S918B) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/120.0.0.0 Mobile Safari/537.36")

# Mirror of the fixed app harvester logic, run tick-by-tick.
STEP = """(function(){
 var T=arguments[0];
 var inp=document.querySelector('#search-form-input')||document.querySelector("input[type='text']");
 if(!inp){return JSON.stringify({status:'loading'});}
 var links=[];
 document.querySelectorAll('a[href*="media.fastdl.app/get"],a[href*="cdninstagram"],a[href*="fbcdn"]').forEach(function(a){if(a.href)links.push(a.href);});
 if(links.length===0){document.querySelectorAll('img.media-content__image,.media-content img').forEach(function(im){if(im.src)links.push(im.src);});}
 var seen={},out=[];links.forEach(function(h){if(!seen[h]){seen[h]=1;out.push(h);}});
 var body=(document.body.innerText||'');
 var working=/downloading the profile|please wait|loading/i.test(body)||!!document.querySelector('[class*="loading"],.loader,.spinner');
 if(out.length){try{window.scrollTo(0,document.body.scrollHeight);}catch(e){} return JSON.stringify({status:'ok',count:out.length,sample:out.slice(0,3)});}
 var now=Date.now();
 if(!working && (!window.__mdLast||now-window.__mdLast>2500)){
   window.__mdLast=now; window.__mdTries=(window.__mdTries||0)+1;
   try{inp.focus();}catch(e){}
   try{var s=Object.getOwnPropertyDescriptor(window.HTMLInputElement.prototype,'value').set;s.call(inp,T);}catch(e){inp.value=T;}
   inp.dispatchEvent(new Event('input',{bubbles:true})); inp.dispatchEvent(new Event('change',{bubbles:true}));
   var b=document.querySelector('.search-form__button'); if(b){try{b.click();}catch(e){}}
   return JSON.stringify({status:'submitting',tries:window.__mdTries});
 }
 return JSON.stringify({status:(working?'working':'idle')});
})""";

def run(pw):
    b = pw.chromium.launch(args=["--no-sandbox"])
    for label, T in TARGETS:
        ctx = b.new_context(user_agent=UA, viewport={"width": 412, "height": 915},
                            is_mobile=True, has_touch=True)
        page = ctx.new_page()
        page.goto("https://fastdl.app/en", wait_until="domcontentloaded", timeout=60000)
        print(f"\n===== {label}: {T} =====")
        final = None
        for i in range(40):                       # ~40s, 1s ticks
            r = page.evaluate(STEP, T)
            o = json.loads(r)
            if i % 4 == 0 or o.get("status") == "ok":
                print(f"  t{i}s {o}")
            if o.get("status") == "ok":
                final = o
                # keep ticking a few more to let a profile grid grow
                for j in range(4):
                    page.wait_for_timeout(1200)
                    final = json.loads(page.evaluate(STEP, T))
                print(f"  settled: {final}")
                break
            page.wait_for_timeout(1000)
        if not final:
            print("  NEVER GOT LINKS; body:", (page.inner_text("body"))[:200].replace("\n", " "))
            page.screenshot(path=f"{label}.png")
        ctx.close()
    b.close()

with sync_playwright() as pw:
    run(pw)
