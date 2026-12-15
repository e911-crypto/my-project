"""Сверка глаз одной и той же камерой относительно головы: python eyecmp.py -- in.blend fix|orig rest|pose out.png
Камера и свет заданы в системе головы в покое и переносятся позой кости головы — кадр стоящей и сидящей фигуры совпадает."""
import bpy, sys, numpy as np
from mathutils import Vector, Matrix
sys.path.insert(0, '/tmp/claude-0/s/980377828174/scratchpad/ny')
a = sys.argv[sys.argv.index('--') + 1:]
bpy.ops.wm.open_mainfile(filepath=a[0], load_ui=False)
sc = bpy.context.scene; ny = bpy.data.objects['ny']
if a[1] == 'fix':
    import eyefix; print('EYEFIX', eyefix.fix_eye_materials(ny))
if a[2] == 'rest': ny.data.pose_position = 'REST'
bpy.context.view_layer.update()
pb = ny.pose.bones['DEF-spine.006']; A = np.array(ny.matrix_world)
Hm = A @ np.array(pb.matrix) @ np.linalg.inv(np.array(pb.bone.matrix_local)) @ np.linalg.inv(A)   # покой -> поза (голова)
for o in bpy.data.objects:
    if o.type == 'LIGHT': o.hide_render = True
    if o.users_collection and any(c.name == 'chassis' for c in o.users_collection): o.hide_render = True
sc.render.engine = 'CYCLES'; sc.cycles.samples = 48; sc.cycles.use_denoising = True
sc.render.resolution_x, sc.render.resolution_y = 960, 480
sc.view_settings.view_transform = 'AgX'; sc.view_settings.exposure = 0.0
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (0.75, 0.8, 0.85, 1); w.node_tree.nodes['Background'].inputs[1].default_value = 0.6
def H(p): return (Hm @ np.array([*p, 1.0]))[:3]
def light(n, p, en, size):
    ld = bpy.data.lights.new(n, 'AREA'); ld.energy = en; ld.size = size; o = bpy.data.objects.new(n, ld); sc.collection.objects.link(o)
    o.location = H(p); d = Vector(H((0, -0.09, 1.585))) - o.location; o.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
light('e1', (0.35, -0.9, 1.9), 60, 0.8); light('e2', (-0.5, -0.8, 1.7), 30, 0.8)
cam = bpy.data.objects.new('ce', bpy.data.cameras.new('ce')); sc.collection.objects.link(cam); sc.camera = cam
cam.data.type = 'PERSP'; cam.data.lens = 135; cam.data.clip_start = 0.01
loc = H((0.0, -0.55, 1.585)); tgt = H((0.0, -0.09, 1.585)); up = Hm[:3, :3] @ np.array([0, 0, 1.0])
f = (tgt - loc) / np.linalg.norm(tgt - loc); r = np.cross(f, up); r /= np.linalg.norm(r); u = np.cross(r, f)
M = np.eye(4); M[:3, 0] = r; M[:3, 1] = u; M[:3, 2] = -f; M[:3, 3] = loc; cam.matrix_world = Matrix(M.tolist())
sc.render.filepath = a[3]; bpy.ops.render.render(write_still=True); print('КАДР', a[3])
