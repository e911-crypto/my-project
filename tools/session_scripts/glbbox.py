import sys, json, struct
import numpy as np
def load(p):
    b=open(p,'rb').read()
    assert b[:4]==b'glTF'
    off=12; js=None; bin_=None
    while off<len(b):
        ln,tp=struct.unpack('<II',b[off:off+8]); ch=b[off+8:off+8+ln]
        if tp==0x4E4F534A: js=json.loads(ch)
        elif tp==0x004E4942: bin_=ch
        off+=8+ln
    return js,bin_
for p in sys.argv[1:]:
    js,bn=load(p)
    print(p)
    for m in js['meshes']:
        for pr in m['primitives']:
            acc=js['accessors'][pr['attributes']['POSITION']]
            mat=js['materials'][pr['material']]['name'] if 'material' in pr else '-'
            print('  %-20s %-14s min %s max %s'%(m['name'],mat,[round(v,3) for v in acc['min']],[round(v,3) for v in acc['max']]))
    for n in js['nodes']:
        if 'translation' in n or 'scale' in n or 'rotation' in n:
            if 'mesh' in n or 'skin' in n or n.get('name','').lower().startswith('arm'):
                print('  node',n.get('name'),n.get('translation'),n.get('rotation'),n.get('scale'))
