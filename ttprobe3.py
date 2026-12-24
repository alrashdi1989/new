"""Identify TikTok yt-dlp formats by host, and confirm the alternate CDN
(tiktokcdn-us.com) actually yields a valid mp4 -- so the app can prefer it
when webapp-prime is region-blocked.
"""
import os, glob
from urllib.parse import urlparse
import yt_dlp

ONE = "https://www.tiktok.com/@allfaisal9/video/7720263874364083463"

with yt_dlp.YoutubeDL({"quiet": True, "skip_download": True, "noprogress": True}) as y:
    info = y.extract_info(ONE, download=False)

print("formats:")
alt_ids = []
for f in info.get("formats", []):
    host = urlparse(f.get("url") or "").hostname or "?"
    fid = f.get("format_id")
    note = f.get("format_note", "")
    vcodec = f.get("vcodec", "")
    print(f"  id={fid:<22} host={host:<32} ext={f.get('ext')} note={note} vcodec={vcodec}")
    if host and "webapp-prime" not in host and f.get("ext") == "mp4":
        alt_ids.append(fid)

print("alt (non-webapp-prime) format ids:", alt_ids)

# Try downloading forcing an alternate-host format
out = "/tmp/alt"
os.makedirs(out, exist_ok=True)
if alt_ids:
    fmt = alt_ids[0]
    with yt_dlp.YoutubeDL({"quiet": True, "noprogress": True, "format": fmt,
                           "outtmpl": out + "/%(id)s.%(ext)s"}) as y:
        try:
            y.download([ONE])
        except Exception as e:
            print("alt download raised:", repr(e))
    files = [f for f in glob.glob(out+"/*") if os.path.isfile(f)]
    for f in files:
        print(f"  DOWNLOADED alt {os.path.getsize(f)} {os.path.basename(f)}")
else:
    print("no alternate-host mp4 format found")
