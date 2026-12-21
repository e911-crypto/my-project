import bpy, sys, math, re, os
from mathutils import Vector
src,out=sys.argv[-2:]
bpy.ops.wm.open_mainfile(filepath=src)
scn=bpy.context.scene
scn.render.engine='CYCLES'; scn.cycles.device='CPU'; scn.cycles.samples=int(os.environ.get("SPP","40")); scn.cycles.use_denoising=True
scn.cycles.max_bounces=4; scn.cycles.use_adaptive_sampling=True; scn.cycles.adaptive_threshold=0.05
w=bpy.data.worlds.new("w"); scn.world=w; w.use_nodes=True
nt=w.node_tree; bg=nt.nodes["Background"]; sky=nt.nodes.new("ShaderNodeTexSky")
try: sky.sky_type='NISHITA'
except Exception:
    try: sky.sky_type='HOSEK_WILKIE'
    except Exception as e: print("sky",e)
for a,v in (("sun_elevation",math.radians(32)),("sun_rotation",math.radians(215)),("sun_intensity",0.0),("air_density",1.2),("dust_density",1.5)):
    try: setattr(sky,a,v)
    except Exception as e: print("skyattr",a,e)
nt.links.new(sky.outputs[0],bg.inputs[0]); bg.inputs[1].default_value=float(os.environ.get('SKY','1.0'))
print('SKYTYPE',sky.sky_type)
try: scn.view_settings.view_transform='Filmic'
except Exception:
    try: scn.view_settings.view_transform='AgX'
    except Exception as e: print(e)
# реалистичные цвета по фото: docs/reference/hd785_1.jpg (жёлтый Komatsu, чёрные шины, жёлтые диски),
# docs/reference/engine_photos/saa12v140e3_side_pump.jpg (двигатель тёмно-серый), komatsu.com R6219-71-1111 (ТНВД тёмно-серый)
# замеры с фото заказчика IMG_1584 / 1585 / 1591 / 1612 (sRGB → линейные): диск (0,78 0,59 0,16), рама и низ (0,10 0,10 0,09), шина (0,17 0,18 0,21)
YEL=(0.57,0.31,0.022); FRM=(0.016,0.016,0.015); EGR=(0.05,0.053,0.05); TGR=(0.06,0.062,0.06); BLK=(0.02,0.02,0.021); ZN=(0.55,0.55,0.52); STL=(0.42,0.43,0.44)
CHR=(0.80,0.81,0.82); BRZ=(0.60,0.42,0.18); DGR=(0.10,0.10,0.11); ALU=(0.62,0.63,0.63); RUST=(0.30,0.20,0.14)
PAINT={"chassis":FRM,"blk":EGR,"power_tx":TGR,"power_shafts":FRM,"wheels":YEL,"front_brakes_R":FRM,"front_brakes_L":FRM,"body":YEL,"front_support":YEL,
       "pto_pump_sh":TGR,"pto_pump_bc":TGR,"pto_pump_tc":TGR,"hyd_suction":FRM,"hyd_demand":FRM}   # кузов жёлтый — фото заказчика 1_front…4_right; насосы на ГТР окрашены
                                                                 # вместе с агрегатом (ОЦЕНКА: фото насосов на машине заказчика нет)
MC={}
def mat(c, rough=0.55, metal=0.0):
    k=(c,rough,metal)
    if k not in MC:
        m=bpy.data.materials.new("g%d"%len(MC)); m.use_nodes=True; p=m.node_tree.nodes['Principled BSDF']
        p.inputs['Base Color'].default_value=(*c,1); p.inputs['Roughness'].default_value=rough; p.inputs['Metallic'].default_value=metal; MC[k]=m
    return MC[k]
P=[]; cnt={}
HIDE=os.environ.get('HIDE')        # показ внутренностей: имена деталей (regex), снятых с кадра; в подписи кадра называть, что снято
# крупный план: NEAR="x,y,z,R" — в рендер идут только детали, чья габаритная рамка ближе R (м) к точке; модель не меняется, дальние
# детали снимаются с кадра (память: сцена с насосами ГТР не помещается в 15 ГБ). В подписи кадра называть радиус.
NEAR=[float(v) for v in os.environ["NEAR"].split(",")] if os.environ.get("NEAR") else None
HIDE_COLL=set(filter(None,os.environ.get("HIDE_COLL","").split(",")))   # коллекции, снятые с кадра (крупный план под кузовом); называть в подписи
for o in bpy.data.objects:
    if HIDE_COLL and o.users_collection and o.users_collection[0].name in HIDE_COLL: o.hide_render=True
    if NEAR and o.type=='MESH':
        _b=[o.matrix_world@Vector(q) for q in o.bound_box]
        _lo=[min(q[i] for q in _b) for i in range(3)]; _hi=[max(q[i] for q in _b) for i in range(3)]
        _d=math.sqrt(sum(max(_lo[i]-NEAR[i],0.0,NEAR[i]-_hi[i])**2 for i in range(3)))
        if _d>NEAR[3]: o.hide_render=True
