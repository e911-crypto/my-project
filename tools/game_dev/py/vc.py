"""vc.py <выход.jpg> <ширина> <файл.glb> "x,y,z,tx,ty,tz,fov" … — вид модели с цветом вершин, виды в ряд"""
import bpy, sys, math, numpy as np, cv2, os
from mathutils import Vector
out, W, g = sys.argv[1], int(sys.argv[2]), sys.argv[3]
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=g); sc = bpy.context.scene
for m in bpy.data.materials:
    m.use_nodes = True; t = m.node_tree; t.nodes.clear(); b = t.nodes.new("ShaderNodeBsdfPrincipled"); o = t.nodes.new("ShaderNodeOutputMaterial"); a = t.nodes.new("ShaderNodeVertexColor"); k = t.nodes.new("ShaderNodeVectorMath"); k.operation = "MULTIPLY"; t.links.new(a.outputs[0], k.inputs[0]); t.links.new(a.outputs[0], k.inputs[1]); t.links.new(k.outputs[0], b.inputs["Base Color"]); b.inputs["Roughness"].default_value = .55; t.links.new(b.outputs[0], o.inputs[0])
w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (.62, .70, .80, 1); w.node_tree.nodes["Background"].inputs[1].default_value = .9
s = bpy.data.objects.new("s", bpy.data.lights.new("s", "SUN")); s.data.energy = 3.2; s.data.angle = .02; s.rotation_euler = (math.radians(48), 0, math.radians(150)); sc.collection.objects.link(s)
cam = bpy.data.objects.new("c", bpy.data.cameras.new("c")); sc.collection.objects.link(cam); sc.camera = cam; cam.data.clip_start = .01; sc.render.engine = "CYCLES"; sc.cycles.samples = 24; sc.cycles.use_denoising = False; sc.render.resolution_x = W; sc.render.resolution_y = W; sc.render.threads_mode = "FIXED"; sc.render.threads = 2; R = []
c = lambda x, y, z: Vector((x, -z, y))
for v in sys.argv[4:]:
    q = [float(x) for x in v.split(",")]; e, t = c(*q[:3]), c(*q[3:6]); cam.location = e; cam.rotation_euler = (t - e).to_track_quat("-Z", "Y").to_euler(); cam.data.angle = math.radians(q[6]); sc.render.filepath = out + ".tmp.png"; bpy.ops.render.render(write_still=True); R.append(cv2.imread(out + ".tmp.png"))
os.remove(out + ".tmp.png"); cv2.imwrite(out, np.hstack(R))
