import subprocess, json, sys
VIDEO = "https://www.tiktok.com/@tiktok/video/7106594312292453675"  # official acct
PROFILE = "https://www.tiktok.com/@tiktok"
def run(cmd):
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, timeout=90)
        return p.returncode, (p.stdout or "")[:300], (p.stderr or "")[-400:]
    except Exception as e:
        return -1, "", repr(e)
print("yt-dlp version:", subprocess.run(["yt-dlp","--version"],capture_output=True,text=True).stdout.strip())
# 1. single video, no impersonate
rc,out,err = run(["yt-dlp","-g","--no-warnings",VIDEO])
print("\n[A] yt-dlp single video (no imp): rc=",rc,"url?" , out[:80].startswith("http"), "\n    err:", err[-200:])
# 2. single video, impersonate
rc,out,err = run(["yt-dlp","-g","--no-warnings","--impersonate","chrome",VIDEO])
print("[B] yt-dlp single video (impersonate): rc=",rc,"url?", out[:80].startswith("http"), "\n    err:", err[-200:])
# 3. profile flat list
rc,out,err = run(["yt-dlp","--flat-playlist","--no-warnings","-I","1:5","--print","id",PROFILE])
print("[C] yt-dlp profile list: rc=",rc,"ids=", out.split()[:5], "\n    err:", err[-200:])
# 4. gallery-dl single video with impersonate
rc,out,err = run(["gallery-dl","-g","-o","impersonate=chrome",VIDEO])
print("[D] gallery-dl single video (impersonate): rc=",rc,"out:", out[:80], "\n    err:", err[-200:])
