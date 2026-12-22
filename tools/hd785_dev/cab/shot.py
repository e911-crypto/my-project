"""shot.py file.blend out.png вид [w] [spp]: вид photo — камера фото dash8; иначе x,y,z,tx,ty,tz,lens (оси машины)"""
import os as _os, sys as _sys
_H = _os.path.dirname(_os.path.abspath(__file__)); _R = _os.path.normpath(_os.path.join(_H, "..", "..", "..")); _sys.path[:0] = [_os.path.join(_R, "tools", "blender"), _H]      # корень проекта — от места файла
import sys, os, math, numpy as np
import bpy
from mathutils import Vector, Matrix
from hd785_frame import _bl
f,out,view=sys.argv[1:4]; W=int(sys.argv[4]) if len(sys.argv)>4 else 1000; spp=int(sys.argv[5]) if len(sys.argv)>5 else 16
opt=sys.argv[6:] 
bpy.ops.wm.open_mainfile(filepath=f)
if "shell" in opt or "shellcut" in opt:
    with bpy.data.libraries.load("shell.blend") as (a,b): b.collections=["cab"]
    bpy.context.scene.collection.children.link(b.collections[0])
    hide=[x[5:] for x in opt if x.startswith("hide=")]
    for o in b.collections[0].objects:
        if any(o.name.startswith(h) for h in ",".join(hide).split(",") if h): o.hide_render=True
for x in opt:
    if x.startswith("hidei="):
        for o in bpy.data.objects:
            if any(h in o.name for h in x[6:].split(",")): o.hide_render=True
if "lampon" in opt:
    for n in ("lamp_red","lamp_orange","lamp_green","lamp_blue"):
        m=bpy.data.materials.get(n)
        if m: p=m.node_tree.nodes["Principled BSDF"]; p.inputs["Emission Color"].default_value=p.inputs["Base Color"].default_value; p.inputs["Emission Strength"].default_value=2.0
for x in opt:
    if x.startswith("pose="):
        import json; import hd785_ext_lib as X; pz=json.loads(x[5:])
        def lerp(t,q):
            if q<=t[0][0]: return t[0][1]
            for (a,b),(c,d) in zip(t[:-1],t[1:]):
                if q<=c: return b+(d-b)*(q-a)/(c-a) if c>a else d
            return t[-1][1]
        for _ in range(4):
            for o in bpy.data.objects:
                if o.get("drive"):
                    d=json.loads(o["drive"])
                    if d["from"] in pz: pz[d["node"]]=lerp(d["table"],pz[d["from"]])
                if o.get("drives"):
                    d=json.loads(o["drives"]); m=json.loads(o["joint"])["node"]
                    if m in pz: pz[d["node"]]=lerp(d["table"],pz[m])
        bpy.context.view_layer.update(); X.pose(list(bpy.data.objects), pz)
sc=bpy.context.scene; cd=bpy.data.cameras.new("c"); c=bpy.data.objects.new("c",cd); sc.collection.objects.link(c); sc.camera=c; cd.clip_start=0.01; cd.sensor_width=36
def setcam(C,r,dn,fw):
    r,up,bk=_bl(Vector(r)),_bl(Vector([-q for q in dn])),_bl(Vector([-q for q in fw])); m=Matrix((r,up,bk)).transposed().to_4x4(); m.translation=_bl(Vector(C)); c.matrix_world=m
if view=="photo":
    import camfit; p=np.load(_os.path.join(_H, "cam.npy")); F,cu,cv,C,r,dn,fw=camfit.cam(p); H0,W0=1222,2025
    if "wide" in opt:                                       # кадр a.jpg: 1230 x 635, 1,7835 пкс dash8
        W0,H0=2193.7,1132.5; cu=cu+98.3; cv=cv+72.0
    cd.lens=F/W0*36; cd.shift_x=(W0/2-cu)/W0; cd.shift_y=(cv-H0/2)/W0; setcam(C,r,dn,fw); sc.render.resolution_x=W; sc.render.resolution_y=int(W*H0/W0)
elif view=="am":
    import camfit; p=np.load(_os.path.join(_H, "camam.npy")); F,cu,cv,C,r,dn,fw=camfit.cam(p); W0,H0=1100,733
    cd.lens=F/W0*36; cd.shift_x=(W0/2-cu)/W0; cd.shift_y=(cv-H0/2)/W0; setcam(C,r,dn,fw); sc.render.resolution_x=W; sc.render.resolution_y=int(W*H0/W0)
else:
    v=[float(q) for q in view.split(",")]; C,T=Vector(v[:3]),Vector(v[3:6]); fw=(T-C).normalized(); r=fw.cross(Vector((0,1,0)))
    r=r.normalized() if r.length>1e-4 else Vector((-1,0,0)); dn=fw.cross(r); cd.lens=v[6]; setcam(C,r,dn,fw); sc.render.resolution_x=W; sc.render.resolution_y=int(W*(v[7] if len(v)>7 else .66))
w=bpy.data.worlds.new("w"); sc.world=w; w.use_nodes=True; w.node_tree.nodes["Background"].inputs[0].default_value=(1,1,1,1); w.node_tree.nodes["Background"].inputs[1].default_value=0.8
def area(p,t,s,e):
    l=bpy.data.lights.new("a",'AREA'); l.size=s; l.energy=e; o=bpy.data.objects.new("a",l); sc.collection.objects.link(o); o.location=_bl(Vector(p)); o.rotation_euler=(_bl(Vector(t))-_bl(Vector(p))).to_track_quat('-Z','Y').to_euler()
area((1.95,4.55,3.0),(1.95,3.4,3.6),0.8,22); area((1.4,4.3,2.7),(2.0,3.5,3.7),0.5,9)
sc.render.engine='CYCLES'; sc.cycles.samples=spp; sc.cycles.use_denoising=True; sc.cycles.max_bounces=5; sc.view_settings.view_transform='Standard'; sc.view_settings.exposure=0.0
sc.render.filepath=os.path.abspath(out); bpy.ops.render.render(write_still=True)
