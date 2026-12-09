import json
from playwright.sync_api import sync_playwright

T = "https://www.instagram.com/p/BsOGulcndj-/"
UA = ("Mozilla/5.0 (Linux; Android 13; SM-S918B) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/120.0.0.0 Mobile Safari/537.36")

def run(pw):
    b = pw.chromium.launch(args=["--no-sandbox"])
    ctx = b.new_context(user_agent=UA, viewport={"width": 412, "height": 915},
                        is_mobile=True, has_touch=True)
    page = ctx.new_page()
    page.goto("https://fastdl.app/en", wait_until="domcontentloaded", timeout=60000)
    page.wait_for_timeout(3000)
    page.evaluate("""(T)=>{
      var inp=document.querySelector('#search-form-input');
      var s=Object.getOwnPropertyDescriptor(window.HTMLInputElement.prototype,'value').set;s.call(inp,T);
      inp.dispatchEvent(new Event('input',{bubbles:true}));
      document.querySelector('.search-form__button').click();
    }""", T)
    page.wait_for_timeout(6000)
    ev = page.evaluate("""()=>{
      var iframes=[...document.querySelectorAll('iframe')].map(f=>f.src).filter(Boolean);
      var capEls=[...document.querySelectorAll('[class*="captcha" i],[id*="captcha" i],[class*="challenge" i]')].map(e=>e.tagName+'.'+e.className);
      var body=(document.body.innerText||'').replace(/\\s+/g,' ');
      var m=body.match(/.{0,40}(captcha|verify you are human|are you human|checking your browser|robot).{0,40}/i);
      return {iframes:iframes.slice(0,8), capEls:capEls.slice(0,8),
              textHit: m?m[0]:null,
              links: document.querySelectorAll('a[href*="media.fastdl.app/get"],a[href*="cdninstagram"]').length};
    }""")
    print("IFRAMES:", json.dumps(ev["iframes"], indent=1))
    print("CAPTCHA ELS:", json.dumps(ev["capEls"], indent=1))
    print("TEXT HIT:", ev["textHit"])
    print("LINKS:", ev["links"])
    page.screenshot(path="cap.png")
    b.close()

with sync_playwright() as pw:
    run(pw)
