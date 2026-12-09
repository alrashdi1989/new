"""
Instagram *without logging in*.

Logged-out Instagram returns nothing to an app, even when it pretends to be a
real browser, so this route borrows a public downloader site (fastdl.app). Its
own page runs in the app's WebView and does the hard part Instagram guards
heavily: signing the request and clearing the browser check. We never re-create
that signing here (the site rotates it to stop exactly that); the WebView lets
the site's own code do it, and a person can solve a one-off captcha if the site
ever shows one.

The WebView hands back the download links the site rendered. Each is a wrapper
URL of the form  https://media.fastdl.app/get?...&uri=<url-encoded CDN link> .
We unwrap the `uri` and fetch the bytes straight from Instagram's own public
CDN (scontent-*.cdninstagram.com / *.fbcdn.net), which needs no login and no
signature — so the actual download is plain and robust.

No Kivy here: the WebView part lives in main.py (it needs the screen); this
module is the url parsing, the un-wrapping, and the plain download that the
background service runs.
"""

import os
import re
import time
import hashlib
from urllib.parse import urlparse, parse_qs, unquote

import dlarchive

UA = ("Mozilla/5.0 (Linux; Android 13; SM-S918B) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/120.0.0.0 Mobile Safari/537.36")

FASTDL = "https://fastdl.app/en"

_POST = re.compile(r"instagram\.com/(?:[\w.]+/)?(p|reel|reels|tv)/([\w-]+)", re.I)
_PROFILE = re.compile(r"^https?://(?:www\.|m\.)?instagram\.com/([\w.][\w.]*?)/?(?:\?.*)?$", re.I)
_STORY = re.compile(r"instagram\.com/stories/([\w.]+)", re.I)

_RESERVED = {"p", "reel", "reels", "tv", "stories", "explore", "accounts",
             "direct", "about", "developer", "legal"}


def classify(url):
    """Return (kind, name) for an Instagram url.
    kind is "post" (single post/reel), "story", or "profile"; name is the
    shortcode (posts) or the username (profiles/stories), used for the folder."""
    m = _STORY.search(url)
    if m:
        return "story", m.group(1)
    m = _POST.search(url)
    if m:
        return "post", m.group(2)
    m = _PROFILE.match(url.strip())
    if m and m.group(1).lower() not in _RESERVED:
        return "profile", m.group(1)
    return "post", "instagram"


def unwrap(href):
    """A fastdl 'media.fastdl.app/get?...&uri=<cdn>' wrapper -> the raw CDN url.
    Anything else is returned unchanged (it may already be a CDN url)."""
    try:
        p = urlparse(href)
        if "fastdl" in (p.netloc or "") and "/get" in (p.path or ""):
            q = parse_qs(p.query)
            if q.get("uri"):
                return unquote(q["uri"][0])
    except Exception:
        pass
    return href


def is_media(cdn):
    u = (cdn or "").lower()
    return ("cdninstagram" in u or "fbcdn" in u or ".mp4" in u
            or ".jpg" in u or ".jpeg" in u or ".webp" in u or ".heic" in u or ".png" in u)


def media_id(cdn):
    """A stable id for one piece of media, so re-downloading a profile skips
    what's already saved. Instagram's rendition URLs change (signatures rotate),
    but the cache key / media number inside them stays put."""
    try:
        q = parse_qs(urlparse(cdn).query)
    except Exception:
        q = {}
    if q.get("ig_cache_key"):
        return "igpublic_" + q["ig_cache_key"][0].split(".")[0]
    m = re.search(r"/\d+_(\d+)_\d+_[a-z]\.", cdn)      # <rendition>_<media>_<owner>
    if m:
        return "igpublic_" + m.group(1)
    base = urlparse(cdn).path if cdn else cdn
    return "igpublic_" + hashlib.sha1((base or "").encode()).hexdigest()[:20]


def ext_of(cdn, kind=None):
    path = urlparse(cdn).path.lower() if cdn else ""
    for e in (".mp4", ".jpg", ".jpeg", ".png", ".webp", ".heic"):
        if path.endswith(e):
            return ".jpg" if e == ".jpeg" else e
    low = (cdn or "").lower()
    if kind == "video" or ".mp4" in low:
        return ".mp4"
    return ".jpg"


def items_from_links(hrefs):
    """Turn the WebView's raw href list into download items, de-duplicated by
    media id. Each item: {"url": cdn, "id": media_id, "kind": "video"/"image"}."""
    items, seen = [], set()
    for href in hrefs or []:
        cdn = unwrap(href)
        if not is_media(cdn):
            continue
        mid = media_id(cdn)
        if mid in seen:
            continue
        seen.add(mid)
        kind = "video" if ext_of(cdn) == ".mp4" else "image"
        items.append({"url": cdn, "id": mid, "kind": kind})
    return items


# ----------------------------------------------------------------- downloading

_BAD = re.compile(r'[:?*"<>|\\]')


def _unique(out, user, ext):
    name = (_BAD.sub("_", str(user or "instagram")).strip(" .") or "instagram")
    stamp = time.strftime("%Y-%m-%d %H_%M_%S")
    target, n = os.path.join(out, f"{name} {stamp}{ext}"), 2
    while os.path.exists(target):
        target = os.path.join(out, f"{name} {stamp} ({n}){ext}")
        n += 1
    return target


def _download(sess, url, target):
    tmp = target + ".part"
    with sess.get(url, stream=True, timeout=60) as r:
        r.raise_for_status()
        with open(tmp, "wb") as f:
            for chunk in r.iter_content(65536):
                if chunk:
                    f.write(chunk)
    os.replace(tmp, target)


def run(job):
    """Download job.spec['ig_public'] = {items, data_dir, user, ua}.
    Returns (rc, result) like the gallery-dl path."""
    import requests

    spec = job.spec
    pub = spec["ig_public"]
    items = pub.get("items") or []
    out = spec["out"]
    os.makedirs(out, exist_ok=True)
    user = pub.get("user") or spec.get("user")
    data_dir = pub.get("data_dir")

    have = set(dlarchive.read_entries(data_dir)) if data_dir else set()
    job.total = len(items)
    job.save(count=0, total=job.total, seen=0,
             status=f"{job.prefix}{job.total} items found; downloading…")

    sess = requests.Session()
    sess.headers.update({"User-Agent": pub.get("ua") or UA,
                         "Referer": "https://www.instagram.com/",
                         "Accept": "*/*"})

    new_ids = []
    result = "done"
    for i, it in enumerate(items, 1):
        if job.cancelled():
            result = "cancelled"
            break
        job.posts.add(str(i))
        cdn, mid, kind = it.get("url"), it.get("id"), it.get("kind")
        if not cdn:
            continue
        if mid in have:
            job.skipped += 1
            job.save(count=job.count, total=job.total, seen=len(job.posts),
                     status=job.progress_text())
            continue
        target = _unique(out, user, ext_of(cdn, kind))
        try:
            _download(sess, cdn, target)
        except Exception as e:
            # a single file gone from the CDN (links expire) isn't a job failure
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
        job.notify(f"{job.prefix}@{user}: {job.count} downloaded")

    if data_dir and new_ids:
        dlarchive.merge_entries(data_dir, new_ids)

    if job.cancelled():
        result = "cancelled"
    elif job.count == 0 and job.skipped and not job.download_fails:
        result = "done"            # everything was already saved
    elif job.count == 0 and (job.download_fails or not items):
        job.last_error = ("Nothing could be downloaded. The profile may be "
                          "private, or the links expired — try again.")
        job.hard_errors += 1       # a real failure, not just a few expired links
        result = "error"
    return (0 if result == "done" else 1), result
