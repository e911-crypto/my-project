import sys, json, struct
def load(p):
    b=open(p,'rb').read(); off=12; js=None
    while off<len(b):
        ln,tp=struct.unpack('<II',b[off:off+8]); ch=b[off+8:off+8+ln]
        if tp==0x4E4F534A: js=json.loads(ch)
        off+=8+ln
    return js
for p in sys.argv[1:]:
    js=load(p); tot=0; per={}
    for m in js['meshes']:
        t=0
        for pr in m['primitives']:
            if 'indices' in pr: t+=js['accessors'][pr['indices']]['count']//3
            else: t+=js['accessors'][pr['attributes']['POSITION']]['count']//3
        per[m['name']]=per.get(m['name'],0)+t; tot+=t
    print(p.split('/')[-1], 'треугольников', tot, {k:v for k,v in sorted(per.items(), key=lambda x:-x[1])[:8]})
