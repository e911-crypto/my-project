import json,sys
D=json.load(open(__import__('os').environ['HD785_WORK']+'/zdata.json'))
for f in D["figs"]:
    for a in sys.argv[1:]:
        if a.lower() in f["no"].lower() or a.lower() in (f["g"]+f["t"]+f.get("v","")).lower(): print(f["no"],[i["id"] for i in f["im"]],f["t"],"|",f.get("v","")[:90]); break
