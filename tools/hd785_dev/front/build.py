"""Сборка переднего узла по частям: build.py susp | steer | sup | steps | pipes | all → $WORK/f_<часть>.blend; печатает число деталей, массу, незамкнутые рёбра (22.12.2026)."""
import sys,time,os
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.normpath(os.path.join(HERE, "..", "..", "..")); WORK = os.environ.get("WORK", os.path.join(os.getcwd(), "front_work")); os.makedirs(WORK, exist_ok=True)
sys.path.insert(0, os.path.join(ROOT, 'tools', 'blender')); os.environ['NORENDER']='1'
import bpy, bmesh
import numpy as np
from mlib import reset, collection, std_mats
what=sys.argv[1]; t=time.time(); reset(); M=std_mats()
def rep(c):
    n=0; m=0; bad=[]
    for o in c.objects:
        if o.type!='MESH': continue
        n+=1; m+=o.get('mass',0); bm=bmesh.new(); bm.from_mesh(o.data); k=sum(1 for e in bm.edges if len(e.link_faces)!=2)
        if k: bad.append((o.name[:44],k))
        bm.free()
    print(c.name,'деталей',n,'масса %.0f кг'%m,'незамкнутых:',bad[:20],'| %.0f с'%(time.time()-t),flush=True)
if what in ('susp','all'):
    import hd785_susp_front as H; c=collection('suspension_front'); H.build_front(c,M); rep(c)
if what in ('steer','all'):
    import hd785_steer_front as T; c=collection('steer_mounts'); T.build_mount_plates(c,M); rep(c); c=collection('steer'); T.build_steer(c,M); rep(c)
if what in ('sup','all'):
    import hd785_front_support as FS; c=collection('front_support'); FS.build_front_supports(c,M); rep(c)
if what in ('steps','all'):
    import hd785_guards as G, hd785_ext_lib as X; X.mats(M); c=collection('arm_steps')
    for s in (1,-1): G.arm_steps(c,M,s)
    rep(c)
if what=='pipes':
    import hd785_front_pipes as FP; c=collection('front_pipes'); FP.build_pipes(c,M); rep(c)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(WORK, 'f_%s.blend' % what)); print('записан',what,'%.0f с'%(time.time()-t),flush=True)
