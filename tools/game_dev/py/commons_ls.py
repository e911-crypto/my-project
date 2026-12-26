import json,sys
d=json.load(open(sys.argv[1]))
for p in d.get("query",{}).get("pages",{}).values():
    i=p["imageinfo"][0]; print(p["title"],i["width"],i["height"],i.get("thumburl",""))
