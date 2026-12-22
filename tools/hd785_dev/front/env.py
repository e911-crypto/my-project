"""Соседи переднего узла из полной сцены (env.py <show.blend>): колёса, тормоза, двигатель снизу, валы, охлаждение, облицовка → env.blend"""
import os, sys
import bpy, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.normpath(os.path.join(HERE, "..", "..", "..")); WORK = os.environ.get("WORK", os.path.join(os.getcwd(), "front_work")); os.makedirs(WORK, exist_ok=True)
from mathutils import Vector
f=os.path.abspath(sys.argv[1])
bpy.ops.wm.read_factory_settings(use_empty=True)
C=['front_brakes_L','front_brakes_R','wheels','blk','power_shafts','cooling','cowl','guards','exterior','stairway','hyd_demand']
with bpy.data.libraries.load(f) as (s,d): d.collections=[c for c in s.collections if c in C]
for k in d.collections: bpy.context.scene.collection.children.link(k)
bpy.context.view_layer.update()
for k in d.collections:
    n=0
    for o in list(k.objects):
        if o.type!='MESH' or not len(o.data.vertices): bpy.data.objects.remove(o,do_unlink=True); continue
        m=np.array(o.matrix_world); c=np.array([q[:] for q in o.bound_box])@m[:3,:3].T+m[:3,3]; lo,hi=c.min(0),c.max(0); z0,z1=-hi[1],-lo[1]; y0,y1=lo[2],hi[2]
        keep=z1>1.75 and z0<4.75 and y0<2.3 and (k.name not in('wheels','guards','exterior','stairway','cowl') or z1>1.4)
        if k.name=='blk': keep=z1>1.9 and z0<3.9 and y0<1.55
        if not keep: bpy.data.objects.remove(o,do_unlink=True)
        else: n+=1
    print(k.name,n,flush=True)
bpy.ops.outliner.orphans_purge(do_recursive=True)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(WORK, 'env.blend'))
