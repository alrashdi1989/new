"""
Download engine shared by the app (desktop) and the Android background service.

A job is described by a dict:
    {"args": [...gallery-dl args...], "out": folder, "site": "x"|"tiktok"|"snapchat",
     "user": name, "status_dir": folder for job.json / job.log / cancel}

Progress is written to files in status_dir so the app can show it even when
the download runs in a separate background process.
"""

import io
import json
import logging
import os
import re
import sys
import threading
import time

MEDIA_EXT = (".jpg", ".jpeg", ".png", ".webp", ".mp4", ".mov", ".m4v", ".webm")


def paths(status_dir):
    return (os.path.join(status_dir, "job.json"),
            os.path.join(status_dir, "job.log"),
            os.path.join(status_dir, "cancel"))


def files_path(status_dir):
    """List of full paths saved during the current download (one per line)."""
    return os.path.join(status_dir, "job.files")


def read_status(status_dir):
    try:
        with open(paths(status_dir)[0], encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return None


def request_cancel(status_dir):
    try:
        open(paths(status_dir)[2], "w").close()
    except Exception:
        pass


SITE = {"x": "X", "tiktok": "TikTok", "snapchat": "Snapchat", "instagram": "Instagram",
        "facebook": "Facebook", "youtube": "YouTube", "web": "the website"}


def normalize_facebook_url(final):
    """Turn whatever a shared link opened into a link the engine can download."""
    import re
    from urllib.parse import urlsplit, parse_qs
    m = re.search(r"/(?:reel|reels)/(\d+)", final) or re.search(r"[?&]v=(\d+)", final) \
        or re.search(r"/videos/(?:[^/?#]+/)?(\d+)", final)
    if m:
        return f"https://www.facebook.com/watch/?v={m.group(1)}"
    parts = urlsplit(final)
    path = parts.path.rstrip("/")
    if re.search(r"/(photo|photo\.php|media/set)", path):
        album = parse_qs(parts.query).get("set", [""])[0]
        if album:
            return f"https://www.facebook.com/media/set/?set={album}"
        return final.replace("facebook.com/photo.php?", "facebook.com/photo/?")
    if path.endswith("profile.php"):
        pid = parse_qs(parts.query).get("id", [""])[0]
        if pid:
            return f"https://www.facebook.com/{pid}/photos"
    m = re.fullmatch(r"/(?:people/[^/]+/)?([\w.-]+)", path)
    if m and m.group(1) not in ("share", "watch", "login", "login.php"):
        return f"https://www.facebook.com/{m.group(1)}/photos"
    return final


def resolve_facebook_share(url, cookies=None):
    """Follow a facebook.com/share/... or fb.watch link to the real profile/post."""
    import re
    import requests
    headers = {
        "User-Agent": ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                       "(KHTML, like Gecko) Chrome/128.0 Safari/537.36"),
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
        "Accept-Language": "en-US,en;q=0.9",
        "Sec-Fetch-Dest": "document",
        "Sec-Fetch-Mode": "navigate",
        "Sec-Fetch-Site": "none",
        "Sec-Fetch-User": "?1",
        "Upgrade-Insecure-Requests": "1",
    }
    r = requests.get(url, headers=headers, cookies=cookies or {},
                     allow_redirects=True, timeout=30)
    final = r.url
    if re.search(r"facebook\.com/share/|fb\.watch/", final):
        # Not forwarded: the page still names the real address.
        html = r.text
        m = (re.search(r'property="og:url"\s+content="([^"]+)"', html)
             or re.search(r'rel="canonical"\s+href="([^"]+)"', html))
        if m:
            final = m.group(1).replace("&amp;", "&")
    return normalize_facebook_url(final)


