import json,sys
D=json.load(open((__import__("os").environ["HD785_WORK"]+"/cat/zdata.json")))
for f in D["figs"]:
    if any(f["no"].startswith(a) for a in sys.argv[1:]): print(f["no"],[i["id"] for i in f["im"]],f["t"][:90])