if NEAR: print("NEAR: в кадре граней", sum(len(o.data.polygons) for o in bpy.data.objects if o.type=='MESH' and not o.hide_render), flush=True)
for o in bpy.data.objects:
    if HIDE and o.type=='MESH' and re.search(HIDE,o.name): o.hide_render=True
    if o.type!='MESH' or o.hide_render: continue
    cn=o.users_collection[0].name if o.users_collection else ""
    om=(o.data.materials[0].name.lower() if o.data.materials and o.data.materials[0] else "")
    t=o.name.split('@')[0].lower()
    m=mat(PAINT.get(cn,FRM))
    if re.search(r"rubber|hose|tyre|tire|black|plastic", om) or re.search(r"tyre|tire|oring|seal|gasket|boot|hose|belt|sensor|harness|wire", t): m=mat(BLK,0.8)
    elif re.search(r"zinc", om) or re.search(r"bolt|nut|washer|stud|screw|plug|clip|clamp|pin$|cotter", t): m=mat(ZN,0.45,0.6)
    elif re.search(r"bronze|brass|copper", om): m=mat(BRZ,0.45,0.6)
    elif re.search(r"chrome", om) or re.search(r"piston_rod|rod_chrome|cyl_rod|plunger|shaft$", t): m=mat(CHR,0.2,0.9)
    elif cn=="blk" and re.search(r"exhaust|turbo_turbine|turbine_housing|manifold_ex", t): m=mat(RUST,0.8)
    elif cn=="blk" and re.search(r"tube|pipe|rail|injector|fuel_supply_tube|injection", t): m=mat(STL,0.4,0.7)
    elif cn in("blk","power_tx") and re.search(r"gear|crank|camshaft|bearing|valve|spring|piston|liner|rod|rotor|tappet|roller|race|clutch|plate|disc|planet|carrier|sun|ring_gear|turbine|stator|impeller", t): m=mat(STL,0.35,0.8)
    elif cn=="blk" and re.search(r"fuel_pump_housing|feed_housing|feed_cover|pump_cover|frontcover|gearcase|head_cover|intake", t): m=mat(EGR)
    elif cn.startswith("pto_pump_") and re.search(r"_(drive|driven|coupling|sleeve|snapring|dowel|plate_sa|plate$)", t): m=mat(STL,0.35,0.8)   # шестерни, муфты, втулки, штифты
    elif cn in ("front_brakes_R","front_brakes_L") and re.search(r"hub|cover|cap", t): m=mat(YEL)
    elif cn=="chassis" and re.search(r"bush|bearing|ball|spherical|race", t): m=mat(STL,0.35,0.8)
    Pq=[o.matrix_world@Vector(q) for q in o.bound_box]; xmax=max(abs(q.x) for q in Pq)
    # по фото заказчика IMG_1584 / 1585 / 2514: ступицы и их крышки жёлтые; цилиндры подъёма кузова — жёлтая гильза, хромированные ступени и шток
    if cn.startswith("front_brakes") and t in ("ступица","крышка","колпак"): m=mat(YEL)
    if cn=="chassis" and t in ("cover","carrier","hub","retainer") and xmax>2.0: m=mat(YEL)
    if cn=="chassis" and "561-22-72891" in o.name: m=mat(YEL)     # крышка окна на внутреннем барабане ступицы (21.12.2026) — окрашена со ступицей
    if cn=="chassis" and t=="cylinder_no1": m=mat(YEL)
    if cn=="chassis" and t in ("cylinder_no2","piston_rod"): m=mat(CHR,0.2,0.9)
    # баки (IMG_1584 правый борт, IMG_1621 левый борт): корпуса, кронштейны, лестница — чёрная эмаль, как рама
    if cn=="chassis" and re.match(r"(fueltank|hydtank)", t) and re.search(r"black", om): m=mat(FRM)
    # передние опоры J3220 (фото 1_front): короба опор, крышки, короб противотуманки — жёлтые; корпуса фар, кронштейн фар, вязкие
    # опоры и кронштейны кабины — чёрные; стёкла фар — светлое стекло; линзы указателя поворота — оранжевые; втулки — сталь
    if cn=="front_support":
        if re.match(r"(lamp_assembly|lamp|viscous_mount)$", t) or (t=="bracket" and "561-85-81310" not in o.name): m=mat(FRM)
        if t=="lamp_lens": m=mat((0.80,0.82,0.83),0.05)
        if t=="lens": m=mat((0.85,0.30,0.02),0.3)
        if t=="spacer": m=mat(STL,0.35,0.8)
    # палуба R.H. (фото 4_right, GEN00119 стр. 85): платформы жёлтые, поручни, бортики, воздухоочистители, задние опоры — чёрные,
    # брызговик — резина; крышки под платформой — жёлтые (ОЦЕНКА)
    if cn=="deck" and (t=="platform" or (t=="cover" and "561-54-" in o.name)): m=mat(YEL)   # крышки очистителей 600-184-1611 — чёрные
    # насос автосмазки (фото 4_right: бак и крышка бака белые; на машине заказчика насос другой марки — цвет по фото): бак
    # 561-95-8A520 и крышка 561-95-8A510 — белые, голова насоса, кронштейны — чёрные
    if cn=="greasepump" and ("@561-95-8A520@" in o.name or "@561-95-8A510@" in o.name): m=mat((0.78,0.78,0.76),0.5)
    # патроны фильтра масла 600-211-1341 (фото komatsu.com 600-211-1341_PB-JPG-01…08): корпус — глянцевая чёрная эмаль, крышка —
    # металл, печать (…_label) — свой материал с картинкой надписи
    if t=="of_cartridge20": m=mat((0.008,0.008,0.009),0.12)
    if t=="of_cartridge20_base": m=mat(STL,0.3,0.9)
    # трубки ТНВД ↔ топливные блоки A4110 (20.12.2026): рукав шланга 29 — чёрная резина (общее правило «hose»), его ухо, ниппель, муфты
    # и гайка, шайбы-уплотнения 07005-01412, соединитель 2 и проставка 24 — оцинкованная сталь, как болты-штуцеры
    if t in ("fb_hose29_ferrule","fb_hose29_nut","fb_hose29_nipple","fb_hose29_eye","fb_seal_washer","fb_joint2","fb_spacer24"): m=mat(ZN,0.45,0.6)
    # привод вентилятора A5060 / A5030 (20.12.2026): вентилятор 600-645-7450 по фото docs/reference/fan_600-645-7450/ — перо белый
    # полиамид со стекловолокном (IMG_2596, IMG_2593), спайдер и заклёпки — чёрная эмаль, рамка вставки и накладка — серая сталь;
    # ремни — чёрная резина (общее правило), шкивы и корпус — краска двигателя
    if t=="fan_blade": m=mat((0.80,0.78,0.71),0.5)
    if t in ("fan_spider","fan_rivet"): m=mat(BLK,0.4,0.5)
    if t in ("fan_insert","fan_strap"): m=mat(STL,0.35,0.9)
    if t.startswith(("fan_bearing3","fan_tp_bearing4","fan_tp_needle16","fan_tp_race17")): m=mat(STL,0.25,0.9)
    # фильтры ВД H3410-036007 (рис. 396; фото узла на машине нет — ОЦЕНКА): кронштейны и плита — чёрная эмаль рамы, корпуса фильтров
    # и блоки — тёмно-серая грунтовка литья, колена рукавов, муфты, проставки, полуфланцы, реле — оцинкованная сталь
    if cn=="hyd_sh_filter":
        if re.search(r"_(fit[ab]|ferrule\d)$", t) or re.search(r"(spacer37_\d|flange\d|switch25)$", t): m=mat(ZN,0.45,0.6)
        if re.search(r"(filter5_\d_(head|bowl)|block(19|22))$", t): m=mat(DGR,0.5)
    # всасывающая линия H3410-036012 / H0100-011013 / F3300-008044 (фото узла на машине нет — ОЦЕНКА): трубы и кронштейн — чёрная
    # эмаль рамы (коллекция), корпус муфты 13 — оцинкованная сталь, рукав, хомуты, крепёж — по общим правилам выше
    if cn=="hyd_suction" and t=="hyd_su_coupling13": m=mat(ZN,0.45,0.6)
    # клапан рулевого 702-21-02700 на баке (фото клапана на машине нет — ОЦЕНКА): корпус, крышка, блок, планки, разгрузочный
    # клапан — чёрная эмаль, как бак; головка и полуфланцы порта D — оцинкованная сталь; золотник, пружины, тарелка, дроссель — сталь
    if cn=="hyd_demand":
        if re.search(r"_(head23|sflange25_\d)$", t): m=mat(ZN,0.45,0.6)
        if re.search(r"_(spool2|spring6|poppet10|spring11|orifice1)$", t): m=mat(STL,0.35,0.8)
    if t.endswith("_label") and o.data.materials and o.data.materials[0]: m=o.data.materials[0]
    o.data.materials.clear(); o.data.materials.append(m); cnt[cn]=cnt.get(cn,0)+1
    P+= Pq
