"""Probe: does videos=ytdl actually invoke yt-dlp, and from which CDN host?

Runs gallery-dl listing (snapext patch) with videos=ytdl, impersonation OFF,
and downloads a few posts. Also dumps yt-dlp's own format hosts for one video,
to compare against gallery-dl's webapp-prime host (which 403s on the user's VPN).
"""
import sys, os, glob
from urllib.parse import urlparse

PROFILE = "https://www.tiktok.com/@allfaisal9/posts"
ONE_VIDEO = "https://www.tiktok.com/@allfaisal9/video/7720263874364083463"
out = "/tmp/dl_ytdl2"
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
config.set(("extractor", "tiktok"), "videos", "ytdl")   # correct key (plural)
config.set(("extractor",), "image-range", "1-3")
config.set(("extractor",), "chapter-range", "1-3")

print("gallery-dl", gallery_dl.version.__version__)
rc = job.DownloadJob(PROFILE).run()
print("job rc:", rc)
files = [f for f in glob.glob(out + "/**/*", recursive=True) if os.path.isfile(f)]
vids = [f for f in files if f.lower().endswith((".mp4", ".webm", ".mkv"))]
print(f"downloaded: {len(files)} files, {len(vids)} videos")
for f in sorted(files)[:6]:
    print(f"  {os.path.getsize(f):>9} {os.path.basename(f)[:60]}")

# What hosts does yt-dlp expose for one video? (no download)
print("--- yt-dlp format hosts for one video ---")
try:
    import yt_dlp
    with yt_dlp.YoutubeDL({"quiet": True, "skip_download": True,
                           "noprogress": True}) as y:
        info = y.extract_info(ONE_VIDEO, download=False)
        hosts = {}
        for fmt in info.get("formats", []):
            u = fmt.get("url") or ""
            h = urlparse(u).hostname or "?"
            hosts[h] = hosts.get(h, 0) + 1
        for h, n in hosts.items():
            print(f"  {n:>3}  {h}")
        du = info.get("url") or (info.get("formats", [{}])[-1].get("url", ""))
        print("  chosen host:", urlparse(du).hostname)
except Exception as exc:
    print("yt-dlp probe raised:", repr(exc))
