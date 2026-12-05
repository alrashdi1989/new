import sys, requests, re, json
import snapext
UA=("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/128.0 Safari/537.36")
u=(sys.argv[1:] or ["balhaf123"])[0]
html=requests.get("https://www.snapchat.com/@"+u,headers={"User-Agent":UA},timeout=30).text
print("html bytes:",len(html))
print("has __NEXT_DATA__:", "__NEXT_DATA__" in html)
print("push count:", html.count("self.__next_f.push"))
print("playback in html:", html.count('playback'))
ft=snapext._flight_text(html)
print("flight_text len:", len(ft))
print("playback in flight:", ft.count('"playback"'))
print("_PLAYBACK matches:", len(list(snapext._PLAYBACK.finditer(ft))))
# try first match manually
m=snapext._PLAYBACK.search(ft)
if m:
    brace=ft.find("{", m.end()-1)
    obj=snapext._balanced(ft, brace)
    print("first obj ok:", bool(obj), "len:", len(obj) if obj else 0)
    if obj:
        try:
            pb=json.loads(obj); print("first kind:", pb.get("kind"), "keys:", list(pb.keys()))
        except Exception as e:
            print("parse err:", e, repr(obj[:80]))
g={"story":[],"spotlight":[]}
snapext._parse_flight(html, g)
print("_parse_flight ->", len(g["story"]), len(g["spotlight"]))
