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
BLACK = os.environ.get("BLACK"); BLK = mat("рама и бак", (.028, .029, .031), .1, .38)       # BLACK=regex — детали чёрной краской (рама, бак на шасси)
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
if os.environ.get("NAT"):                                      # заводская окраска: фото заказчика IMG_1780 / 1781 и docs/reference/engine_photos — весь агрегат одной тёмно-серой эмалью поверх крепежа
    P = mat("эмаль", (.060, .066, .070), .0, .36); W_ = mat("печать_", (.46, .46, .45), .0, .5); K_ = mat("чёрный глянец", (.012, .012, .014), .0, .27); G_ = mat("гофра", (.075, .078, .085), .0, .55); R_ = mat("резина__", (.026, .026, .028), .0, .62)
    YE, RE, SW, ZN = mat("жёлтая", (.50, .29, .006), .0, .5), mat("красная", (.36, .014, .012), .0, .5), mat("красная табличка", (.34, .016, .014), .0, .4), mat("табличка", (.42, .42, .41), .5, .42)
    RULES = [(r"shield_label_yellow", YE), (r"(shield|valve|ecu)_label_text", K_), (r"switch_label_text", W_), (r"switch_label", SW), (r"ecu_label", ZN),          # таблички — до общих правил: «shield» и «label» красили их в эмаль или белым по белому
             (r"nameplate_stripe", mat("красная полоса", (.50, .035, .03), .0, .4)), (r"nameplate_mark|cartridge20_label|filter_label|_logo|shield_label|valve_label", W_), (r"nameplate_screw", mat("винт", (.62, .62, .60), .9, .3)), (r"engine_nameplate", K_),
             (r"coolant_filter(_plate)?(@|$)", mat("синий фильтр", (.012, .055, .20), .0, .28)), (r"cartridge", K_),
             (r"warning_plate_yellow", YE), (r"warning_plate_red", RE), (r"warning_plate_text|emission_label@", K_), (r"warning_plate|emission_label_mark", W_),
             (r"fitting|_nut(@|\.)|ferrule|elbow|lug@|clip|seal_washer|starter_clutch|connector8", P),
             (r"fan_blade|fan_insert", mat("нейлон", (.33, .315, .235), .0, .42)), (r"rivet|flywheel_ring|fw_|flywheel(@|$)|clutch", mat("сталь_", (.55, .56, .58), .9, .34)),
             (r"conduit|corrug", G_), (r"hose(@|_|$)|belt(@|$|_v)|vbelt|rubber|cable|cushion|grommet|sheath|harness|band@|terminal_cap|connector_E|_conn|connector$|oring|seal", R_), (r"", P)]
light, black = mat("ф_сталь", (.66, .67, .68), .9, .28), mat("ф_чёрный", (.035, .035, .04), .2, .4)
def HLset(d):
    if os.environ.get("NAT"): q = d.normalized(); HL.rotation_euler = (q + V((0, 0, .35)) + q.cross(V((0, 0, 1))) * .3).to_track_quat("Z", "Y").to_euler()


def printed(o): return any(k and k.use_nodes and any(n.type == "TEX_IMAGE" for n in k.node_tree.nodes) for k in o.data.materials)


for o in sc.objects:
    if printed(o):
        for k in o.data.materials: k.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (.46, .46, .45, 1)
        print("ПЕЧАТЬ", o.name); continue                # деталь с напечатанной картинкой (этикетка фильтра и т. п.) оставляет свой материал
    m = BLK if BLACK and re.search(BLACK, o.name) else next(q for r, q in RULES if re.search(r, o.name))
    if m is None:
        o.data.materials.clear(); o.data.materials.append(light); o.data.materials.append(black)
    else: o.data.materials.clear(); o.data.materials.append(m)
cam = bpy.data.cameras.new("c"); co = bpy.data.objects.new("c", cam); sc.collection.objects.link(co); sc.camera = co; cam.clip_start = .01
for e, ang, d in ((2.6, .06, (-.5, -.6, .9)), (1.1, .4, (.8, -.4, .5))):
    l = bpy.data.lights.new("s", "SUN"); l.energy = e; l.angle = ang; q = bpy.data.objects.new("s", l); sc.collection.objects.link(q); q.rotation_euler = V(d).to_track_quat("Z", "Y").to_euler()
