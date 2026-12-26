"""Глиняный вид модели: vw.py <выход.jpg> <A|B|x,y,z,tx,ty,tz,fov> [ширина] файлы.glb… — камера фото или своя; цвет по имени материала"""
import sys, bpy, numpy as np, cv2, os
from mathutils import Matrix, Vector
out, cam, wd = sys.argv[1], sys.argv[2], int(sys.argv[3]); H = os.environ.get("K", "uaz")
bpy.ops.wm.read_factory_settings(use_empty=True)
for f in sys.argv[4:]: bpy.ops.import_scene.gltf(filepath=f)
C = {"body": (.42, .44, .46, .35), "trim": (.03, .03, .032, .6), "black": (.015, .015, .016, .7), "seal": (.01, .01, .01, .5), "chrome": (.8, .8, .8, .12), "glass": (.05, .07, .08, .05), "lens": (.75, .78, .8, .08), "bright": (.6, .6, .6, .3), "tyre": (.02, .02, .02, .8), "rim": (.35, .36, .37, .35), "red": (.45, .02, .015, .2), "amber": (.8, .3, .02, .2), "refl": (.8, .8, .82, .15), "chassis": (.04, .04, .04, .6), "mirror": (.8, .82, .85, .03), "frit": (.01, .01, .01, .4), "plate_f": (.8, .8, .8, .4), "plate_r": (.8, .8, .8, .4), "lamp_in": (.09, .09, .095, .35), "led": (.9, .92, .95, .1), "glass_bulb": (.7, .72, .75, .05), "liner": (.03, .03, .032, .55), "clear": (.8, .8, .8, .1), "rubber": (.02, .02, .02, .7), "inner": (.10, .10, .10, .7), "alu": (.5, .5, .5, .4)}
C.update({"rimd": (.09, .092, .1, .4), "gloss": (.012, .012, .013, .1), "clear": (.12, .12, .125, .1), "glass_bulb": (.55, .57, .6, .05), "alum": (.4, .41, .42, .4), "tankp": (.03, .03, .03, .5), "exhaust": (.16, .13, .1, .7), "discm": (.35, .34, .33, .35), "steel": (.4, .4, .4, .35)})
C.update({"dash": (.045, .046, .05, .6), "trimd": (.03, .031, .034, .5), "trimg": (.22, .23, .24, .45), "silver": (.42, .43, .45, .35), "silverd": (.33, .34, .36, .4), "stackd": (.07, .072, .078, .55), "btn": (.018, .018, .02, .4), "icon": (.8, .82, .8, .5), "redt": (.6, .03, .02, .4), "green": (.05, .55, .12, .4), "lcd": (.01, .012, .016, .12), "dial": (.012, .012, .014, .5), "grille": (.03, .03, .03, .6), "carpet": (.035, .035, .038, .95), "mat": (.02, .02, .022, .55), "rubber": (.02, .02, .02, .7), "leather": (.025, .025, .027, .45), "leather2": (.05, .05, .055, .5), "grip": (.04, .041, .045, .55), "seatc": (.09, .092, .1, .9), "seats": (.05, .051, .056, .8), "seatb": (.03, .03, .033, .9), "stitch": (.75, .75, .73, .7), "steel": (.3, .3, .31, .4), "headl": (.55, .55, .53, .9), "pillar": (.42, .42, .41, .7), "discm": (.45, .44, .43, .3), "alum": (.5, .5, .5, .4), "exhaust": (.2, .16, .13, .7), "tankp": (.03, .03, .03, .5), "strap": (.03, .03, .033, .8)})
for m in bpy.data.materials:
    n = m.name.split(".")[0]; c = C.get(n, (.3, .3, .3, .6)); m.use_nodes = True; m.node_tree.nodes.clear(); b = m.node_tree.nodes.new("ShaderNodeBsdfPrincipled"); o = m.node_tree.nodes.new("ShaderNodeOutputMaterial"); m.node_tree.links.new(b.outputs[0], o.inputs[0]); b.inputs["Base Color"].default_value = (*c[:3], 1); b.inputs["Roughness"].default_value = c[3]; b.inputs["Metallic"].default_value = 1. if n in ("chrome", "refl", "bright", "mirror") else 0.
    if n in ("glass", "lens"): b.inputs["Alpha"].default_value = .25
