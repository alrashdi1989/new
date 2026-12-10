import json
from playwright.sync_api import sync_playwright

PROFILE = "https://www.tiktok.com/@mrbeast"
UA = ("Mozilla/5.0 (Linux; Android 13; SM-S918B) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/120.0.0.0 Mobile Safari/537.36")
CAPTURE = open("cap.js").read()

def run(pw):
    b = pw.chromium.launch(args=["--no-sandbox"])
    ctx = b.new_context(user_agent=UA, viewport={"width": 412, "height": 915},
                        is_mobile=True, has_touch=True)
    page = ctx.new_page()
    il = {"n": 0}
    page.on("response", lambda r: il.__setitem__("n", il["n"]+1)
            if "/api/post/item_list" in r.url and r.status == 200 else None)
    page.goto(PROFILE, wait_until="domcontentloaded", timeout=60000)
    # is it the profile grid, or did it bounce to For You / app page?
    path0 = page.evaluate("() => location.pathname")
    print("landed path:", path0)
    page.wait_for_timeout(2000)
    for i in range(12):
        r = json.loads(page.evaluate(CAPTURE))
        items = r.get("items") or []
        mb = sum(1 for it in items if (it.get("author") or "").lower() == "mrbeast")
        authors = {}
        for it in items:
            a = (it.get("author") or "?").lower(); authors[a] = authors.get(a, 0)+1
        if i % 2 == 0 or mb:
            top = sorted(authors.items(), key=lambda x:-x[1])[:4]
            print(f"  t{i*1.5:.0f}s total={r.get('count')} mrbeast={mb} itemListCalls={il['n']} path={page.evaluate('()=>location.pathname')} authors={top}")
        page.wait_for_timeout(1500)
    b.close()

with sync_playwright() as pw:
    run(pw)
