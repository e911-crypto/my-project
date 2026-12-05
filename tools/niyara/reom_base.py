"""Готовая модель Reom (CharMorph-db, CC-BY: ComplexAce — сетка, Hope — морфы и текстуры): женский вариант, текстуры, сохранение."""
import bpy, sys, os, glob, json, numpy as np
R = "/home/user/ext/CharMorph-db/characters/reom/"; S = "/tmp/claude-0/s/704453742176/scratchpad/"
MORPHS = json.loads(os.environ.get("MORPHS", '{"Body_FemaleNew": 1.0}'))
bpy.ops.wm.open_mainfile(filepath=R + "char.blend")
o = bpy.data.objects["cm_reom"]
for x in list(bpy.data.objects):
    if x is not o: bpy.data.objects.remove(x)
co = np.load(R + "morphs/L1/Default.npy").astype(np.float64)
def delta(name):
    for d in ("L2", "L3"):
        p = R + "morphs/%s/%s" % (d, name)
        if os.path.exists(p + ".npy"): return np.load(p + ".npy").astype(np.float64)
        if os.path.exists(p + ".npz"):
            z = np.load(p + ".npz"); a = np.zeros_like(co); a[z["idx"]] = z["delta"]; return a
    raise KeyError(name)
for n, w in MORPHS.items(): co += delta(n) * w
for v, c in zip(o.data.vertices, co): v.co = c
names = ["Sclera_Cornea", "Iris", "Pupil", "Face", "Torso", "Arms", "Legs", "Mouth", "Tongue", "Gums", "Teeth"]
for i, n in enumerate(names): o.data.materials[i] = bpy.data.materials[n]
cs = {"Face_ChannelPack", "Arms_ChannelPack", "Legs_ChannelPack", "Torso_ChannelPack", "Iris_Height_Edit", "ReomLipMask", "EyeSclera_Cornea_Opacity", "EyeSclera_Height"}
RES = os.environ.get("TEXRES", "4K")
def fill(nt):
    for n in nt.nodes:
        if n.bl_idname == "ShaderNodeTexImage" and n.name.startswith("tex_"):
            b = n.name[4:]; c = glob.glob(R + "textures/%s/%s.*" % (RES, b)) + glob.glob(R + "textures/%s.*" % b)
            if c:
                n.image = bpy.data.images.load(c[0], check_existing=True); n.image.colorspace_settings.name = "Non-Color" if b in cs else "sRGB"
            else: print("нет текстуры", b)
        if n.bl_idname == "ShaderNodeGroup" and n.node_tree: fill(n.node_tree)
for m in bpy.data.materials:
    if m.node_tree: fill(m.node_tree)
g = bpy.data.node_groups.get("CharMorphSettings")
if g:
    for n in g.nodes:
        if n.bl_idname == "NodeGroupOutput": continue
        print("settings", n.bl_idname, n.name, [(s.name, getattr(s, "default_value", None)) for s in n.outputs][:20])
    for it in g.interface.items_tree: print("iface", it.name, it.item_type, getattr(it, "in_out", ""), getattr(it, "default_value", None))
sub = o.modifiers.new("sub", "SUBSURF"); sub.levels = 2; sub.render_levels = 2
for p in o.data.polygons: p.use_smooth = True
print("bbox", co.min(0).round(3), co.max(0).round(3))
bpy.ops.wm.save_as_mainfile(filepath=S + "reom/base.blend")
