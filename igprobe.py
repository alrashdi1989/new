import re, json, sys
from playwright.sync_api import sync_playwright

TARGETS = [
    ("post_egg", "https://www.instagram.com/p/BsOGulcndj-/"),
    ("profile_nasa", "https://www.instagram.com/nasa/"),
]

def run(pw):
    browser = pw.chromium.launch(args=["--no-sandbox"])
    ctx = browser.new_context(
        user_agent=("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                    "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"),
        viewport={"width": 1280, "height": 1600})
    page = ctx.new_page()
    cdn_hits = []
    def on_resp(r):
        u = r.url
        if ("cdninstagram" in u or "fbcdn" in u) and (".mp4" in u or ".jpg" in u or ".webp" in u or ".heic" in u):
            cdn_hits.append(u.split("?")[0])
        if "/api/convert" in u or "/api/v2/instagram" in u:
            try:
                body = r.text()
            except Exception:
                body = "<no body>"
            print(f"\n### API {r.status} {u}\n{body[:1500]}")
    page.on("response", on_resp)

    for label, turl in TARGETS:
        print(f"\n========== {label}: {turl} ==========")
        cdn_hits.clear()
        try:
            page.goto("https://fastdl.app/en", wait_until="domcontentloaded", timeout=60000)
            page.wait_for_timeout(2500)
            # find the search input
            inp = page.query_selector("input#search-form-input, input[name='url'], input[type='search'], input[type='text'], form input")
            if not inp:
                print("NO INPUT FOUND. page inputs:",
                      [page.evaluate("els=>els.map(e=>e.outerHTML)",
                                     page.query_selector_all("input"))])
                continue
            inp.fill(turl)
            # submit: click the search button or press Enter
            btn = page.query_selector("button[type='submit'], form button, .search-form__button, button.btn")
            if btn:
                btn.click()
            else:
                inp.press("Enter")
            page.wait_for_timeout(9000)
            # look for rendered download links
            links = page.evaluate("""() => {
                const out = [];
                document.querySelectorAll('a').forEach(a=>{
                   const h=a.href||''; const t=(a.textContent||'').trim().slice(0,30);
                   if(h.includes('cdninstagram')||h.includes('fbcdn')||a.hasAttribute('download')||/download/i.test(a.className))
                      out.push([t,h.slice(0,120)]);
                });
                return out.slice(0,25);
            }""")
            print("RENDERED LINKS:", json.dumps(links, indent=1))
            print("NETWORK CDN HITS:", cdn_hits[:20])
            # capture result container classes for selectors
            cont = page.evaluate("""() => {
                const c = document.querySelector('.download-items, .results, #search-result, .media-content, .output');
                return c ? c.className+' :: '+c.innerHTML.slice(0,600) : 'NO RESULT CONTAINER';
            }""")
            print("RESULT CONTAINER:", cont[:800])
            page.screenshot(path=f"shot_{label}.png", full_page=False)
            # detect captcha / challenge
            txt = (page.inner_text("body"))[:400]
            if re.search(r'captcha|challenge|verify you are human|cloudflare', txt, re.I):
                print("!! CHALLENGE TEXT PRESENT:", txt)
        except Exception as e:
            print(f"ERR {label}:", repr(e))
            try: page.screenshot(path=f"err_{label}.png")
            except Exception: pass
    browser.close()

with sync_playwright() as pw:
    run(pw)
