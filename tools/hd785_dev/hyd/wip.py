import bpy,sys,os,importlib,glob
B=__import__('os').environ['HD785_ROOT']+'/tools/blender'; sys.path.insert(0,B); bad=0
for f in sorted(glob.glob(B+'/hd785_hyd_*.py'))+[B+'/hd785_tanks.py']:
    m=os.path.basename(f)[:-3]
    try: importlib.import_module(m); print('IMPORT OK',m)
    except Exception as e: bad+=1; print('IMPORT FAIL',m,repr(e))
bpy.ops.wm.read_factory_settings(use_empty=True)
tot=0
for fn,cn in (('tk','tanks_D0100_H0100'),('xo','hyd_crossover_H3410-008'),('acR','hyd_accum_H3410')):
    with bpy.data.libraries.load(fn+'.blend',link=False) as (s,d): d.objects=list(s.objects)
    c=bpy.data.collections.new(cn); bpy.context.scene.collection.children.link(c); n=0
    for o in d.objects:
        if o is not None and o.type=='MESH' and '@' in o.name: c.objects.link(o); n+=1
        elif o is not None and o.type=='EMPTY': c.objects.link(o)
    print(fn,cn,n); tot+=n
out=__import__('os').environ['HD785_ROOT']+'/assets_src/hd785_scene/wip/hydraulics.blend'
import numpy as np, hashlib
seen={}; k=0; worst=0.0; by={}
for o in list(bpy.data.objects):
    if o.type!='MESH' or o.matrix_world!=__import__('mathutils').Matrix(): continue
    me=o.data; n=len(me.vertices); V=np.empty(n*3,np.float32); me.vertices.foreach_get('co',V); V=V.reshape(-1,3); c=V.min(0); key=(n,len(me.polygons),tuple(np.round((V.max(0)-c)*1e5).astype(int)),me.materials[0].name if me.materials else '')
    for (o2,V2,c2) in seen.get(key,[]):
        e=np.abs((V-V2)-(V-V2).mean(0)).max()
        if e<1e-5: d=(V-V2).mean(0); o.data=o2.data; o.location=[float(q) for q in d]; k+=1; worst=max(worst,e); break
    else: seen.setdefault(key,[]).append((o,V,c))
print('общих сеток',k,'макс. отклонение, мкм',worst*1e6)
bpy.ops.outliner.orphans_purge(do_recursive=True)
for o in bpy.data.objects:
    if o.type=='MESH': by.setdefault(o.users_collection[0].name,{})[o.data.name]=len(o.data.vertices)
print({a:sum(b.values()) for a,b in by.items()})
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=out,compress=True); print('SAVED',tot,os.path.getsize(out)//1024//1024,'МБ')
