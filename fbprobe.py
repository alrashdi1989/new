"""Does gallery-dl still extract Facebook photos at all? Test a public Page
(public logged-out) to isolate extractor-broken vs login/profile-specific."""
import sys
import gallery_dl
from gallery_dl import config, extractor
config.clear()
print("gallery-dl", gallery_dl.version.__version__)
for url in ["https://www.facebook.com/NintendoAmerica/photos",
            "https://www.facebook.com/NintendoAmerica"]:
    print("\n=== ", url)
    try:
        ex = extractor.find(url)
        ex.initialize()
        print("extractor:", ex.__class__.__name__)
        user = ex._extract_profile_page(url) if hasattr(ex,"_extract_profile_page") else None
        if user is not None:
            print("set_id:", repr(user.get("set_id")), "| user keys:", list(user)[:6])
    except Exception as e:
        print("raised:", repr(e)[:200])