print("COUNT",cnt, sum(cnt.values()))
lo=Vector([min(p[i] for p in P) for i in range(3)]); hi=Vector([max(p[i] for p in P) for i in range(3)]); c=(lo+hi)/2; R=(hi-lo).length/2
print("BBOX",lo,hi)
# площадка: щебень (как на фото заказчика)
import bmesh
gm=bpy.data.meshes.new("ground"); bm=bmesh.new(); bmesh.ops.create_grid(bm,x_segments=1,y_segments=1,size=120); bm.to_mesh(gm); bm.free()
g=bpy.data.objects.new("ground",gm); scn.collection.objects.link(g); g.location=(0,0,lo.z-0.002)
m=bpy.data.materials.new("gravel"); m.use_nodes=True; nt=m.node_tree; p=nt.nodes['Principled BSDF']; p.inputs['Roughness'].default_value=0.95
nz=nt.nodes.new("ShaderNodeTexNoise"); nz.inputs['Scale'].default_value=60.0; nz.inputs['Detail'].default_value=8.0
cr=nt.nodes.new("ShaderNodeValToRGB"); cr.color_ramp.elements[0].color=(0.10,0.085,0.07,1); cr.color_ramp.elements[1].color=(0.30,0.27,0.23,1)
nt.links.new(nz.outputs[0],cr.inputs[0]); nt.links.new(cr.outputs[0],p.inputs['Base Color'])
bp=nt.nodes.new("ShaderNodeBump"); bp.inputs['Strength'].default_value=0.6; nt.links.new(nz.outputs[0],bp.inputs['Height']); nt.links.new(bp.outputs[0],p.inputs['Normal'])
gm.materials.append(m)
sl=bpy.data.objects.new('sunlamp',bpy.data.lights.new('sunlamp','SUN')); sl.data.energy=float(os.environ.get('SUN','4.5')); sl.data.angle=math.radians(1.5); scn.collection.objects.link(sl)
sl.rotation_euler=Vector((-0.55,-0.65,0.62)).normalized().to_track_quat('Z','Y').to_euler()      # солнце спереди-слева сверху, как на фото IMG_1585
cam=bpy.data.objects.new("cam",bpy.data.cameras.new("cam")); scn.collection.objects.link(cam); scn.camera=cam; cam.data.lens=52; cam.data.clip_end=500
scn.render.resolution_x, scn.render.resolution_y = int(os.environ.get("RX","1600")), int(os.environ.get("RY","1067"))
scn.render.use_persistent_data = True   # 21.12.2026: несколько кадров за один запуск — сцена в памяти рендера не перестраивается
V={"front_left":((-9.5,-12.5,4.2),(0,-0.6,1.5)),"rear_right":((9.5,12.0,4.6),(0,-0.9,1.4)),"side_left":((-17,-0.8,2.4),(0,-0.8,1.6)),"rear":((0.6,15.5,2.6),(0,0,1.4)),"front_right":((9.5,-12.5,4.2),(0,-0.6,1.5)),"top":((-3.0,-4.0,19.0),(0,-0.8,1.0)),
   "side_right":((17,-0.8,2.4),(0,-0.8,1.6)),"tank_fuel":((-7.0,-3.6,2.7),(-1.4,-0.5,1.45)),"tank_hyd":((6.3,-3.6,3.0),(1.2,-0.1,1.55)),
   "axle_rear":((0.0,8.6,1.5),(0.0,2.1,1.35)),"axle_rear_q":((-2.3,6.6,2.3),(0.35,2.2,1.25)),"axle_top":((0.0,3.4,7.5),(0.0,2.1,1.3)),
   "susp_fork":((2.05,5.3,2.25),(0.78,2.62,2.20)),"susp_fork_rear":((0.50,6.4,1.85),(0.74,2.6,2.02))}   # крупные планы баков (борт: x < 0 — правый)
