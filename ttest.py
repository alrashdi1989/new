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


V = "https://www.tiktok.com/@mohd_aljabri1/video/7700871475737152788"
run("plain gallery-dl -g", ["-g", V])
run("impersonate=chrome -g", ["-o", "impersonate=chrome", "-g", V])
