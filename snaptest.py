import json, re, sys
import requests
UA=("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/128.0 Safari/537.36")
USERS=sys.argv[1:] or ["balhaf123","dr_majoood"]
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
    kinds={}
    for m in re.finditer(r'"playback":\s*\{', f):
        bstart=f.index("{", m.start()+len('"playback":'))
        obj=balanced(f,bstart)
        if not obj: continue
        try: pb=json.loads(obj)
        except ValueError: continue
        k=pb.get("kind")
        kinds[k]=kinds.get(k,0)+1
        if kinds[k]==1 and k=="spotlight":
            print("\n--- SPOTLIGHT playback keys=%s"%list(pb.keys()))
            print(json.dumps(pb,indent=1)[:1500])
    print("kind counts:",kinds)
