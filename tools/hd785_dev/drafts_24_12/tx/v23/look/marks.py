import bpy,os,re,sys
R=os.environ['R']; D={}
RX=re.compile(r'letter|mark|label|decal|sticker|plate_name|name_?plate|logo|U0100|U0[0-9]{3}-',re.I)
F=sys.argv[1:]
for f in F:
    with bpy.data.libraries.load(R+'/'+f) as (s,d): d.objects=[o for o in s.objects if RX.search(o)]
    for o in d.objects:
        n=o.name
        while n in D and f in D[n]: n+='_'
        me=o.data
        if me is None: continue
        k=re.sub(r'\.\d+$','',o.name) if False else o.name
        D.setdefault(k,{})[f]=(len(me.polygons),len(me.materials),o.hide_render)
    bpy.data.batch_remove(d.objects)
for n in sorted(D): print(n[:70],[D[n].get(f) for f in F])
