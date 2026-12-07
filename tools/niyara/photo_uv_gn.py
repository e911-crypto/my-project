"""Развёртка фото на сглаженной поверхности: модификатор узлов геометрии «photo_uv» сразу после сглаживания (до скелета, если он есть)
записывает в «photoproj» проекцию положения каждой точки сглаженной сетки камерой фото (та же камера, что в photo_proj: Xc из
reom/cam_fixed.json). Так фото ложится на рендер точно (без сдвига от сглаживания), а в позах едет вместе с кожей.
python photo_uv_gn.py -- in.blend out.blend"""
import bpy, sys, json, numpy as np
from PIL import Image
S = "/tmp/claude-0/s/704453742176/scratchpad/"; a = sys.argv[sys.argv.index("--") + 1:]
PW, PH = Image.open(S + "nw/photo.jpg").size; A_ = np.array(json.load(open(S + "reom/cam_photo.json"))["A"])
a1, a2 = A_[:3, 0], A_[:3, 1]; s = 0.5 * (np.linalg.norm(a1) + np.linalg.norm(a2)); rgt = a1 / np.linalg.norm(a1); dn = a2 - rgt * (a2 @ rgt); dn /= np.linalg.norm(dn)
Xc = np.array(json.load(open(S + "reom/cam_fixed.json"))["Xc"])
bpy.ops.wm.open_mainfile(filepath=S + a[0], load_ui=False); bo = bpy.data.objects["body_hunter"]
ku = rgt * s / PW; cu = 0.5 - (Xc @ rgt) * s / PW                 # u = P·ku + cu
kv = -dn * s / PH; cv = 0.5 + (Xc @ dn) * s / PH                  # v = 1 − (PH/2 + (P−Xc)·dn·s)/PH = P·kv + cv
ng = bpy.data.node_groups.get("photo_uv") or bpy.data.node_groups.new("photo_uv", "GeometryNodeTree")
ng.nodes.clear(); ng.interface.clear()
ng.interface.new_socket("Geometry", in_out='INPUT', socket_type='NodeSocketGeometry'); ng.interface.new_socket("Geometry", in_out='OUTPUT', socket_type='NodeSocketGeometry')
N = ng.nodes; L = ng.links; gi = N.new("NodeGroupInput"); go = N.new("NodeGroupOutput"); pos = N.new("GeometryNodeInputPosition")
def dot_add(k, c):
    d = N.new("ShaderNodeVectorMath"); d.operation = 'DOT_PRODUCT'; L.new(pos.outputs[0], d.inputs[0]); d.inputs[1].default_value = tuple(k)
    m = N.new("ShaderNodeMath"); m.operation = 'ADD'; L.new(d.outputs["Value"], m.inputs[0]); m.inputs[1].default_value = float(c); return m
mu = dot_add(ku, cu); mv = dot_add(kv, cv)
cx = N.new("ShaderNodeCombineXYZ"); L.new(mu.outputs[0], cx.inputs[0]); L.new(mv.outputs[0], cx.inputs[1])
st = N.new("GeometryNodeStoreNamedAttribute"); st.data_type = 'FLOAT2'; st.domain = 'CORNER'; st.inputs["Name"].default_value = "photoproj"
L.new(gi.outputs[0], st.inputs["Geometry"]); L.new(cx.outputs[0], st.inputs["Value"]); L.new(st.outputs[0], go.inputs[0])
md = bo.modifiers.get("photo_uv") or bo.modifiers.new("photo_uv", 'NODES'); md.node_group = ng
names = [m.name for m in bo.modifiers]; i_sub = names.index("sub"); i_me = names.index("photo_uv")
with bpy.context.temp_override(object=bo):
    bpy.ops.object.modifier_move_to_index(modifier="photo_uv", index=i_sub + 1 if i_me > i_sub else i_sub)
print("модификаторы:", [m.name for m in bo.modifiers]); bpy.ops.wm.save_as_mainfile(filepath=S + a[1])
