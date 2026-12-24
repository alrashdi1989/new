"""
Snapchat add-on for the download engine.

Snapchat's public profile page keeps its data in a Next.js __NEXT_DATA__ JSON
block again (it briefly used React "flight" chunks). This extractor reads that
block and pulls the profile's story, saved highlights and Spotlight videos.

Inside props.pageProps:
  story                current story      -> {"snapList": [...]}  (or null)
  curatedHighlights    saved highlights   -> [{"storyTitle", "snapList": [...]}]
  spotlightHighlights  Spotlight          -> [{"snapList": [...]}]

Each snap in a snapList:
  snapMediaType        0 = image, 1 = video
  snapUrls.mediaUrl    the media to download
  snapId.value         id (may be empty for highlights)
  timestampInSec.value when it was posted (epoch seconds)
  snapTitle.value      optional title

Internal URL form:  snapfull:<username>
"""

import json
import re
from datetime import datetime

from gallery_dl import extractor, text
from gallery_dl.extractor.common import Message
from gallery_dl.extractor.snapchat import SnapchatExtractor

# Snapchat now returns 403 to a bare request to www.snapchat.com/@user; it wants
# a full browser header set (a User-Agent alone is not enough — the Sec-Fetch-*
# and Accept headers are what it checks). With these it serves the page as normal.
SNAP_HEADERS = {
    "User-Agent": ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                   "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"),
    "Accept": ("text/html,application/xhtml+xml,application/xml;q=0.9,"
               "image/avif,image/webp,*/*;q=0.8"),
    "Accept-Language": "en-US,en;q=0.9",
    "Upgrade-Insecure-Requests": "1",
    "Sec-Fetch-Dest": "document",
    "Sec-Fetch-Mode": "navigate",
    "Sec-Fetch-Site": "none",
    "Sec-Fetch-User": "?1",
}

_NEXT = re.compile(
    r'<script id="__NEXT_DATA__" type="application/json">(.*?)</script>', re.S)


def _next_data(html):
    """Return the parsed __NEXT_DATA__ JSON, or None."""
    m = _NEXT.search(html)
    if not m:
        return None
    try:
        return json.loads(m.group(1))
    except ValueError:
        return None


def _val(x):
    """Snapchat wraps many scalars as {"value": ...}; unwrap them."""
    if isinstance(x, dict):
        return x.get("value")
    return x


def _media_id(src):
    """The CDN's own media key, taken from the download URL itself, e.g.
    https://cf-st.sc-cdn.net/d/kocsASE6WQYpTzOML1nHU.400?mo=...  ->
    "kocsASE6WQYpTzOML1nHU". This is what we use to remember a snap has already
    been downloaded: it is the same no matter how Snapchat restructures the
    page, and it exists for every snap (stories, highlights and Spotlight),
    unlike snapId which is blank for saved highlights. So a future change to the
    page format won't make the app re-download files you already have."""
    seg = src.split("?", 1)[0].rsplit("/", 1)[-1]   # last path part, no query
    return seg.split(".", 1)[0] or seg              # drop size/variant suffix


def _snaps_from(group):
    """Normalize one story/highlight group's snapList into snap dicts."""
    out = []
    if not isinstance(group, dict):
        return out
    gtitle = _val(group.get("storyTitle")) or ""
    for s in group.get("snapList") or []:
        if not isinstance(s, dict):
            continue
        urls = s.get("snapUrls") or {}
        src = urls.get("mediaUrl")
        if not src or not isinstance(src, str):
            continue
        ts = _val(s.get("timestampInSec"))
        try:
            ts = int(ts) if ts else None
        except (ValueError, TypeError):
            ts = None
        out.append({
            "kind": "video" if s.get("snapMediaType") == 1 else "image",
            "id": _media_id(src), "src": src,
            "title": _val(s.get("snapTitle")) or gtitle or "",
            "ts": ts,
        })
    return out


def _parse_next_data(html, groups):
    """Format A: a Next.js __NEXT_DATA__ JSON blob."""
    data = _next_data(html)
    if not data:
        return
    pp = ((data.get("props") or {}).get("pageProps")) or {}
    groups["story"] += _snaps_from(pp.get("story"))
    for g in pp.get("curatedHighlights") or []:
        groups["story"] += _snaps_from(g)
    for g in pp.get("spotlightHighlights") or []:
        groups["spotlight"] += _snaps_from(g)


