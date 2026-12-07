"""Версия без полос на бёдрах — только на передней стороне; сзади и сбоку возвращается исходная текстура ног.
Смешение по нормали поверхности (Geometry.Normal.y): спереди (нормаль к −Y) — текстура без полос, сзади — исходная. python legs_front_only.py -- in.blend out.blend"""
import bpy, sys, os
S = "/tmp/claude-0/s/704453742176/scratchpad/"; a = sys.argv[sys.argv.index("--") + 1:]; E = lambda k, d: float(os.environ.get(k, d))
bpy.ops.wm.open_mainfile(filepath=S + a[0]); nt = bpy.data.materials["ny_legs"].node_tree
gn = nt.nodes.new("ShaderNodeNewGeometry"); sp = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(gn.outputs["Normal"], sp.inputs[0])
mr = nt.nodes.new("ShaderNodeMapRange"); mr.inputs[1].default_value = E("F0", 0.10); mr.inputs[2].default_value = E("F1", 0.55); mr.inputs[3].default_value = 0.0; mr.inputs[4].default_value = 1.0
neg = nt.nodes.new("ShaderNodeMath"); neg.operation = 'MULTIPLY'; neg.inputs[1].default_value = -1.0; nt.links.new(sp.outputs["Y"], neg.inputs[0]); nt.links.new(neg.outputs[0], mr.inputs[0])      # вес спереди: −N.y
for n in list(nt.nodes):
    if n.type != 'TEX_IMAGE' or not n.image or "_ns" not in n.image.filepath: continue
    orig = S + "reom/" + os.path.basename(n.image.filepath).replace("_ns.png", ".png")
    o = nt.nodes.new("ShaderNodeTexImage"); o.image = bpy.data.images.load(orig); o.interpolation = n.interpolation; o.extension = n.extension
    if "ChannelPack" in orig: o.image.colorspace_settings.name = "Non-Color"
    if n.inputs[0].is_linked: nt.links.new(n.inputs[0].links[0].from_socket, o.inputs[0])
    mx = nt.nodes.new("ShaderNodeMixRGB"); nt.links.new(mr.outputs[0], mx.inputs[0]); nt.links.new(o.outputs["Color"], mx.inputs[1]); nt.links.new(n.outputs["Color"], mx.inputs[2])
    for l in list(n.outputs["Color"].links):
        if l.to_node != mx: tn, ts = l.to_node, l.to_socket; nt.links.remove(l); nt.links.new(mx.outputs[0], ts)
    print("смешение перед/зад:", os.path.basename(orig))
bpy.ops.wm.save_as_mainfile(filepath=S + a[1])
