import bpy, sys
a = sys.argv[sys.argv.index("--") + 1:]; bpy.ops.wm.open_mainfile(filepath=a[0]); o = bpy.data.objects["cm_reom"]
for n in o.data.materials[3].node_tree.nodes:
    if n.type == 'TEX_IMAGE' and n.image and "albedo" in n.image.name or (n.type == 'TEX_IMAGE' and n.image and (n.image.name.startswith("head_mos") or n.image.name.startswith("head_merged"))): n.image = bpy.data.images.load(a[2]); print("лицо: текстура", a[2])
if len(a) > 3 and a[3] == "bald":
    for nm in ("hair", "hair_t"):
        if nm in bpy.data.objects: bpy.data.objects.remove(bpy.data.objects[nm])
if len(a) > 3 and a[3] == "bald" and "ao" in o.data.color_attributes:        # затенение было запечено под причёску — без волос не нужно
    for d in o.data.color_attributes["ao"].data: d.color = (1.0, 1.0, 1.0, 1.0)
bpy.ops.wm.save_as_mainfile(filepath=a[1])
