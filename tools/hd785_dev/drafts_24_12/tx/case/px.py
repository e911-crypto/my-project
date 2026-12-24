# что видно в пикселях кадра sprava_speredi и сколько деталей F3300 построено против каталога
import bpy, os, re, json, collections
from mathutils import Vector, Matrix
R=os.environ["R"]; S=os.environ["S"]; bpy.ops.wm.open_mainfile(filepath=R+"/tx/mnt/tf.blend"); bpy.context.view_layer.update()
cnt=collections.Counter()
for o in bpy.data.objects:
    m=re.search(r"@(F3300-\d+[A-Z]?|F3810-\d+)",o.name)
    if m: cnt[m[1]]+=1
import hd785_tx_mount as MN; T=MN.to_machine()
C=T@Vector((-2.3,3.1,1.5)); A=T@Vector((0.27,0,-0.02)); d=(A-C); q=d.to_track_quat("-Z","Y"); up=(T.to_3x3()@Vector((0,0,1))); z=-d.normalized(); x=up.cross(z).normalized(); y=z.cross(x)
g=bpy.context.evaluated_depsgraph_get(); W,H,f=1600,1060,62.
for c in list(bpy.data.collections):
    if not c.name.startswith("u_"):
        for o in c.objects: o.hide_viewport=True
bpy.context.view_layer.update(); g=bpy.context.evaluated_depsgraph_get()
for px,py in ((665,436),(690,440),(650,434),(600,470)):
    v=(x*((px-W/2)/W*36/f)+y*(-(py-H/2)/W*36/f)-z).normalized(); ok,p,n,i,o,m=bpy.context.scene.ray_cast(g,C,v); print("пиксель",px,py,o.name if ok else None, tuple(round(k,3) for k in (T.inverted()@p)) if ok else "")
D=json.load(open(S+"/cat/zdata.json")); F=[k for k in D["figs"] if "F3300" in str(k.get("t",""))+str(k.get("no",""))] if isinstance(D["figs"],list) else [k for k in D["figs"].values() if "F3300" in json.dumps(k)[:400]]
print("рисунков F3300 в каталоге",len(F)); print("пример",json.dumps(F[0],ensure_ascii=False)[:420]); json.dump(cnt,open(R+"/tx/case/cnt.json","w")); print("построено групп",len(cnt),"деталей",sum(cnt.values()))
