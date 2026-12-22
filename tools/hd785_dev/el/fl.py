import json,sys
D=json.load(open((__import__("os").path.abspath(__file__+"/../../../..")+"/data/catalog_hd785.json")))
for f in D["figs"]:
    if any(f["no"].startswith(a) for a in sys.argv[1:]):
        print("==",f["no"],"|",f["t"],"| s",f.get("s"),"pg",f.get("pg"))
        for r in f["r"]: print("  ","|".join(str(x) for x in r))
