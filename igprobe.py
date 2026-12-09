import json
from playwright.sync_api import sync_playwright
T="https://www.instagram.com/p/BsOGulcndj-/"
UA=("Mozilla/5.0 (Linux; Android 13; SM-S918B) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/120.0.0.0 Mobile Safari/537.36")
def run(pw):
    b=pw.chromium.launch(args=["--no-sandbox"])
    ctx=b.new_context(user_agent=UA,viewport={"width":412,"height":915},is_mobile=True,has_touch=True)
    page=ctx.new_page()
    api=[]
    page.on("response",lambda r: api.append(r.status) if ("/api/convert" in r.url or "/api/v2/instagram" in r.url) else None)
    page.goto("https://fastdl.app/en",wait_until="domcontentloaded",timeout=60000)
    page.wait_for_timeout(3500)
    # PURELY synthetic (what an Android WebView can do via evaluateJavascript)
    res=page.evaluate("""(T)=>{
      var inp=document.querySelector('#search-form-input');
      var set=Object.getOwnPropertyDescriptor(window.HTMLInputElement.prototype,'value').set;set.call(inp,T);
      inp.dispatchEvent(new Event('input',{bubbles:true}));
      var b=document.querySelector('.search-form__button');
      var r={btn:!!b};
      if(b){ b.click(); b.dispatchEvent(new MouseEvent('click',{bubbles:true,cancelable:true})); }
      inp.dispatchEvent(new KeyboardEvent('keydown',{key:'Enter',keyCode:13,which:13,bubbles:true}));
      return JSON.stringify(r);
    }""",T)
    print("submit:",res)
    for i in range(14):
        page.wait_for_timeout(1500)
        o=page.evaluate("""()=>{
          var body=(document.body.innerText||'');
          return JSON.stringify({
            started:/we are downloading|downloading the profile|please wait|preparing|processing/i.test(body),
            links:document.querySelectorAll('a[href*="media.fastdl.app/get"],a[href*="cdninstagram"]').length,
            capImg:!!document.querySelector('img[src*="/captcha"]'),
            errish:/invalid|not found|is private|no results|unable|went wrong/i.test(body)
          });
        }""")
        d=json.loads(o)
        print(f" t{i*1.5:.0f}s started={d['started']} links={d['links']} capImg={d['capImg']} err={d['errish']} api={api}")
        if d['links'] or d['capImg']: break
    b.close()
with sync_playwright() as pw: run(pw)
