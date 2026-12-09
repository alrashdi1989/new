import json, re
from playwright.sync_api import sync_playwright

TARGET = "https://www.instagram.com/nasa/"
UA = ("Mozilla/5.0 (Linux; Android 13; SM-S918B) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/120.0.0.0 Mobile Safari/537.36")

def run(pw):
    b = pw.chromium.launch(args=["--no-sandbox"])
    ctx = b.new_context(user_agent=UA, viewport={"width": 412, "height": 915},
                        is_mobile=True, has_touch=True)
    page = ctx.new_page()
    api = []
    page.on("response", lambda r: api.append((r.status, r.url))
            if ("/api/convert" in r.url or "/api/v2/instagram" in r.url) else None)
    page.goto("https://fastdl.app/en", wait_until="domcontentloaded", timeout=60000)
    page.wait_for_timeout(3000)

    # dump every input + button on the mobile page
    controls = page.evaluate("""() => {
      const inputs=[...document.querySelectorAll('input')].map(i=>({id:i.id,name:i.name,type:i.type,cls:i.className,ph:i.placeholder}));
      const btns=[...document.querySelectorAll('button, a.button, [role=button], input[type=submit]')].map(b=>({tag:b.tagName,type:b.type,cls:b.className,txt:(b.textContent||b.value||'').trim().slice(0,25)}));
      const form=document.querySelector('form');
      return {inputs, btns, formHTML: form?form.outerHTML.slice(0,500):'NO FORM'};
    }""")
    print("INPUTS:", json.dumps(controls["inputs"], indent=1))
    print("BUTTONS:", json.dumps(controls["btns"], indent=1))
    print("FORM:", controls["formHTML"])

    # replicate the app: native setter + input + Enter, THEN also click a search button
    page.evaluate("""(T)=>{
      const inp=document.querySelector('#search-form-input')||document.querySelector("input[type='text']");
      if(!inp) return;
      const set=Object.getOwnPropertyDescriptor(window.HTMLInputElement.prototype,'value').set; set.call(inp,T);
      inp.dispatchEvent(new Event('input',{bubbles:true}));
      inp.dispatchEvent(new KeyboardEvent('keydown',{key:'Enter',keyCode:13,which:13,bubbles:true}));
    }""", TARGET)
    page.wait_for_timeout(1500)
    links1 = page.evaluate("""()=>document.querySelectorAll('a[href*="media.fastdl.app/get"],a[href*="cdninstagram"]').length""")
    print("after Enter: links=", links1, "api=", api[-3:])

    # now explicitly click the most likely search button
    clicked = page.evaluate("""()=>{
      const cands=[...document.querySelectorAll('button,[role=button],input[type=submit],a')];
      const b=cands.find(x=>/download|search|get|go/i.test((x.textContent||x.value||'')) && !/paste/i.test(x.textContent||''));
      if(b){b.click(); return (b.textContent||b.value||b.className).trim().slice(0,30);} return 'NONE';
    }""")
    print("clicked button:", clicked)
    page.wait_for_timeout(7000)
    out = page.evaluate("""()=>{
      const links=[...document.querySelectorAll('a[href*="media.fastdl.app/get"],a[href*="cdninstagram"],a[href*="fbcdn"]')].map(a=>a.href.slice(0,80));
      const body=(document.body.innerText||'').replace(/\\s+/g,' ').slice(0,300);
      return {n:links.length, links:links.slice(0,5), body};
    }""")
    print("after click: n=", out["n"])
    print("sample:", json.dumps(out["links"], indent=1))
    print("BODY:", out["body"])
    print("API CALLS:", json.dumps(api[-5:], indent=1))
    page.screenshot(path="mob.png")
    b.close()

with sync_playwright() as pw:
    run(pw)
