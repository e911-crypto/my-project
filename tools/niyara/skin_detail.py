"""Детализация кожи: к материалам кожи (лицо/торс/руки/ноги) подключаются карты исходного набора 8K (ChannelPack:
R — шероховатость, G — микрорельеф пор) — рельеф через Bump, шероховатость по карте. Цвет не меняется.
python skin_detail.py -- src dst  (env BUMPS — сила, BUMPD — глубина м)"""
import bpy, sys, os
a = sys.argv[sys.argv.index("--") + 1:]; E = lambda k, d: float(os.environ.get(k, d)); T = "/home/user/ext/CharMorph-db/characters/reom/textures/8K/"
bpy.ops.wm.open_mainfile(filepath=a[0]); o = bpy.data.objects["cm_reom"]
for mi, pack in ((3, "Face"), (4, "Torso"), (5, "Arms"), (6, "Legs")):
    m = o.data.materials[mi]; nt = m.node_tree; b = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
    for n in [n for n in nt.nodes if n.label == "detail"]: nt.nodes.remove(n)
    uv = nt.nodes.new("ShaderNodeUVMap"); uv.uv_map = "UVMap"; uv.label = "detail"
    tx = nt.nodes.new("ShaderNodeTexImage"); tx.label = "detail"; tx.image = bpy.data.images.load("/tmp/claude-0/s/704453742176/scratchpad/reom/%s_ChannelPack_fill.png" % pack, check_existing=True); tx.image.colorspace_settings.name = 'Non-Color'; nt.links.new(uv.outputs[0], tx.inputs[0])
    sp = nt.nodes.new("ShaderNodeSeparateColor"); sp.label = "detail"; nt.links.new(tx.outputs[0], sp.inputs[0])
    mr = nt.nodes.new("ShaderNodeMapRange"); mr.label = "detail"; mr.inputs[3].default_value = E("R0", 0.32); mr.inputs[4].default_value = E("R1", 0.62); nt.links.new(sp.outputs[0], mr.inputs[0]); nt.links.new(mr.outputs[0], b.inputs["Roughness"])
    bp = nt.nodes.new("ShaderNodeBump"); bp.label = "detail"; bp.inputs["Strength"].default_value = E("BUMPS", 0.8); bp.inputs["Distance"].default_value = E("BUMPD", 0.0008); nt.links.new(sp.outputs[1], bp.inputs["Height"]); nt.links.new(bp.outputs[0], b.inputs["Normal"])
    if "Subsurface Weight" in b.inputs: b.inputs["Subsurface Weight"].default_value = E("SSS", 0.12); b.inputs["Subsurface Radius"].default_value = (1.0, 0.35, 0.2)
    if "Subsurface Scale" in b.inputs: b.inputs["Subsurface Scale"].default_value = 0.006
    print("кожа %s: карты %s подключены" % (m.name, pack))
bpy.ops.wm.save_as_mainfile(filepath=a[1])