# Format B: React Server Component "flight" chunks (self.__next_f.push([1,"..."])).
# Snapchat flips between this and __NEXT_DATA__, so we read both.
_FLIGHT = re.compile(r'self\.__next_f\.push\(\[1,\s*"((?:[^"\\]|\\.)*)"\]\)')
_PLAYBACK = re.compile(r'"playback":\s*\{')


def _flight_text(html):
    out = []
    for c in _FLIGHT.findall(html):
        try:
            out.append(json.loads('"' + c + '"'))
        except ValueError:
            pass
    return "".join(out)


def _balanced(s, start):
    """Return the JSON object text that starts at s[start] == '{'."""
    depth = 0
    instr = esc = False
    for i in range(start, len(s)):
        ch = s[i]
        if esc:
            esc = False
        elif ch == "\\":
            esc = True
        elif ch == '"':
            instr = not instr
        elif not instr:
            if ch == "{":
                depth += 1
            elif ch == "}":
                depth -= 1
                if depth == 0:
                    return s[start:i + 1]
    return None


def _parse_flight(html, groups):
    flight = _flight_text(html)
    if not flight:
        return
    for m in _PLAYBACK.finditer(flight):
        brace = flight.find("{", m.end() - 1)
        obj = _balanced(flight, brace) if brace != -1 else None
        if not obj:
            continue
        try:
            pb = json.loads(obj)
        except ValueError:
            continue
        if not isinstance(pb, dict):
            continue
        kind = pb.get("kind")
        if kind == "spotlight":
            vid = pb.get("video")
            if not isinstance(vid, dict):
                continue
            src = vid.get("videoUrl")
            if not src or not isinstance(src, str):
                continue
            ts = vid.get("uploadTimestampMs")
            try:
                ts = int(ts) // 1000 if ts else None
            except (ValueError, TypeError):
                ts = None
            groups["spotlight"].append({
                "kind": "video", "id": _media_id(src), "src": src,
                "title": "", "ts": ts,
            })
        elif kind == "story":
            seq = pb.get("sequence")
            items = seq.get("items") if isinstance(seq, dict) else None
            if not isinstance(items, list):
                continue
            dms = pb.get("dateMs")
            try:
                base_ts = int(dms) // 1000 if dms else None
            except (ValueError, TypeError):
                base_ts = None
            title = pb.get("title") or ""
            for it in items:
                if not isinstance(it, dict):
                    continue
                src = it.get("src")
                if not src or not isinstance(src, str):
                    continue
                groups["story"].append({
                    "kind": "video" if it.get("kind") == "video" else "image",
                    "id": _media_id(src), "src": src,
                    "title": title, "ts": base_ts,
                })


def parse_profile(html):
    """All media on the profile, grouped. Returns a dict:
    {"story": [snap, ...], "spotlight": [snap, ...]} where each snap is
    {kind, id, src, title, ts}. Reads both page formats Snapchat uses."""
    groups = {"story": [], "spotlight": []}
    try:
        _parse_next_data(html, groups)
    except Exception:
        groups = {"story": [], "spotlight": []}
    if not (groups["story"] or groups["spotlight"]):
        try:
            _parse_flight(html, groups)    # the other format
        except Exception:
            pass

    for name, lst in groups.items():       # drop duplicates within a section
        seen, uniq = set(), []
        for s in lst:
            if s["id"] in seen:
                continue
            seen.add(s["id"])
            uniq.append(s)
        groups[name] = uniq
    return groups


