"""Dump full story + spotlight playback objects from the flight."""
import json, re, sys
import requests
UA=("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/128.0 Safari/537.36")
USERS=sys.argv[1:] or ["balhaf123"]
FLIGHT=re.compile(r'self\.__next_f\.push\(\[1,\s*"((?:[^"\\]|\\.)*)"\]\)')
def flight_text(html):
    out=[]
    for c in FLIGHT.findall(html):
        try: out.append(json.loads('"'+c+'"'))
        except ValueError: pass
    return "".join(out)
def balanced(s,start):
    depth=0;instr=False;esc=False
    for i in range(start,len(s)):
        ch=s[i]
        if esc: esc=False
        elif ch=="\\": esc=True
        elif ch=='"': instr=not instr
        elif not instr:
            if ch=="{": depth+=1
            elif ch=="}":
                depth-=1
                if depth==0: return s[start:i+1]
    return None
for u in USERS:
    print("\n===== @%s ====="%u)
    html=requests.get("https://www.snapchat.com/@"+u,headers={"User-Agent":UA},timeout=30).text
    f=flight_text(html)
    seen_kinds={}
    for m in re.finditer(r'\{"playback":',f):
        obj=balanced(f,m.start())
        if not obj: continue
        try: d=json.loads(obj)
        except ValueError: continue
        pb=d.get("playback")
        if not isinstance(pb,dict): continue
        k=pb.get("kind")
        if k in seen_kinds: continue
        seen_kinds[k]=True
        print("\n--- kind=%s  playback keys=%s" % (k, list(pb.keys())))
        print(json.dumps(pb, indent=1)[:1400])
        if len(seen_kinds)>=3: break
