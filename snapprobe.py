"""Re-check Snapchat: does a public profile page still return its stories, or is
it still locking everything behind a 403 / empty page?"""
import sys, requests, snapext

users = sys.argv[1:] or ["teamsnapchat", "kyliejenner", "spotify"]
for u in users:
    url = f"https://www.snapchat.com/@{u}"
    try:
        r = requests.get(url, headers=snapext.SNAP_HEADERS, timeout=30)
        g = snapext.parse_profile(r.text) if r.status_code == 200 else {"story":[],"spotlight":[]}
        print(f"@{u:16} HTTP {r.status_code}  bytes={len(r.text):>7}  "
              f"story={len(g['story'])} spotlight={len(g['spotlight'])}")
    except Exception as e:
        print(f"@{u:16} raised {e!r}")
