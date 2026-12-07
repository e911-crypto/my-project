"""Белок глаза без проекции старого снимка (она сдвинулась после правок головы и давала тёмный белок). python eyes_clean.py -- in.blend out.blend"""
import bpy, sys
S = "/tmp/claude-0/s/704453742176/scratchpad/"; a = sys.argv[sys.argv.index("--") + 1:]; bpy.ops.wm.open_mainfile(filepath=S + a[0]); k = 0
for m in bpy.data.materials:
    if not m.use_nodes: continue
    for n in m.node_tree.nodes:
        if n.type == 'MIX_SHADER' and n.inputs[0].is_linked and n.inputs[0].links[0].from_node.type == 'TEX_IMAGE' and "eyemask" in (n.inputs[0].links[0].from_node.image.name if n.inputs[0].links[0].from_node.image else ""):
            m.node_tree.links.remove(n.inputs[0].links[0]); n.inputs[0].default_value = 0.0; k += 1; print("снята проекция снимка:", m.name)
print("материалов исправлено:", k); bpy.ops.wm.save_as_mainfile(filepath=S + a[1])
