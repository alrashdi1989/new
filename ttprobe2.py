"""Probe: actually DOWNLOAD TikTok videos two ways, impersonation OFF.

mode=direct : gallery-dl downloads the CDN playAddr itself (expected to 403 on
              video, like on the user's Android device).
mode=ytdl   : video download handed to yt-dlp (the proposed fix).

Prints the files that landed and any errors, so we can see whether videos
(.mp4) download, not just whether a URL was extracted.
"""
import sys, os, glob, io, logging

mode = sys.argv[1] if len(sys.argv) > 1 else "ytdl"
PROFILE = sys.argv[2] if len(sys.argv) > 2 else "https://www.tiktok.com/@tiktok/posts"
out = f"/tmp/dl_{mode}"
os.makedirs(out, exist_ok=True)

import snapext
snapext.register()

import gallery_dl
from gallery_dl import config, job

config.clear()
config.set((), "impersonate", False)
config.set((), "base-directory", out)
config.set(("extractor", "tiktok"), "audio", False)
config.set(("extractor", "tiktok"), "covers", False)
config.set(("extractor", "tiktok"), "video", "ytdl" if mode == "ytdl" else True)
# only the first few posts
config.set(("extractor",), "image-range", "1-3")
config.set(("extractor",), "chapter-range", "1-3")

# capture gallery-dl log
buf = io.StringIO()
h = logging.StreamHandler(buf)
logging.getLogger().addHandler(h)
logging.getLogger().setLevel(logging.INFO)

print("gallery-dl", gallery_dl.version.__version__, "mode:", mode)
try:
    rc = job.DownloadJob(PROFILE).run()
    print("job rc:", rc)
except Exception as exc:
    print("job raised:", repr(exc))

files = sorted(glob.glob(out + "/**/*", recursive=True))
files = [f for f in files if os.path.isfile(f)]
print(f"--- {len(files)} files downloaded ---")
for f in files[:12]:
    print(f"  {os.path.getsize(f):>9} {f.replace(out+'/','')}")
vids = [f for f in files if f.lower().endswith((".mp4", ".webm", ".mkv"))]
imgs = [f for f in files if f.lower().endswith((".jpg", ".jpeg", ".png", ".webp", ".heic"))]
print(f"videos={len(vids)} images={len(imgs)}")
log = buf.getvalue()
for line in log.splitlines():
    if any(k in line for k in ("403", "error", "Error", "warning", "Forbidden",
                               "impersonate", "ytdl", "ytdlp", "yt-dlp")):
        print("LOG:", line[:160])