def friendly_error(rc, site, detail=""):
    name = SITE.get(site, "The site")
    d = detail.lower()
    if site == "tiktok" and ("could not extract any" in d or "need cookies" in d
                             or "provide valid cookies" in d):
        return ("TikTok didn't show this profile's videos. Log in to TikTok in the app "
                "(TikTok account → Log in), then try again.")
    if site == "facebook" and ("photo list" in d or "set_id" in d):
        return ("Facebook didn't show this profile's photo list. Open one of their photos, "
                "tap Share → Copy link, and paste that link: the app downloads that whole album.")
    if site == "web" and ("unsupported url" in d or "no suitable extractor" in d
                          or "no video formats" in d):
        return ("Nothing to download was found on this page. The site may not be "
                "supported, or the video is DRM-protected.")
    if site == "web" and "drm" in d:
        return "This video is DRM-protected, so it can't be downloaded."
    if site == "youtube" and ("sign in to confirm" in d or "not a bot" in d):
        return "YouTube asked to confirm you're not a bot. Try again later or on another network."
    if site == "youtube" and ("private video" in d or "members-only" in d or "join this channel" in d):
        return "This YouTube video is private or members-only."
    if site == "youtube" and ("age" in d and "confirm" in d):
        return "This YouTube video is age-restricted and needs a signed-in account."
    if site == "facebook" and "didn't show this profile's photos" in d:
        return ("Facebook didn't show this profile's photos. Make sure you're logged in "
                "to Facebook in the app; if you are, the photos may not be public.")
    if site == "facebook" and "temporarily blocked" in d:
        return "Facebook temporarily blocked viewing. Wait a few hours or use another account."
    if site == "facebook" and ("unsupported url" in d or "no suitable extractor" in d):
        return ("This kind of Facebook link isn't supported. Use a profile/page, photo, "
                "album, video or reel link.")
    if site == "tiktok" and ("403" in d or "captcha" in d or "verify" in d or (rc and rc & 8)):
        return ("TikTok blocked the request. Log in to TikTok in the app "
                "(or wait a few hours), then try again.")
    if rc and rc & 16 or "401" in d or "login" in d or "auth" in d:
        return f"{name} needs you to be logged in."
    if "404" in d or "not found" in d or "does not exist" in d or "suspended" in d:
        return "Profile or post not found (check the link)."
    if "429" in d or "rate limit" in d:
        return f"{name} is limiting requests. Try again in 15 minutes."
    if "403" in d or (rc and rc & 8):
        return f"{name} blocked the request. Try again later."
    if "private" in d or "protected" in d:
        return "This account is private."
    if rc and rc & 4:
        return f"{name} refused the request or the content is unavailable."
    return f"Something went wrong (code {rc})."


class _LineWriter(io.TextIOBase):
    def __init__(self, callback):
        self.cb, self.buf = callback, ""

    def write(self, s):
        self.buf += s
        while "\n" in self.buf:
            line, self.buf = self.buf.split("\n", 1)
            if line.strip():
                self.cb(line.rstrip())
        return len(s)

    def flush(self):
        pass