if os.environ.get("AS"):      # сборка: колёса и тормоза по местам
    J = lambda x, y, z: Vector((x, -z, y)); col = bpy.context.scene.collection; HL = os.environ.get("K") == "hil"; zf_, zr_, xt_, ry_ = (1.5425, -1.5425, .772, .376) if HL else (1.5, -1.5, .765, .376) if os.environ.get("K") == "l2" else (1.38, -1.62, .80, .3745)
    for nm, xx in (("wheel", None), ("brake_f", zf_), ("brake_r", zr_)):
        o0 = bpy.data.objects.get(nm)
        if o0 is None: continue
        for sg in (1, -1):
            for z_ in ((zf_, zr_) if xx is None else (xx,)):
                for sub in ([o0] + list(o0.children_recursive)):
                    if sub.type != "MESH": continue
                    q_ = bpy.data.objects.new(nm, sub.data); col.objects.link(q_); q_.matrix_world = Matrix.Translation(J(sg * xt_, ry_, z_)) @ Matrix.Rotation(0 if sg > 0 else np.pi, 4, "Z")
        o0.hide_render = True
        for sub in o0.children_recursive: sub.hide_render = True
s = bpy.context.scene; w = bpy.data.worlds.new("w"); s.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (.75, .82, .92, 1); w.node_tree.nodes["Background"].inputs[1].default_value = .8
_p = bpy.data.lights.new("p", "POINT"); _p.energy = float(os.environ.get("PL", 0)); _p.shadow_soft_size = .15; _po = bpy.data.objects.new("p", _p); _po.location = (0, .3, 1.75); s.collection.objects.link(_po)
l = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN")); l.data.energy = 2.6; l.data.angle = .05; l.rotation_euler = (np.radians(48), 0, np.radians(35 if cam != "B" else 140)); s.collection.objects.link(l)
bpy.ops.mesh.primitive_plane_add(size=60, location=(0, 0, float(os.environ.get("ZG", 0)))); g = bpy.context.object; mg = bpy.data.materials.new("gr"); g.data.materials.append(mg); mg.use_nodes = True; mg.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (.35, .34, .33, 1)
c = bpy.data.cameras.new("c"); co = bpy.data.objects.new("c", c); s.collection.objects.link(co); s.camera = co; c.clip_start = .02
if cam in "AB":
    from pcam import load
    p, sz = load(H, cam); f = np.exp(p[0]) * 1000; cy, sy, cp, sp, cr, sr = np.cos(p[1]), np.sin(p[1]), np.cos(p[2]), np.sin(p[2]), np.cos(p[3]), np.sin(p[3]); fw = np.array([sy * cp, sp, cy * cp]); r = np.cross(fw, [0, 1, 0]); r /= np.linalg.norm(r); u = np.cross(r, fw); r, u = cr * r + sr * u, -sr * r + cr * u; e = p[4:7]; c.sensor_width = 36; c.lens = f / sz[0] * 36; ht = int(wd * sz[1] / sz[0])
else:
    q = [float(v) for v in cam.split(",")]; e = np.array(q[:3]); fw = np.array(q[3:6]) - e; fw /= np.linalg.norm(fw); r = np.cross(fw, [0, 1, 0] if abs(fw[1]) < .99 else [0, 0, 1]); r /= np.linalg.norm(r); u = np.cross(r, fw); c.sensor_width = 36; c.lens = 18 / np.tan(np.radians(q[6] / 2)); ht = int(wd * .62)
T = lambda v: Vector((v[0], -v[2], v[1])); R = Matrix((T(r), T(u), -T(fw))).transposed(); co.matrix_world = Matrix.Translation(T(e)) @ R.to_4x4()
s.render.engine = "CYCLES"; s.cycles.samples = int(os.environ.get("SPP", 20)); s.cycles.use_denoising = False; s.cycles.max_bounces = 4; s.render.threads_mode = "FIXED"; s.render.threads = 3; s.render.resolution_x, s.render.resolution_y = wd, ht; s.render.film_transparent = False; s.view_settings.view_transform = "Standard"; s.render.image_settings.file_format = "PNG"; s.render.filepath = out + ".png"; bpy.ops.render.render(write_still=True)
im = cv2.imread(out + ".png"); os.remove(out + ".png"); cv2.imwrite(out, cv2.bilateralFilter(im, 5, 18, 3), [1, 90])