class SnapchatFullExtractor(SnapchatExtractor):
    subcategory = "full"
    pattern = r"snapfull:([^/?#\s]+)"
    example = "snapfull:username"
    archive_fmt = "{file_id}"

    def items(self):
        user = self.groups[0]
        self.session.headers.update(SNAP_HEADERS)   # else Snapchat 403s the page
        html = self.request(f"{self.root}/@{user}").text
        groups = parse_profile(html)

        wanted = self.config("sections")
        if wanted:
            if isinstance(wanted, str):
                wanted = [w.strip() for w in wanted.split(",")]
            wanted = {w.lower() for w in wanted}
        else:
            wanted = {"story", "highlights", "spotlight"}
        story_on = bool(wanted & {"story", "stories", "highlights"})
        spot_on = "spotlight" in wanted

        sections = []
        if story_on and groups["story"]:
            sections.append(("Story", groups["story"]))
        if spot_on and groups["spotlight"]:
            sections.append(("Spotlight", groups["spotlight"]))

        total = sum(len(s) for _, s in sections)
        if not total:
            if wanted <= {"none", ""}:
                self.log.info("Nothing selected for Snapchat (pick Stories, Highlights "
                              "or Spotlight)")
            else:
                self.log.info("@%s has nothing public in the selected sections right now", user)
            yield Message.Directory, "", {"user": user, "category": "snapchat"}
            return

        num = 0
        for section, snaps in sections:
            yield Message.Directory, "", {"user": user, "section": section,
                                          "category": "snapchat"}
            for snap in snaps:
                num += 1
                is_video = snap["kind"] == "video"
                date = None
                if snap.get("ts"):
                    try:
                        date = datetime.utcfromtimestamp(snap["ts"])
                    except (ValueError, OSError, TypeError):
                        date = None
                data = {
                    "user": user, "section": section, "category": "snapchat",
                    "subcategory": "full", "id": snap["id"][:16] or str(num),
                    "file_id": snap["id"], "num": num, "title": snap["title"],
                    "date": date, "_total": total,
                    "extension": "mp4" if is_video else "jpg",
                }
                yield Message.Url, snap["src"], data


_registered = False


def _patch_tiktok_ytdl_fallback():
    """If listing a TikTok profile through yt-dlp fails, fall back to the
    engine's own method instead of stopping the download."""
    from gallery_dl.extractor import tiktok
    original = tiktok.TiktokPostsExtractor._extract_posts_ytdl

    def safe(self, profile_url):
        try:
            return original(self, profile_url)
        except BaseException as exc:          # yt-dlp raises DownloadError / SystemExit
            if isinstance(exc, KeyboardInterrupt):
                raise
            self.log.warning("yt-dlp couldn't list this profile (%s); trying another way",
                             str(exc).splitlines()[0][:160])
            return []

    tiktok.TiktokPostsExtractor._extract_posts_ytdl = safe


FB_NO_PHOTOS = "Facebook didn't show this profile's photos"


def _patch_facebook_profile():
    """When Facebook's profile page has no photo album (logged out, private
    photos, or a layout the engine can't read), explain it instead of crashing
    with KeyError: 'set_id'."""
    from gallery_dl.extractor import facebook
    original = facebook.FacebookExtractor._extract_profile_page

    def safe(self, url):
        user = original(self, url) or {}
        if not user.get("set_id"):
            try:
                # A real Facebook session needs c_user AND xs. c_user alone (the
                # app may show "Signed in") is not authenticated.
                logged_in = self.cookies_check(("c_user", "xs"))
            except Exception:
                logged_in = False
            if not logged_in:
                # A personal Facebook profile only shows its photos to a
                # logged-in request (unlike a public Page), so without a complete
                # login there's nothing to read.
                self.log.warning("%s — your Facebook login is missing or "
                                 "incomplete. In the app, Sign out of Facebook and "
                                 "log in again (fully), then try again. (A "
                                 "reinstall clears the login.)", FB_NO_PHOTOS)
            else:
                # Logged in but still no album: the profile has no downloadable
                # photo set -- usually a creator who posts mostly Reels/videos,
                # which Facebook doesn't allow listing in bulk.
                self.log.warning("%s — you're logged in, but this profile has no "
                                 "downloadable photo album (it likely posts mostly "
                                 "Reels/videos, which can't be grabbed in bulk).",
                                 FB_NO_PHOTOS)
            user = dict(user)
            user["set_id"] = ""
        return user

    facebook.FacebookExtractor._extract_profile_page = safe