# Восемь кадров для показа (указание заказчика 19.12.2026, CLAUDE.md «Кадры для показа»): самосвал целиком в каждом кадре, каждый —
# отдельным файлом. Строгие виды — ортогональная камера (третий элемент — ширина кадра в метрах); 3/4 — перспектива.
# Габарит машины: длина 10,29, ширина 6,885 (по зеркалам), высота 5,05 м; середина по длине z ≈ −0,24 (Blender Y +0,24).
STD=("std_front","std_rear","std_left","std_right","std_q_front","std_q_rear","std_top","std_bottom")
V.update({"std_front":((0,-40,2.55),(0,0,2.55),9.6),"std_rear":((0,40,2.55),(0,0,2.55),9.6),
          "std_left":((40,0.24,2.55),(0,0.24,2.55),12.2),"std_right":((-40,0.24,2.55),(0,0.24,2.55),12.2),
          "std_q_front":((13.5,-15.5,6.2),(0,0.2,2.1)),"std_q_rear":((-13.5,16.5,6.6),(0,0.3,2.1)),
          "std_top":((0,0.24,40),(0,0.24,0),12.2),"std_bottom":((0,0.24,-40),(0,0.24,0),12.2)})
# STD_FIT=1 — кадры подгоняются по габариту сцены (поднятый кузов: высота до 10 м); центр и масштаб — по рамке lo…hi с полями 6 %
if os.environ.get("STD_FIT"):
    _asp = scn.render.resolution_x / scn.render.resolution_y; _c = (lo + hi) / 2; _e = hi - lo; _m = 1.12
    V.update({"std_front": ((_c.x, -60, _c.z), (_c.x, 0, _c.z), max(_e.x, _e.z * _asp) * _m),
              "std_rear": ((_c.x, 60, _c.z), (_c.x, 0, _c.z), max(_e.x, _e.z * _asp) * _m),
              "std_left": ((60, _c.y, _c.z), (0, _c.y, _c.z), max(_e.y, _e.z * _asp) * _m),
              "std_right": ((-60, _c.y, _c.z), (0, _c.y, _c.z), max(_e.y, _e.z * _asp) * _m),
              "std_top": ((_c.x, _c.y, 60), (_c.x, _c.y, 0), max(_e.y, _e.x * _asp) * _m),
              "std_bottom": ((_c.x, _c.y, -60), (_c.x, _c.y, 0), max(_e.y, _e.x * _asp) * _m)})
    _k = max(_e.y, _e.z * 1.3) / 10.3
    for _q in ("std_q_front", "std_q_rear"):
        _p, _t = Vector(V[_q][0]), Vector(V[_q][1]); _t2 = Vector((_t.x, _c.y, _c.z * 0.85)); V[_q] = (tuple(_t2 + (_p - _t) * _k), tuple(_t2))
