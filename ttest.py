import sys, links, gallery_dl

def run(label, args):
    print("\n===== %s =====" % label)
    print("ARGS:", " ".join(a for a in args))
    sys.argv = ["gallery-dl", "-v"] + args
    try:
        rc = gallery_dl.main()
    except SystemExit as e:
        rc = e.code
    except Exception as e:
        rc = "EXC:" + repr(e)
    print("EXIT:", rc)

# 1) profile listing (extraction only, no download) — app uses ytdl=true for /posts
a = links.build_args("tiktok", "https://www.tiktok.com/@tiktok/posts", "/tmp/o1",
                     None, True, True, False)
run("profile @tiktok (list only)", a + ["-g", "--range", "1-3"])

# 2) single video download (official public post)
a2 = links.build_args("tiktok", "https://www.tiktok.com/@tiktok/video/7106594312292453675",
                      "/tmp/o2", None, True, True, False)
run("single video (download)", a2)
import os
print("downloaded:", [f for _,_,fs in os.walk("/tmp/o2") for f in fs])
