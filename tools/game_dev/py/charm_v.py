import bpy, sys, math, numpy as np, cv2, os
from mathutils import Vector
out, W, g = sys.argv[1], int(sys.argv[2]), sys.argv[3]
T = {"cord": (.075, .018, .016, .88, 0), "leather": (.115, .045, .020, .5, 0), "stitch": (.52, .44, .30, .8, 0), "silver": (.62, .62, .60, .3, 1), "stone": (.36, .035, .022, .16, 0), "wood": (.135, .062, .026, .36, 0), "tassel": (.30, .028, .024, .82, 0), "steel": (.6, .6, .62, .24, 1), "strap": (.03, .03, .032, .58, 0), "blue": (.012, .05, .2, .7, 0), "gold": (.6, .4, .075, .62, 0)}
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=g); sc = bpy.context.scene
for m in bpy.data.materials:
    q = T.get(m.name.split(".")[0], (.5, .5, .5, .5, 0)); m.use_nodes = True; b = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"); b.inputs["Base Color"].default_value = (*q[:3], 1); b.inputs["Roughness"].default_value = q[3]; b.inputs["Metallic"].default_value = q[4]
for i, n in enumerate(("tumar", "beads", "fob", "pennant")): bpy.data.objects[n].location.x = -.18 + .12 * i
w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (.62, .68, .75, 1); w.node_tree.nodes["Background"].inputs[1].default_value = .9
s = bpy.data.objects.new("s", bpy.data.lights.new("s", "SUN")); s.data.energy = 3; s.data.angle = .02; s.rotation_euler = (math.radians(50), 0, math.radians(150)); sc.collection.objects.link(s)
c = bpy.data.objects.new("c", bpy.data.cameras.new("c")); sc.collection.objects.link(c); sc.camera = c; c.data.clip_start = .01; c.location = (.25, .72, .06); c.rotation_euler = (Vector((0, 0, -.068)) - c.location).to_track_quat("-Z", "Y").to_euler(); c.data.angle = math.radians(38)
sc.render.engine = "CYCLES"; sc.cycles.samples = 40; sc.cycles.use_denoising = False; sc.render.resolution_x = W; sc.render.resolution_y = W // 2; sc.render.threads_mode = "FIXED"; sc.render.threads = 2; sc.render.filepath = out; sc.render.image_settings.file_format = "JPEG"; bpy.ops.render.render(write_still=True)
