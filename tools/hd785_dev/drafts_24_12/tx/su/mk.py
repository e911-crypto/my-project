# пробная сцена: линия + поддон + бак (просверлен) + насос + рама 13 + фильтры ВД
import bpy, sys, os, re, math
import hd785_hyd_suction as H, hd785_tx_mount as TM
from scene_drill import mach, drilled
R=os.environ["R"]; sc=bpy.context.scene.collection
def col(n):
    c=bpy.data.collections.new(n); sc.children.link(c); return c
def load(f,cn,pat,name,mat=None):
    with bpy.data.libraries.load(f) as (s,d): d.objects=[n for n in s.objects if re.search(pat,n)]
    c=col(name); obs=[o for o in d.objects if o and o.type=="MESH"]
    for o in obs: c.objects.link(o)
    bpy.context.view_layer.update()
    for o in obs:
        if mat is not None: o.matrix_basis=mat@o.matrix_basis
    print(name,len(obs)); return obs
load(R+"/tx/su/su.blend",None,r"^hyd_su_","hyd_suction")
load(R+"/tx/ctrl/c5.blend",None,r"@F3300-008024","pan",TM.to_machine())
load(R+"/show/show_v12.blend",None,r"^pto_pump_sh_|^hydtank|H0100-011007","neigh")
load(R+"/frame_b13/frame_v3.blend",None,r".","frame")
load(R+"/tx/pm/shf.blend",None,r"561-87-819|H3410-036007","filt")
bpy.context.view_layer.update()
tk=[o for o in bpy.data.objects if o.name.startswith("hydtank@561-84-8A561")]; assert len(tk)==1
P,holes=H.tank_pad_and_holes(); TH=[(mach(p),mach(a),r,H.T_WALL+0.004) for p,a,r,_ in holes]
drilled(tk[0],TH,"hyd_su_port",math.pi*sum(h[2]**2 for h in TH)*H.T_WALL*1e6)
bpy.ops.wm.save_as_mainfile(filepath=R+"/tx/su/su_t.blend",compress=True)
