"""Светлые кадры узла двигателя: unit_shots.py <blend> <папка> "имя=cx,cy,cz>tx,ty,tz,фокус;…" [скрыть regex] [W,H,spp] — оси Blender файла, м.
Материалы — по слову в имени детали: литьё серое, сталь светлая, латунь и бронза жёлтые, резина чёрная; форсунки — со своими материалами."""
import math
import os
import re
import sys

import bpy
from mathutils import Matrix, Vector as V

b, out, views = sys.argv[1:4]; hide = sys.argv[4] if len(sys.argv) > 4 else "$^"; W, H, n = (int(t) for t in (sys.argv[5] if len(sys.argv) > 5 else "1800,1200,48").split(","))
bpy.ops.wm.open_mainfile(filepath=b); sc = bpy.context.scene; os.makedirs(out, exist_ok=True)
for o in list(sc.objects):
    if o.type != "MESH" or re.search(hide, o.name): bpy.data.objects.remove(o)


def mat(name, col, metal, rough):
    m = bpy.data.materials.new(name); m.use_nodes = True; q = m.node_tree.nodes["Principled BSDF"].inputs; q["Base Color"].default_value = (*col, 1); q["Metallic"].default_value = metal; q["Roughness"].default_value = rough; return m


PAINT = mat("краска двигателя", (.235, .25, .265), .15, .42); ALU = mat("литьё алюминий", (.50, .52, .54), .45, .45)
RULES = [(r"cartridge20_label|_logo", mat("печать", (.8, .8, .8), .0, .5)), (r"cartridge", mat("патрон фильтра", (.02, .02, .022), .1, .22)),
         (r"bolt|nut(@|_)|washer|stud|screw", mat("крепёж_", (.62, .60, .52), .85, .32)),
         (r"hose|belt(@|$)|rubber|cable|cushion|grommet|conduit|sheath|ca_conn4", mat("резина_", (.03, .03, .033), .0, .6)),
         (r"fan_blade", mat("лопасть", (.10, .105, .11), .0, .45)), (r"fan_spider|fan_vbelt|crank_pulley|alt_pulley", mat("чёрная краска", (.05, .052, .055), .2, .4)),
         (r"intake_(manifold|connector)|valley_cover|air_heater|ca_tube|alt_front|alt_rear|ecu_c|starter_nose", ALU),
         (r"gearcase(@|_cover)|frontcover@|fwh_housing|pan@|support|cylinder_block|head_body|ocF_cover|ocB_cover|of_head|of_plate|of_adapter|wp_housing|thermo_(housing|case)|damper_body|damper_cover|adapter|fuel_pump_(housing|feed)|fuel_drive_housing|starter_yoke|starter_center|wp_pipe|ol_case|fan_tp_bracket|trunnion", PAINT),
         (r"injector(@|$)", None), (r"exhaust_manifold|housing_turbine|turbo_housing_center", mat("жаростойкий чугун", (.24, .20, .175), .25, .62)), (r"housing_blower|impeller", mat("литой алюминий", (.70, .71, .72), .6, .40)), (r"oring|seal|gasket|grommet|connector", mat("резина", (.05, .05, .055), 0, .6)), (r"bushing|guide(@|$)|valve_guide|holder_washer|terminal", mat("бронза", (.62, .43, .18), .8, .35)),
         (r"head_cover|follower_cover(@|$)", mat("алюминий", (.62, .64, .66), .5, .45)), (r"cylinder_block|main_cap|head_body|bracket(@|$)|spacer", mat("чугун", (.13, .145, .16), .15, .5)),
         (r"bolt|nut|washer|pin|screw|dowel|plug", mat("крепёж", (.55, .54, .48), .85, .32)), (r"spring", mat("пружина", (.30, .36, .42), .7, .35)), (r"holder", mat("поковка", (.36, .35, .34), .5, .5)),
         (r"", mat("сталь", (.60, .62, .65), .85, .32))]
light, black = mat("ф_сталь", (.66, .67, .68), .9, .28), mat("ф_чёрный", (.035, .035, .04), .2, .4)
for o in sc.objects:
    m = next(q for r, q in RULES if re.search(r, o.name))
    if m is None:
        o.data.materials.clear(); o.data.materials.append(light); o.data.materials.append(black)
    else: o.data.materials.clear(); o.data.materials.append(m)
cam = bpy.data.cameras.new("c"); co = bpy.data.objects.new("c", cam); sc.collection.objects.link(co); sc.camera = co; cam.clip_start = .01
for e, ang, d in ((2.6, .06, (-.5, -.6, .9)), (1.1, .4, (.8, -.4, .5))):
    l = bpy.data.lights.new("s", "SUN"); l.energy = e; l.angle = ang; q = bpy.data.objects.new("s", l); sc.collection.objects.link(q); q.rotation_euler = V(d).to_track_quat("Z", "Y").to_euler()
w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True; g = w.node_tree.nodes["Background"].inputs; g[0].default_value = (.82, .87, .92, 1); g[1].default_value = 0.85
r = sc.render; r.engine = "CYCLES"; r.threads_mode = "FIXED"; r.threads = 4; sc.cycles.samples = n; sc.cycles.use_denoising = True; r.resolution_x, r.resolution_y = W, H; r.resolution_percentage = 100; sc.view_settings.view_transform = "Standard"
for v in views.split(";"):
    name, q = v.split("="); a, t = q.split(">"); C = V([float(x) for x in a.split(",")]); *T, L = (float(x) for x in t.split(",")); T = V(T); cam.lens = L
    co.matrix_world = Matrix.Translation(C) @ (C - T).to_track_quat("Z", "Y").to_matrix().to_4x4(); r.filepath = os.path.join(out, name + ".png"); bpy.ops.render.render(write_still=True); print("DONE", name)
