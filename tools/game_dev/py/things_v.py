import bpy, sys, math, os
from mathutils import Vector
out, W, g = sys.argv[1], int(sys.argv[2]), sys.argv[3]
T = {"latex": (.045, .10, .24, .55, 0), "knit": (.55, .53, .48, .95, 0), "cover": (.035, .055, .13, .5, 0), "paper": (.72, .69, .60, .9, 0), "label": (.80, .78, .72, .8, 0), "pen": (.02, .06, .30, .3, 0), "steel": (.6, .6, .6, .3, 1), "cord": (.45, .42, .35, .9, 0),
     "case": (.022, .022, .024, .5, 0), "face": (.03, .03, .033, .4, 0), "lcd": (.32, .16, .03, .2, 0), "knob": (.018, .018, .02, .45, 0), "mark": (.8, .8, .8, .6, 0), "key": (.06, .06, .065, .5, 0), "cordb": (.018, .018, .019, .55, 0), "bracket": (.10, .10, .105, .4, 1), "slot": (.004, .004, .004, .9, 0), "cup": (.78, .76, .72, .7, 0), "sleeve": (.26, .16, .085, .85, 0), "lid": (.03, .028, .027, .35, 0)}
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=g); sc = bpy.context.scene
for m in bpy.data.materials:
    q = T.get(m.name.split(".")[0], (.8, 0, .8, .5, 0)); m.use_nodes = True; b = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"); b.inputs["Base Color"].default_value = (*q[:3], 1); b.inputs["Roughness"].default_value = q[3]; b.inputs["Metallic"].default_value = q[4]
P = {"gloves": (-.30, 0, 0), "journal": (-.05, 0, 0), "cup": (.115, 0, 0), "radio": (.33, .0, .13), "mic": (.33, .0, .13)}      # координаты Blender: x, −z, y
for n, p in P.items(): bpy.data.objects[n].location = p
me = bpy.data.meshes.new("p"); me.from_pydata([(-2, -2, 0), (2, -2, 0), (2, 2, 0), (-2, 2, 0)], [], [(0, 1, 2, 3)]); o = bpy.data.objects.new("p", me); sc.collection.objects.link(o); o.location.z = -.0003
mt = bpy.data.materials.new("fl"); mt.use_nodes = True; next(n for n in mt.node_tree.nodes if n.type == "BSDF_PRINCIPLED").inputs["Base Color"].default_value = (.17, .17, .165, 1); me.materials.append(mt)
w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (.62, .68, .75, 1); w.node_tree.nodes["Background"].inputs[1].default_value = .8
s = bpy.data.objects.new("s", bpy.data.lights.new("s", "SUN")); s.data.energy = 3; s.data.angle = .02; s.rotation_euler = (math.radians(48), 0, math.radians(-35)); sc.collection.objects.link(s)
c = bpy.data.objects.new("c", bpy.data.cameras.new("c")); sc.collection.objects.link(c); sc.camera = c; c.data.clip_start = .01
v = [float(x) for x in (sys.argv[4] if len(sys.argv) > 4 else ".02,-.62,.50,.02,0,.03,56").split(",")]; c.location = v[:3]; c.rotation_euler = (Vector(v[3:6]) - c.location).to_track_quat("-Z", "Y").to_euler(); c.data.angle = math.radians(v[6])
sc.render.engine = "CYCLES"; sc.cycles.samples = 48; sc.cycles.use_denoising = False; sc.render.resolution_x = W; sc.render.resolution_y = W * 9 // 16; sc.render.threads_mode = "FIXED"; sc.render.threads = 2; sc.render.filepath = os.path.abspath(out); sc.render.image_settings.file_format = "JPEG"; bpy.ops.render.render(write_still=True)