w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True; g = w.node_tree.nodes["Background"].inputs; g[0].default_value = (.82, .87, .92, 1); g[1].default_value = 0.85
if os.environ.get("NAT"):                                      # тёмная эмаль: деталь освещена сильнее, а фон для камеры прежний; плюс свет со стороны камеры
    nt = w.node_tree; b2 = nt.nodes.new("ShaderNodeBackground"); b2.inputs[0].default_value = (.93, .96, 1.0, 1); b2.inputs[1].default_value = float(os.environ.get("AMB", 1.5)); mx = nt.nodes.new("ShaderNodeMixShader"); lp = nt.nodes.new("ShaderNodeLightPath")
    nt.links.new(lp.outputs["Is Camera Ray"], mx.inputs[0]); nt.links.new(b2.outputs[0], mx.inputs[1]); nt.links.new(w.node_tree.nodes["Background"].outputs[0], mx.inputs[2]); nt.links.new(mx.outputs[0], next(n for n in nt.nodes if n.type == "OUTPUT_WORLD").inputs[0])
    hl = bpy.data.lights.new("hl", "SUN"); hl.energy = float(os.environ.get("HEAD", 1.35)); hl.angle = .25; HL = bpy.data.objects.new("hl", hl); sc.collection.objects.link(HL)
r = sc.render; r.engine = "CYCLES"; r.threads_mode = "FIXED"; r.threads = 4; sc.cycles.samples = n; sc.cycles.use_denoising = True; r.resolution_x, r.resolution_y = W, H; r.resolution_percentage = 100; sc.view_settings.view_transform = "Standard"
if os.environ.get("PHOTO"):                                    # фотографический профиль (photo_real.py): фактура, цех, подставка; солнца и мир выше заменяются
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import photo_real as PR
    for o in list(sc.objects):
        if o.type == "LIGHT": bpy.data.objects.remove(o)
    for o in sc.objects:
        if o.type == "MESH": o.pass_index = 1 if re.search(PR.CAST, o.name) else 0
    for m in {s.material for o in sc.objects if o.type == "MESH" for s in o.material_slots if s.material}: PR.dress(m, bevel=float(os.environ.get("BEVEL", 0.0007)))
    ZF = -1.04; ROOM, AREA = PR.studio(sc, ((0.574, -0.407), (0.71, 0.478, 0.041)), ZF, -1.12, 1.08); KEY = []
    sc.view_settings.view_transform = os.environ.get("VIEW", "AgX"); sc.view_settings.look = os.environ.get("LOOK", "AgX - High Contrast"); sc.view_settings.exposure = float(os.environ.get("EXPO", 0.35)); cy = sc.cycles; cy.use_adaptive_sampling = True; cy.adaptive_threshold = 0.03; cy.max_bounces = 6; cy.diffuse_bounces = 3; cy.glossy_bounces = 4; cy.caustics_reflective = cy.caustics_refractive = False; cy.sample_clamp_indirect = 4.0
    HLset = lambda d: None
for v in views.split(";"):
    name, q = v.split("="); a, t = q.split(">"); C = V([float(x) for x in a.split(",")]); *T, L = (float(x) for x in t.split(",")); T = V(T); cam.lens = L
    co.matrix_world = Matrix.Translation(C) @ (C - T).to_track_quat("Z", "Y").to_matrix().to_4x4(); HLset(C - T)
    if os.environ.get("PHOTO"): PR.aim(sc, AREA, ROOM, KEY, C, T, ZF, cam, {"sprava": 226.0, "speredi": 243.0, "szadi": 236.0, "speredi_sleva": 240.0, "szadi_sprava": 229.0}.get(name, 240.0))
    r.filepath = os.path.join(out, name + ".png"); bpy.ops.render.render(write_still=True); print("DONE", name)