class Job:
    def __init__(self, spec, scan=None, notify=None, pos=(1, 1), first=None):
        self.spec = spec
        self.pos = pos
        self.first = (pos[0] == 1) if first is None else first   # first job of this worker
        self.prefix = f"[{pos[0]}/{pos[1]}] " if pos[1] > 1 else ""
        self.scan = scan or (lambda paths: None)
        self.notify = notify or (lambda text, done=False: None)
        os.makedirs(spec["status_dir"], exist_ok=True)
        self.status_path, self.log_path, self.cancel_path = paths(spec["status_dir"])
        self.count = 0
        self.new_files = []
        self.total = 0
        self.last_error = ""
        self.download_fails = 0      # individual media that 404'd (gone from the server)
        self.hard_errors = 0         # real failures (extraction, login, network…)
        self.posts = set()
        self.story_items = []        # story files of this run, in order (new + already saved)
        self.skipped = 0             # files already downloaded before
        self.job_files = []          # every new file of this job
        self.state = {"state": "running", "count": 0, "site": spec["site"],
                      "user": spec["user"], "out": spec["out"],
                      "started": time.time(), "beat": time.time(),
                      "status": "Starting…"}
        self._lock = threading.Lock()
        self._last_notify = 0

    # ---- status/log files ----
    def save(self, **kw):
        with self._lock:
            self.state.update(kw)
            self.state["beat"] = time.time()
            tmp = self.status_path + ".tmp"
            with open(tmp, "w", encoding="utf-8") as f:
                json.dump(self.state, f)
            os.replace(tmp, self.status_path)

    def _note_story(self, path):
        if os.path.basename(os.path.dirname(path)).lower() not in ("story", "stories"):
            return
        if not os.path.exists(path):
            # saved under its real type (e.g. .png) while the name said .jpg
            stem = os.path.splitext(path)[0]
            folder = os.path.dirname(path)
            try:
                match = next((os.path.join(folder, f) for f in sorted(os.listdir(folder))
                              if os.path.splitext(os.path.join(folder, f))[0] == stem), None)
            except OSError:
                match = None
            path = match or path
        if path not in self.story_items:
            self.story_items.append(path)

    def join_stories(self):
        groups = {}
        for p in self.story_items:
            groups.setdefault(os.path.dirname(p), []).append(p)
        for folder, files in groups.items():
            if len(files) < 2:
                continue
            marker = os.path.join(folder, ".story-video")
            key = "\n".join(os.path.basename(f) for f in files)
            try:
                with open(marker, encoding="utf-8") as fh:
                    if fh.read() == key:
                        self.log("Story video already made for these parts")
                        continue
            except OSError:
                pass
            self.save(status=f"{self.prefix}Making the story video from {len(files)} parts…")
            self.notify(f"{self.prefix}Making @{self.spec['user']}'s story video…")
            name = f"{self.spec['user']} story {time.strftime('%Y-%m-%d %H_%M_%S')}.mp4"
            out = os.path.join(os.path.dirname(folder), name)
            try:
                import storyjoin
                n = storyjoin.join_story(files, out, log=self.log)
            except Exception as e:
                self.log(f"Couldn't make the story video ({e}); the separate parts are saved")
                continue
            if n:
                try:
                    with open(marker, "w", encoding="utf-8") as fh:
                        fh.write(key)
                except OSError:
                    pass
                self.count += 1
                self.log(f"+ {name}  (story video from {n} parts)")
                self.record_file(out)
                self.new_files.append(out)
                if self.spec.get("story_only_combined"):
                    self._delete_story_parts(files)

    def _delete_story_parts(self, files):
        """Keep only the combined video: remove the separate story parts, and
        take them out of the Gallery too."""
        gone = []
        for p in files:
            try:
                if os.path.exists(p):
                    os.remove(p)
                gone.append(p)
            except OSError as e:
                self.log(f"Couldn't remove a story part ({e})")
        # drop them from this run's lists so they aren't counted or re-scanned as present
        self.new_files = [p for p in self.new_files if p not in set(gone)]
        self.job_files = [p for p in self.job_files if p not in set(gone)]
        self.count = max(0, self.count - len(gone))
        try:
            self.scan(gone)                 # refresh so the Gallery drops the deleted parts
        except Exception:
            pass
        if gone:
            self.log(f"Kept only the combined video; removed {len(gone)} separate parts.")

    VIDEO_SIBLINGS = (".mp4", ".mov", ".m4v", ".webm")

    def add_sound(self):
        """Some sites (Facebook) send a video's picture and sound as two files.
        Put the sound back into the video and remove the separate sound file."""
        audios = [p for p in self.job_files if p.lower().endswith((".m4a", ".aac"))]
        fixed = 0
        for a in audios:
            stem = os.path.splitext(a)[0]
            video = next((stem + e for e in self.VIDEO_SIBLINGS if os.path.exists(stem + e)), None)
            if not video or not os.path.exists(a):
                continue
            self.save(status=f"{self.prefix}Adding sound to videos…")
            tmp = stem + ".withsound.mp4"
            try:
                import ytjob
                ytjob.join_parts([video, a], tmp)
                os.replace(tmp, video)
                os.remove(a)
                fixed += 1
            except Exception as e:
                self.log(f"Couldn't add sound to {os.path.basename(video)} ({e}); "
                         "kept the sound as a separate file")
                try:
                    os.remove(tmp)
                except OSError:
                    pass
        if fixed:
            self.log(f"Added sound to {fixed} video{'s' if fixed != 1 else ''}.")
            self.job_files = [p for p in self.job_files if os.path.exists(p)]

    TEMP_NAME = re.compile(r"^@@(.*?)@@")
    DATE_IN = re.compile(r"(\d{4})-(\d{2})-(\d{2})[ T_](\d{2})[:_](\d{2})[:_](\d{2})")
    BAD_CHARS = re.compile(r'[<>:"/\\|?*\x00-\x1f]')

    def _names_file(self, folder):
        return os.path.join(folder, ".names.json")

    def _names(self, folder):
        try:
            with open(self._names_file(folder), encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return {}

    def nice_name(self, path):
        """Rename a just-saved file to "<profile> <date time>.<ext>"."""
        folder, base = os.path.split(path)
        m = self.TEMP_NAME.match(base)
        if not m or not os.path.exists(path):
            return path
        d = self.DATE_IN.search(m.group(1))
        if d:
            when = "{}-{}-{} {}-{}-{}".format(*d.groups())
        else:                                     # no post date: use when it was saved
            when = time.strftime("%Y-%m-%d %H-%M-%S", time.localtime(os.path.getmtime(path)))
        ext = os.path.splitext(base)[1]
        user = self.BAD_CHARS.sub("_", str(self.spec.get("user") or "")).strip(" .") or "media"
        name = f"{user} {when}"
        target, n = os.path.join(folder, name + ext), 2
        while os.path.exists(target):             # several files in one post: (2), (3)…
            target = os.path.join(folder, f"{name} ({n}){ext}")
            n += 1
        try:
            os.replace(path, target)
        except OSError:
            return path
        names = self._names(folder)               # remember, so "already have" still finds it
        names[base] = os.path.basename(target)
        try:
            with open(self._names_file(folder), "w", encoding="utf-8") as f:
                json.dump(names, f, ensure_ascii=False)
        except OSError:
            pass
        return target

    def renamed(self, path):
        """Where a file the engine says we already have actually is now."""
        folder, base = os.path.split(path)
        if not self.TEMP_NAME.match(base):
            return path
        new = self._names(folder).get(base)
        return os.path.join(folder, new) if new else path

    def record_file(self, path):
        self._note_story(path)
        self.job_files.append(path)
        try:
            with open(files_path(self.spec["status_dir"]), "a", encoding="utf-8") as f:
                f.write(path + "\n")
        except OSError:
            pass

    def log(self, line):
        # several accounts at once: mark each line with its link number
        if (self.spec.get("tag") and self.prefix and line.strip() and "\n" not in line
                and not line.startswith(("──", self.prefix))):
            line = self.prefix + line
        with open(self.log_path, "a", encoding="utf-8") as f:
            f.write(line + "\n")

    def cancelled(self):
        return os.path.exists(self.cancel_path)

    # ---- gallery-dl output ----
    def progress_text(self):
        return self.prefix + self._progress_text()

    def _progress_text(self):
        seen = len(self.posts)
        if self.total and seen <= self.total:
            return f"{self.count} new · post {seen} of ~{self.total} · ≈{self.total - seen} left"
        if seen:
            return f"{self.count} new · {seen} posts checked"
        return f"{self.count} files downloaded…"

    def on_line(self, line):
        if self.cancelled():
            raise SystemExit("cancelled")
        if line.startswith("@@META "):
            total, _, post_id = line[7:].partition("|")
            try:
                self.total = max(self.total, int(total))
            except ValueError:
                pass
            if post_id and post_id not in self.posts:
                self.posts.add(post_id)
                if len(self.posts) % 5 == 0 or len(self.posts) == 1:
                    self.save(total=self.total, seen=len(self.posts), status=self.progress_text())
            return
        if line.startswith("#"):
            # list only the first few; a long list hides the useful lines in the log
            self.skipped += 1
            had = self.renamed(line[1:].strip())
            if self.skipped <= 3:
                self.log("skip " + os.path.basename(had))
            elif self.skipped == 4:
                self.log("skip … (more files you already have; not listed)")
            self._note_story(had)
        elif not line.startswith("[") and os.sep in line:
            path = line.strip()
            if self.spec.get("rename"):
                path = self.nice_name(path)
            self.count += 1
            self.new_files.append(path)
            if len(self.new_files) >= 25:
                self.flush_scan()
            self.log("+ " + os.path.basename(path))
            self.record_file(path)
            self.save(count=self.count, total=self.total, seen=len(self.posts),
                      status=self.progress_text())
            if time.time() - self._last_notify > 2:
                self._last_notify = time.time()
                self.notify(f"{self.prefix}@{self.spec['user']}: {self._progress_text()}")
        else:
            low = line.lower()
            # TikTok hands out several signed CDN URLs per video; some servers
            # 403 and gallery-dl automatically retries the next URL (which
            # usually works). That's normal, so collapse the noisy per-URL "403
            # Forbidden" + "trying fallback URL" chatter into one short note and
            # don't let a transient 403 become the job's reported error. A real
            # failure still surfaces as a [download][error] or missing file.
            if "trying fallback url" in low:
                return
            if "][warning]" in low and "403 forbidden" in low:
                host = "a server"
                if "http" in line:
                    host = line[line.index("http"):].split("//", 1)[-1] \
                        .split("/", 1)[0] or "a server"
                if not getattr(self, "_said_retry", False):
                    self._said_retry = True
                    self.log(f"note: {host} refused a file — trying another "
                             "server (normal, usually succeeds)")
                return
            self.log(line)
            if "][error]" in line or "][warning]" in line:
                self.last_error = line.split("] ", 1)[-1].strip()
            if "][error]" in line:
                # a single media that won't download (usually removed from the
                # server) vs. a real failure of the whole account
                if "failed to download" in line.lower() or "[download][error]" in line:
                    self.download_fails += 1
                else:
                    self.hard_errors += 1
            if self.spec["site"] == "x" and (
                    "401" in low or "login" in low or "authenticat" in low):
                self.log("→ Tap Log in to X first.")

    def flush_scan(self):
        batch, self.new_files = self.new_files, []
        if batch:
            try:
                self.scan(batch)
            except Exception as e:
                self.log(f"Gallery scan issue: {e}")

    def _heartbeat(self):
        while self.state["state"] == "running" and not getattr(self, "result", None):
            time.sleep(3)
            if self.state["state"] == "running" and not getattr(self, "result", None):
                self.save()

    # ---- run ----
    def run(self, final=True):
        first, n = self.first, self.pos[1]
        if first:
            open(self.log_path, "w").close()
            open(files_path(self.spec["status_dir"]), "w").close()
        if n > 1:
            self.log(("" if first else "\n") + f"── {self.prefix}{SITE.get(self.spec['site'], '')} @{self.spec['user']} ──")
        self.save(state="running", count=0, total=0, seen=0,
                  status=f"{self.prefix}Starting @{self.spec['user']}…")
        self.notify(f"{self.prefix}Downloading @{self.spec['user']}…")
        threading.Thread(target=self._heartbeat, daemon=True).start()
        self.log("Fetching media list…")
        self.save(status=f"{self.prefix}Getting the list from {SITE.get(self.spec['site'], 'the site')}… "
                         "big profiles can take a few minutes")

        use_gallery = True
        if self.spec["site"] in ("youtube", "web"):
            import ytjob
            rc, result = ytjob.run(self)
            use_gallery = False
            if (self.spec["site"] == "web" and result == "error" and self.count == 0
                    and not self.cancelled() and self.spec.get("args")):
                self.log("No video found on this page; looking for images…")
                self.last_error = ""
                use_gallery = True
        if use_gallery:
            rc, result = 1, "error"
            import gallery_dl
            import snapext
            snapext.register()
            try:
                import threadsext
                threadsext.register()
            except Exception as _e:
                self.log(f"(Threads support unavailable: {_e})")
            rc, result = 1, "error"
            old = sys.stdout, sys.stderr, sys.argv
            logging.getLogger().handlers.clear()
            gallery_dl.config.clear()
            writer = _LineWriter(self.on_line)
            sys.stdout = sys.stderr = writer
            args = list(self.spec["args"])
            if self.spec["site"] == "facebook" and re.search(r"fb\.watch/|facebook\.com/share/", args[-1]):
                try:
                    cookies = next((json.loads(a[8:]) for a in args if a.startswith("cookies=")), None)
                    real = resolve_facebook_share(args[-1], cookies)
                    self.log(f"Shared link opens: {real}")
                    args[-1] = real
                    # Save under the real name instead of "shared"
                    m = re.fullmatch(r"https://www\.facebook\.com/([\w.-]+)/photos", real)
                    shared_dir = self.spec["out"]
                    if m and os.path.basename(shared_dir) == "shared":
                        new_dir = os.path.join(os.path.dirname(shared_dir), m.group(1))
                        os.makedirs(new_dir, exist_ok=True)
                        args = [a.replace(shared_dir, new_dir)
                                if isinstance(a, str) and a.startswith(shared_dir) else a
                                for a in args]
                        self.spec["out"] = new_dir
                        self.spec["user"] = m.group(1)
                        if self.spec.get("out_label"):
                            self.spec["out_label"] = os.path.join(
                                os.path.dirname(self.spec["out_label"]), m.group(1))
                        try:
                            os.rmdir(shared_dir)
                        except OSError:
                            pass
                except Exception as e:
                    self.log(f"Couldn't open the shared link: {e}")
            sys.argv = ["gallery-dl"] + args
            try:
                rc = gallery_dl.main() or 0
                result = "done" if rc == 0 else "error"
            except SystemExit as e:
                if self.cancelled():
                    result = "cancelled"
                else:
                    rc = e.code or 0
                    result = "done" if rc == 0 else "error"
            except Exception as e:
                self.log(f"Error: {e}")
            finally:
                sys.stdout, sys.stderr, sys.argv = old

        if (result == "done" and self.spec["site"] == "tiktok" and self.count == 0
                and not self.posts and "could not extract any" in self.last_error.lower()
                and "stories" not in self.last_error.lower()):
            # "could not extract any stories" is normal -- most profiles have no
            # active (24h) stories, and their posts may all be downloaded
            # already. Only a real *posts* listing failure is an error.
            result = "error"
        if (result == "done" and self.spec["site"] == "facebook" and self.count == 0
                and "didn't show this profile's photos" in self.last_error):
            result = "error"
        if (result == "done" and self.spec["site"] == "facebook" and self.count == 0
                and "photo list" in self.last_error.lower()):
            result = "error"

        # A few individual media that 404'd (removed from the server) shouldn't
        # flag the whole account — the list loaded and everything still there was
        # handled. Only downgrade when nothing else actually went wrong.
        if (result == "error" and self.hard_errors == 0 and self.download_fails > 0):
            n = self.download_fails
            self.log(f"Note: {n} old item{'s' if n != 1 else ''} no longer "
                     f"available on {SITE.get(self.spec['site'], 'the site')} "
                     f"(skipped). Everything else is up to date.")
            self.last_error = ""
            result = "done"

        if self.skipped:
            self.log(f"Already had {self.skipped} files, skipped them.")
        if result != "cancelled" and not self.cancelled():
            self.add_sound()
        if self.spec.get("join_stories") and result != "cancelled" and not self.cancelled():
            if len(self.story_items) < 2:
                self.log(f"Story video: {'no' if not self.story_items else 'only 1'} story "
                         "item found, nothing to join.")
            self.join_stories()

        self.flush_scan()
        try:
            found = []
            for dirpath, _, files in os.walk(self.spec["out"]):
                found += [os.path.join(dirpath, f) for f in files
                          if f.lower().endswith(MEDIA_EXT)]
            self.scan(found)
        except Exception as e:
            self.log(f"Gallery scan issue: {e}")

        text = {"done": "Finished.", "cancelled": "Stopped.",
                "error": "Problem: " + friendly_error(rc, self.spec["site"], self.last_error)}[result]
        if result == "error" and self.last_error:
            self.log("Reason: " + self.last_error)
        self.log(f"Saved in: {self.spec.get('out_label', self.spec['out'])}")
        self.result, self.result_text = result, text
        if final:
            self.save(state=result, count=self.count, total=self.total, seen=len(self.posts),
                      status=f"{text} {self.count} new files")
            self.notify(f"{text} {self.count} new files from @{self.spec['user']}", done=True)
        return result


def job_label(spec):
    """A readable name for a link that failed, for the 'problem with' message."""
    user = (spec.get("user") or "").strip()
    if user:
        return user
    lbl = os.path.basename((spec.get("out_label") or spec.get("out") or "").rstrip("/"))
    return lbl.strip() or "a link"


def _dedup(names):
    out = []
    for x in names:
        if x and x not in out:
            out.append(x)
    return out


def names_line(names, lead="Problem with: ", limit=6):
    names = _dedup(names)
    if not names:
        return ""
    shown = ", ".join(names[:limit])
    if len(names) > limit:
        shown += f" +{len(names) - limit} more"
    return lead + shown


def run_queue(queue, scan=None, notify=None):
    """Download several links one after another.

    queue = {"jobs": [spec, ...]}  (a single spec dict is also accepted)
    A job spec may carry "pos": [i, n] (its number among all links when several
    workers share the links). Returns the overall result: "done", "error" or "cancelled".
    """
    jobs = queue.get("jobs") or [queue]
    n = len(jobs)

    def pos_of(i, spec):
        p = spec.get("pos")
        return (int(p[0]), int(p[1])) if p else (i, n)

    if n == 1:
        job = Job(jobs[0], scan=scan, notify=notify, pos=pos_of(1, jobs[0]), first=True)
        r = job.run()
        failed = [job_label(jobs[0])] if r == "error" else []
        job.save(problems=1 if r == "error" else 0, links=1, done_links=1, failed=failed)
        return r

    results, total_new, last, failed = [], 0, None, []
    for i, spec in enumerate(jobs, 1):
        last = Job(spec, scan=scan, notify=notify, pos=pos_of(i, spec), first=(i == 1))
        if last.cancelled():
            break
        last.state.update(links=n, done_links=i - 1, new_before=total_new)
        r = last.run(final=False)
        results.append(r)
        if r == "error":
            failed.append(job_label(spec))
        total_new += last.count
        if r == "cancelled":
            break

    problems = results.count("error")
    if "cancelled" in results or len(results) < n:
        state, head = "cancelled", f"Stopped after {len(results)} of {n} links."
    elif problems:
        state, head = "error", f"Finished {n} links, {problems} with problems."
    else:
        state, head = "done", f"Finished all {n} links."
    status = f"{head} {total_new} new files"
    nl = names_line(failed)
    if nl:
        status += ".  " + nl
    if not jobs[0].get("tag"):            # with several workers the app shows the total
        last.log("\n" + status)
    last.save(state=state, count=total_new, total=0, seen=0, status=status,
              problems=problems, links=n, done_links=len(results), new_before=0,
              failed=failed)
    last.notify(status, done=True)
    return state
