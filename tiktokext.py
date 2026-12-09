"""
TikTok without the bot wall, via the app's own in-app browser.

TikTok hands its scraper-blocking "bot page" to anything that doesn't look like
a real browser (the download engine's requests get an empty page -> the
"webapp.video-detail" KeyError). A real WebView *is* a real browser, so it is
served the normal page, whose embedded JSON carries the video. This module

  * pulls the media out of that page JSON (extract_items), and
  * downloads the chosen video/photo straight from TikTok's CDN with the
    browser's own cookies + Referer (run), reusing the global dedup archive.

The WebView part (loading the page, handing back its JSON) lives in main.py; it
needs the screen. No Kivy here so the background service can run the download.
"""

import os
import re
import time
from urllib.parse import urlparse

import dlarchive

UA = ("Mozilla/5.0 (Linux; Android 13; SM-S918B) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/120.0.0.0 Mobile Safari/537.36")

_BAD = re.compile(r'[:?*"<>|\\]')
VIDEO_RE = re.compile(r"/@[\w.-]+/(?:video|photo)/(\d+)")


def is_video_url(url):
    return VIDEO_RE.search(url or "") is not None


def video_id(url):
    m = VIDEO_RE.search(url or "")
    return m.group(1) if m else None


def _best_video_url(video):
    """Pick a download URL from a video object: the un-watermarked download if
    present, else the play URL, else the highest-quality bitrate variant."""
    url = video.get("downloadAddr") or video.get("playAddr")
    if url:
        return url
    for br in (video.get("bitrateInfo") or []):
        ul = ((br.get("PlayAddr") or {}).get("UrlList")) or []
        if ul:
            return ul[-1]
    return None


def _item_to_media(item):
    """One TikTok item (video or photo post) -> list of media dicts."""
    author = ((item.get("author") or {}).get("uniqueId")) or "tiktok"
    vid = str(item.get("id") or "")
    out = []
    image_post = item.get("imagePost") or {}
    if image_post.get("images"):
        for i, im in enumerate(image_post["images"]):
            urls = ((im.get("imageURL") or {}).get("urlList")) or []
            if urls:
                out.append({"url": urls[0], "id": f"tiktok_{vid}_{i}",
                            "kind": "image", "author": author})
        # a slideshow usually has a soundtrack too, but the images are the point
    video = item.get("video") or {}
    if not out and video:
        url = _best_video_url(video)
        if url:
            out.append({"url": url, "id": f"tiktok_{vid}",
                        "kind": "video", "author": author})
    return out


def extract_items(text):
    """Parse the page's __UNIVERSAL_DATA_FOR_REHYDRATION__ (or SIGI_STATE) JSON
    text. Returns (items, note): items is a list of media dicts, or None when
    the page is a bot wall (no video data); note is a short reason string."""
    import json
    if not text:
        return None, "empty"
    text = text.strip()
    if text.startswith("SIGI:"):
        text = text[5:]
        try:
            data = json.loads(text)
        except Exception:
            return None, "unreadable"
        items = []
        for it in (data.get("ItemModule") or {}).values():
            items += _item_to_media(it)
        return (items or None), ("ok" if items else "no-video-detail")
    try:
        data = json.loads(text)
    except Exception:
        return None, "unreadable"
    scope = data.get("__DEFAULT_SCOPE__") or {}
    vd = scope.get("webapp.video-detail")
    if not vd:
        # bot page: only app-context present, no video-detail
        return None, "bot-wall"
    item = (vd.get("itemInfo") or {}).get("itemStruct")
    if not item:
        return None, "status-%s" % vd.get("statusCode")
    media = _item_to_media(item)
    return (media or None), ("ok" if media else "no-media")


# ----------------------------------------------------------------- downloading

def _unique(out, user, ext):
    name = (_BAD.sub("_", str(user or "tiktok")).strip(" .") or "tiktok")
    stamp = time.strftime("%Y-%m-%d %H_%M_%S")
    target, n = os.path.join(out, f"{name} {stamp}{ext}"), 2
    while os.path.exists(target):
        target = os.path.join(out, f"{name} {stamp} ({n}){ext}")
        n += 1
    return target


def _download(sess, url, target):
    tmp = target + ".part"
    with sess.get(url, stream=True, timeout=90) as r:
        r.raise_for_status()
        with open(tmp, "wb") as f:
            for chunk in r.iter_content(65536):
                if chunk:
                    f.write(chunk)
    os.replace(tmp, target)


def run(job):
    """Download job.spec['tiktok_wv'] = {items, data_dir, user, ua, cookie}."""
    import requests

    spec = job.spec
    pub = spec["tiktok_wv"]
    items = pub.get("items") or []
    out = spec["out"]
    os.makedirs(out, exist_ok=True)
    data_dir = pub.get("data_dir")

    have = set(dlarchive.read_entries(data_dir)) if data_dir else set()
    job.total = len(items)
    job.save(count=0, total=job.total, seen=0,
             status=f"{job.prefix}{job.total} to download…")

    sess = requests.Session()
    headers = {"User-Agent": pub.get("ua") or UA,
               "Referer": "https://www.tiktok.com/", "Accept": "*/*"}
    if pub.get("cookie"):
        headers["Cookie"] = pub["cookie"]
    sess.headers.update(headers)

    new_ids = []
    result = "done"
    for i, it in enumerate(items, 1):
        if job.cancelled():
            result = "cancelled"
            break
        job.posts.add(str(i))
        url, mid, kind = it.get("url"), it.get("id"), it.get("kind")
        author = it.get("author") or pub.get("user")
        if not url:
            continue
        if mid in have:
            job.skipped += 1
            job.save(count=job.count, total=job.total, seen=len(job.posts),
                     status=job.progress_text())
            continue
        target = _unique(out, author, ".mp4" if kind == "video" else ".jpg")
        try:
            _download(sess, url, target)
        except Exception as e:
            job.download_fails += 1
            job.log(f"- couldn't get one file ({str(e)[:80]})")
            continue
        job.count += 1
        job.new_files.append(target)
        job.record_file(target)
        job.log("+ " + os.path.basename(target))
        have.add(mid)
        new_ids.append(mid)
        job.save(count=job.count, total=job.total, seen=len(job.posts),
                 status=job.progress_text())
        job.notify(f"{job.prefix}@{author}: {job.count} downloaded")

    if data_dir and new_ids:
        dlarchive.merge_entries(data_dir, new_ids)

    if job.cancelled():
        result = "cancelled"
    elif job.count == 0 and job.skipped and not job.download_fails:
        result = "done"
    elif job.count == 0:
        job.last_error = ("TikTok didn't return any videos. Logging in to "
                          "TikTok in the app usually fixes this.")
        job.hard_errors += 1
        result = "error"
    return (0 if result == "done" else 1), result
