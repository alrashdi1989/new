"""Probe: does TikTok's item_list response carry each video's download URL?

Runs gallery-dl's own profile-listing API path (no impersonation) and inspects
the itemStructs it returns, the same objects snapext's direct-extract patch
feeds to _extract_video. Prints, per item, whether video.bitrateInfo / playAddr
(or imagePost) are present -- i.e. whether the listing alone is enough to
download without a per-video page fetch.
"""
import sys, json, traceback

PROFILE = sys.argv[1] if len(sys.argv) > 1 else "https://www.tiktok.com/@tiktok/posts"

import gallery_dl
from gallery_dl import config, extractor
from gallery_dl.extractor import tiktok

config.set((), "impersonate", False)

ex = extractor.find(PROFILE)
ex.initialize()
print("gallery-dl", gallery_dl.version.__version__, "| extractor:", ex.__class__.__name__)

try:
    posts = ex.posts()
except Exception as exc:
    print("posts() raised:", repr(exc))
    traceback.print_exc()
    sys.exit(0)

if isinstance(posts, dict):
    items = list(posts.items())
    print(f"listing returned {len(items)} posts (dict with itemStructs)")
    checked = 0
    for url, it in items:
        if it is None:
            print("  -", url, "-> itemStruct is None")
            continue
        v = it.get("video") or {}
        has_bitrate = bool(v.get("bitrateInfo"))
        has_playaddr = bool(v.get("playAddr"))
        is_img = "imagePost" in it
        print(f"  - id={it.get('id')} img={is_img} bitrateInfo={has_bitrate} "
              f"playAddr={has_playaddr}")
        checked += 1
        if checked >= 5:
            break
    # Prove downloadability without a page fetch:
    def boom(*a, **k):
        raise AssertionError("per-video page fetch attempted")
    ex._extract_rehydration_data = boom
    try:
        first = next((it for _, it in items if it and "video" in it), None)
        if first:
            u = ex._extract_video(first)
            print("extract_video (no page fetch) ->", (u or "")[:70], "OK" if u else "EMPTY")
    except Exception as exc:
        print("extract_video raised:", repr(exc))
else:
    print("listing returned a", type(posts).__name__, "(no itemStructs):", list(posts)[:3])