def _patch_tiktok_direct_extract():
    """Download a TikTok profile from the data the listing already fetched.

    gallery-dl lists a profile through TikTok's item_list API (which works on a
    normal connection), and that response already contains every post's full
    data (video URLs, images, music). But gallery-dl throws that data away and
    then re-fetches each individual video's web page to extract it -- and that
    per-video page is 403-blocked unless the request impersonates a browser
    (curl_cffi), which won't load on Android. So listing worked but every new
    download failed with 403.

    This patch makes the profile extractor build each post straight from the
    itemStruct the listing already holds, skipping the per-video page fetch (and
    with it the impersonation requirement). Single-video links, which have no
    pre-fetched data, fall back to gallery-dl's original fetch unchanged. The
    extraction reuses gallery-dl's own _extract_video / filename / archive logic,
    so filenames and dedup keys are identical to before -- already-downloaded
    files are still skipped, not re-fetched.
    """
    from gallery_dl.extractor import tiktok

    original_items = tiktok.TiktokExtractor.items

    def _emit_post(self, post, tiktok_url):
        """gallery-dl's own per-post emission, run on a ready itemStruct."""
        post["user"] = \
            (a := post.get("author")) and a["uniqueId"] or ""
        post["date"] = self.parse_timestamp(post["createTime"])
        post["post_type"] = "image" if "imagePost" in post else "video"
        original_title = title = post["desc"]

        yield Message.Directory, "", post
        ytdl_media = False

        if "imagePost" in post:
            if self.photo:
                if not original_title:
                    title = f"TikTok photo #{post['id']}"
                for i, img in enumerate(post["imagePost"]["images"], 1):
                    url = img["imageURL"]["urlList"][0]
                    text.nameext_from_url(url, post)
                    post.update({
                        "type"   : "image",
                        "image"  : img,
                        "title"  : title,
                        "num"    : i,
                        "file_id": post["filename"].partition("~")[0],
                        "width"  : img["imageWidth"],
                        "height" : img["imageHeight"],
                    })
                    yield Message.Url, url, post
            if self.audio and "music" in post:
                if self.audio == "ytdl":
                    ytdl_media = "audio"
                elif url := self._extract_audio(post):
                    yield Message.Url, url, post
        elif "video" in post:
            # TikTok's video CDN 403s a direct download without browser
            # impersonation (curl_cffi, which won't load on Android), so the
            # video itself is handed to yt-dlp, which fetches it without
            # impersonation. Photos download fine directly (above).
            if self.video == "ytdl":
                ytdl_media = "video"
            elif self.video and (url := self._extract_video(post)):
                yield Message.Url, url, post
                post.pop("_fallback", None)
            if self.cover:
                for url in self._extract_covers(post, "video"):
                    yield Message.Url, url, post
                    if self.cover != "all":
                        break
            if self.subtitles:
                for url in self._extract_subtitles(post, "video"):
                    yield Message.Url, url, post
                for k in ("subtitle_lang_id", "subtitle_lang_codename",
                          "subtitle_format", "subtitle_version",
                          "subtitle_source"):
                    post.pop(k, None)

        if ytdl_media:
            # Same archive key as the direct path: {id}_0_ -> dedup unchanged.
            if not original_title:
                title = f"TikTok {ytdl_media} #{post['id']}"
            post.update({
                "type"     : ytdl_media,
                "image"    : None,
                "filename" : "",
                "extension": "mp3" if ytdl_media == "audio" else "mp4",
                "title"    : title,
                "num"      : 0,
                "file_id"  : "",
                "width"    : 0,
                "height"   : 0,
            })
            yield Message.Url, "ytdl:" + tiktok_url, post

    def items(self):
        posts = self.posts()
        # The API listing returns {url: itemStruct}; a bare list / {url: None}
        # (single videos, yt-dlp listing) has nothing pre-fetched.
        prefetched = {}
        if isinstance(posts, dict):
            prefetched = {self._sanitize_url(u): v
                          for u, v in posts.items() if v}
        if not prefetched:
            yield from original_items(self)
            return

        for tiktok_url in posts:
            try:
                tiktok_url = self._sanitize_url(tiktok_url)
                post = prefetched.get(tiktok_url)
                if post is None:
                    # a post the listing didn't carry -- fetch it the old way
                    data = self._extract_rehydration_data(tiktok_url)
                    if "webapp.video-detail" not in data:
                        tiktok_url = self._sanitize_url(
                            data["seo.abtest"]["canonical"])
                        data = self._extract_rehydration_data(tiktok_url)
                    video_detail = data["webapp.video-detail"]
                    if not self._check_status_code(
                            video_detail, tiktok_url, "post"):
                        continue
                    post = video_detail["itemInfo"]["itemStruct"]
                yield from _emit_post(self, post, tiktok_url)
            except Exception as exc:
                self.log.traceback(exc)
                self.log.error("%s: Failed to extract post (%s: %s)",
                               tiktok_url, exc.__class__.__name__, exc)

    tiktok.TiktokExtractor.items = items


def register():
    global _registered
    if not _registered:
        extractor.add(SnapchatFullExtractor)
        for patch in (_patch_tiktok_ytdl_fallback, _patch_tiktok_direct_extract,
                      _patch_facebook_profile):
            try:
                patch()
            except Exception:
                pass
        _registered = True
