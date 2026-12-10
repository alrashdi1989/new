import json
from playwright.sync_api import sync_playwright

PROFILE = "https://www.tiktok.com/@mrbeast"
UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36")

# the EXACT capture JS the app uses (hook + static parse + scroll + return items)
CAPTURE = open("cap.js").read()

def run(pw):
    b = pw.chromium.launch(args=["--no-sandbox"])
    ctx = b.new_context(user_agent=UA, viewport={"width": 1280, "height": 1600})
    page = ctx.new_page()
    gt = {"item_list": 0}
    page.on("response", lambda r: gt.__setitem__("item_list", gt["item_list"]+1)
            if "/api/post/item_list" in r.url and r.status == 200 else None)
    page.goto(PROFILE, wait_until="domcontentloaded", timeout=60000)
    # simulate the app: start evaluating the capture JS repeatedly AFTER load
    page.wait_for_timeout(2000)
    last = None
    for i in range(12):
        r = json.loads(page.evaluate(CAPTURE))
        mine = r.get("count", 0)
        mb = sum(1 for it in (r.get("items") or []) if (it.get("author") or "").lower() == "mrbeast")
        if i % 2 == 0 or mine:
            print(f"  t{i*1.5:.0f}s  myHookItems={mine}  mrbeast={mb}  status={r.get('status')}  TikTokOwnItemListCalls={gt['item_list']}")
        page.wait_for_timeout(1500)
    b.close()

with sync_playwright() as pw:
    run(pw)