# свои ракурсы (крупные планы по просьбе заказчика): CAMS="имя=px,py,pz,tx,ty,tz[,фокус];…" — камера и точка взгляда в осях сцены
for _cs in filter(None, os.environ.get("CAMS", "").split(";")):
    _n, _v = _cs.split("="); _f = [float(q) for q in _v.split(",")]
    V[_n] = ((_f[0], _f[1], _f[2]), (_f[3], _f[4], _f[5])); LENS = getattr(sys.modules[__name__], "LENS", {}); LENS[_n] = _f[6] if len(_f) > 6 else 52
views=os.environ.get("VIEWS","front_left").split(',')
if views==["std"]: views=list(STD)
for k in views:
    pos,tg=V[k][:2]; cam.location=pos; d=(Vector(tg)-Vector(pos)).normalized()
    cam.rotation_euler=d.to_track_quat('-Z','Y').to_euler()
    if abs(d.z)>0.99: cam.rotation_euler=(0.0,0.0,-math.pi/2) if d.z<0 else (math.pi,0.0,-math.pi/2)   # сверху / снизу: длина машины — по горизонтали кадра, перед справа
    if len(V[k])>2: cam.data.type='ORTHO'; cam.data.ortho_scale=V[k][2]
    else: cam.data.type='PERSP'; cam.data.lens=globals().get('LENS', {}).get(k, 52)
    g.hide_render=(k=="std_bottom" or k.startswith("under"))                                    # снизу грунт не показывается (и свои виды under*)
    back=Vector((-d.x,-d.y,0)).normalized(); side=Vector((-back.y,back.x,0))                       # солнце со стороны камеры, сбоку и сверху: кадр не против света
    if abs(d.z)>0.99: back=Vector((0.0,-0.5,-d.z)).normalized(); side=Vector((0.6,0,0))        # сверху / снизу: свет со стороны камеры, чуть сбоку
    sl.rotation_euler=((back*0.55+side*0.55+Vector((0,0,0.62))) if abs(d.z)<=0.99 else (back+side*0.5)).normalized().to_track_quat('Z','Y').to_euler()
    scn.render.filepath=out+"/photo_%s.png"%k; bpy.ops.render.render(write_still=True); print("DONE",k,flush=True)
