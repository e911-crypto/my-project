import bpy, sys, math, re, os
from mathutils import Vector
src,out=sys.argv[-2:]
bpy.ops.wm.open_mainfile(filepath=src)
scn=bpy.context.scene
eng=[e.identifier for e in bpy.types.RenderSettings.bl_rna.properties['engine'].enum_items]
scn.render.engine='BLENDER_EEVEE_NEXT' if 'BLENDER_EEVEE_NEXT' in eng else 'BLENDER_EEVEE'
w=bpy.data.worlds.new("w"); scn.world=w; w.use_nodes=True
w.node_tree.nodes["Background"].inputs[0].default_value=(1,1,1,1); w.node_tree.nodes["Background"].inputs[1].default_value=1.0
scn.view_settings.view_transform='Standard'
try: scn.eevee.taa_render_samples=8
except Exception as e: print(e)
# реалистичные цвета по фото: docs/reference/hd785_1.jpg (жёлтый Komatsu, чёрные шины, жёлтые диски),
# docs/reference/engine_photos/saa12v140e3_side_pump.jpg (двигатель тёмно-серый), komatsu.com R6219-71-1111 (ТНВД тёмно-серый)
# замеры с фото заказчика IMG_1584 / 1585 / 1591 / 1612 (sRGB → линейные): диск (0,78 0,59 0,16), рама и низ (0,10 0,10 0,09), шина (0,17 0,18 0,21)
YEL=(0.57,0.31,0.022); FRM=(0.055,0.055,0.052); EGR=(0.10,0.105,0.10); TGR=(0.12,0.125,0.12); BLK=(0.022,0.022,0.023); ZN=(0.55,0.55,0.52); STL=(0.42,0.43,0.44)
CHR=(0.80,0.81,0.82); BRZ=(0.60,0.42,0.18); DGR=(0.10,0.10,0.11); ALU=(0.62,0.63,0.63); RUST=(0.30,0.20,0.14)
PAINT={"chassis":FRM,"blk":EGR,"power_tx":TGR,"power_shafts":FRM,"wheels":YEL,"front_brakes_R":FRM,"front_brakes_L":FRM}
MC={}
def mat(c, rough=0.55, metal=0.0):
    k=(c,rough,metal)
    if k not in MC:
        m=bpy.data.materials.new("g%d"%len(MC)); m.use_nodes=True; p=m.node_tree.nodes['Principled BSDF']
        p.inputs['Base Color'].default_value=(*c,1); p.inputs['Roughness'].default_value=rough; p.inputs['Metallic'].default_value=metal; MC[k]=m
    return MC[k]
P=[]; cnt={}
for o in bpy.data.objects:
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
    elif cn in ("front_brakes_R","front_brakes_L") and re.search(r"hub|cover|cap", t): m=mat(YEL)
    elif cn=="chassis" and re.search(r"bush|bearing|ball|spherical|race", t): m=mat(STL,0.35,0.8)
    Pq=[o.matrix_world@Vector(q) for q in o.bound_box]; xmax=max(abs(q.x) for q in Pq)
    # по фото заказчика IMG_1584 / 1585 / 2514: ступицы и их крышки жёлтые; цилиндры подъёма кузова — жёлтая гильза, хромированные ступени и шток
    if cn.startswith("front_brakes") and t in ("ступица","крышка","колпак"): m=mat(YEL)
    if cn=="chassis" and t in ("cover","carrier","hub","retainer") and xmax>2.0: m=mat(YEL)
    if cn=="chassis" and t=="cylinder_no1": m=mat(YEL)
    if cn=="chassis" and t in ("cylinder_no2","piston_rod"): m=mat(CHR,0.2,0.9)
    o.data.materials.clear(); o.data.materials.append(m); cnt[cn]=cnt.get(cn,0)+1
    P+= Pq
print("COUNT",cnt, sum(cnt.values()))
lo=Vector([min(p[i] for p in P) for i in range(3)]); hi=Vector([max(p[i] for p in P) for i in range(3)]); c=(lo+hi)/2; R=(hi-lo).length/2
print("BBOX",lo,hi)
cam=bpy.data.objects.new("cam",bpy.data.cameras.new("cam")); scn.collection.objects.link(cam); scn.camera=cam; cam.data.type='ORTHO'; cam.data.clip_end=200
sun=bpy.data.objects.new("sun",bpy.data.lights.new("sun",'SUN')); sun.data.energy=4.0; scn.collection.objects.link(sun)
scn.render.resolution_x, scn.render.resolution_y = 1800, 1200
V={"front_left":(-0.75,-1.0,0.55),"front_right":(0.75,-1.0,0.55),"rear_right":(0.8,1.0,0.6),"rear_left":(-0.8,1.0,0.6),"side_left":(-1,0.0,0.08),"top":(0.001,-0.02,1),"bottom":(0.3,-0.5,-1),"front":(0.0,-1,0.12)}
for k in os.environ.get("VIEWS","front_left,rear_right,side_left,top").split(','):
    d=Vector(V[k]).normalized(); cam.location=c+d*40; cam.data.ortho_scale=2.05*R*(0.72 if k in("front",) else 1.0)
    cam.rotation_euler=(-d).to_track_quat('-Z','Y').to_euler(); sun.rotation_euler=(d+Vector((0.25,-0.2,0.5))).normalized().to_track_quat('Z','Y').to_euler()
    scn.render.filepath=out+"/gen_%s.png"%k; bpy.ops.render.render(write_still=True); print("DONE",k,flush=True)
