import json,sys,os,subprocess
d,o=sys.argv[1:3]
want=sys.argv[3].split(",")
for q in "plastic leather fabric rubber carpet".split():
    for a in json.load(open(f"{d}/{q}.json"))["foundAssets"]:
        n=a["assetId"]
        if n in want and not os.path.exists(f"{o}/{n}.png"):
            u=a["previewImage"]; k="512-PNG" if "512-PNG" in u else sorted(u)[-1]
            subprocess.run(["curl","-sS","-m","40","-A","asset-fetch/1.0","-o",f"{o}/{n}.png",u[k]])
