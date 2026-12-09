import sys, gallery_dl


def run(label, args):
    print("\n===== %s =====" % label)
    sys.argv = ["gallery-dl"] + args
    try:
        rc = gallery_dl.main()
    except SystemExit as e:
        rc = e.code
    except Exception as e:
        rc = "EXC:" + repr(e)
    print("EXIT:", rc)


TT = "https://www.tiktok.com/@mohd_aljabri1/video/7700871475737152788"
run("tiktok PLAIN -g", ["-g", TT])
run("tiktok IMPERSONATE -g", ["-o", "impersonate=chrome", "-g", TT])

IG = "https://www.instagram.com/instagram/"
run("instagram public PLAIN -g", ["-g", IG])
run("instagram public IMPERSONATE -g", ["-o", "impersonate=chrome", "-g", IG])
