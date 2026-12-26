class_name VehicleLights
extends Node3D
## Свет машины (docs/WORLD_PHYSICS.md: ночь, фары): ближний и дальний, противотуманные, боковые рабочие, задний ход, стоп-сигналы, поворотники, маяк.
## HD785-7: места ламп — по сетке двойника (hd785_v2_chassis: линзы ext_led, ext_lamp_yellow, ext_red_lens, ext_amber_lens, ext_amber_globe).
## Сила света — в канделах, освещённость падает с квадратом расстояния; в единицы движка переводит NightLight.pre (привыкание глаза).
## Канделы фар 561-06-83370 и ламп 562-06-3A330 в каталоге НЕ УКАЗАНЫ → ОЦЕНКА по обычным светодиодным фарам карьерной техники.

const CD := {"low": 25000.0, "high": 60000.0, "fog": 8000.0, "side": 3000.0, "back": 4000.0, "stop": 90.0, "tail": 9.0, "turn": 300.0, "beacon": 500.0}
const WARM := Color(1.0, 0.97, 0.92)
const HD := {      # группа: [поверхность, x0, x1, y0, y1, z0, z1]
	"head": ["ext_led", -3.0, 3.0, 2.48, 2.65, 4.4, 4.8], "fog": ["ext_lamp_yellow", -3.0, 3.0, 2.6, 2.95, 4.4, 4.9], "side": ["ext_led", -3.0, 3.0, 2.1, 2.4, 0.8, 1.2],
	"back": ["ext_led", -1.0, 1.0, 2.36, 2.6, -2.7, -2.3], "stop": ["ext_red_lens", -1.0, 1.0, 2.0, 2.5, -2.7, -2.3],
	"turn_l": ["ext_amber_lens", 0.0, 1.0, 2.0, 2.5, -2.7, -2.3], "turn_r": ["ext_amber_lens", -1.0, 0.0, 2.0, 2.5, -2.7, -2.3], "beacon": ["ext_amber_globe", -3.0, -2.6, 3.1, 3.5, 4.3, 4.7]}
const TINT := {"head": Color(1.0, 0.97, 0.92), "fog": Color(1.0, 0.82, 0.35), "side": Color(1.0, 0.97, 0.92), "back": Color(1.0, 0.97, 0.92), "stop": Color(1.0, 0.03, 0.01), "turn_l": Color(1.0, 0.42, 0.02), "turn_r": Color(1.0, 0.42, 0.02), "beacon": Color(1.0, 0.45, 0.03)}

static var _lens := {}        # группа → сетка линзы (общая для всех машин)
static var all: Array[VehicleLights] = []

var v                         # машина
var on := {}                  # группа → 0…1
var spots := {}               # группа → Array[Light3D]
var glow := {}                # группа → [MeshInstance3D, ShaderMaterial]
var hd := false
var manual := -1              # −1 — автомат, 0 — выключено, 1 — ближний, 2 — дальний (водитель-игрок)
var dirt := 0.0               # грязь на стёклах фар гасит свет
var _t := 0.0
var _far := false
var _brk := 0.0
var _yaw := 0.0
var _y0 := 0.0
var _v0 := 0.0

func _init(veh) -> void:
	v = veh; name = "Lights"; hd = v.kind == "haul"

func _enter_tree() -> void: all.append(self)
func _exit_tree() -> void: all.erase(self)

func _ready() -> void:
	_t = randf()
	if hd and v.get("v2"):
		for g in HD: _lens_node(g)
		for sx in [-1.0, 1.0]:
			_spot("low", Vector3(sx * 2.425, 2.565, 4.60), Vector3(sx * 0.03, -0.062, 1.0), 34.0, 130.0, WARM, true)      # ближний: ось на 3,5° вниз — пятно с ≈ 20 м, встречных не слепит
			_spot("high", Vector3(sx * 2.425, 2.565, 4.60), Vector3(0.0, -0.012, 1.0), 14.0, 260.0, WARM, false)
			_spot("fog", Vector3(sx * 2.45, 2.78, 4.72), Vector3(sx * 0.10, -0.20, 1.0), 48.0, 45.0, TINT.fog, false)
			_spot("side", Vector3(sx * 2.50, 2.245, 1.0), Vector3(sx * 0.45, -0.75, -0.9), 50.0, 25.0, WARM, false)      # боковая: светит вдоль борта на задние колёса
			_spot("back", Vector3(sx * 0.35, 2.35, -2.53), Vector3(sx * 0.12, -0.24, -1.0), 48.0, 45.0, WARM, false)
		_omni("stop", Vector3(0.0, 2.24, -2.66), 12.0, TINT.stop); _omni("turn_l", Vector3(0.37, 2.24, -2.62), 10.0, TINT.turn_l); _omni("turn_r", Vector3(-0.37, 2.24, -2.62), 10.0, TINT.turn_r)
		_omni("beacon", Vector3(-2.79, 3.46, 4.485), 40.0, TINT.beacon)
	else:                                   # прочая техника: фары — по габаритам машины (ОЦЕНКА), до выверки моделей по их каталогам
		var d: Vector3 = v.dims; var y := minf(d.y * 0.45, 1.6)
		for sx in [-1.0, 1.0]: _spot("low", Vector3(sx * d.x * 0.36, y, d.z * 0.5 + 0.05), Vector3(sx * 0.03, -0.05, 1.0), 32.0, 90.0, WARM, false)
		_omni("stop", Vector3(0.0, y, -d.z * 0.5 - 0.1), 8.0, TINT.stop)

func _spot(g: String, p: Vector3, dir: Vector3, half: float, rng: float, c: Color, main: bool) -> void:
	var l := SpotLight3D.new(); l.position = p; l.spot_angle = half; l.spot_range = rng; l.spot_attenuation = 2.0; l.spot_angle_attenuation = 0.6; l.light_color = c; l.light_specular = 0.6
	l.distance_fade_enabled = true; l.distance_fade_begin = 500.0; l.distance_fade_length = 150.0; l.visible = false; l.set_meta("main", main); l.light_volumetric_fog_energy = 1.0
	add_child(l); l.basis = Basis.looking_at(dir.normalized(), Vector3.UP)
	if not spots.has(g): spots[g] = []
	spots[g].append(l)

func _omni(g: String, p: Vector3, rng: float, c: Color) -> void:
	var l := OmniLight3D.new(); l.position = p; l.omni_range = rng; l.omni_attenuation = 2.0; l.light_color = c; l.light_specular = 0.3; l.distance_fade_enabled = true; l.distance_fade_begin = 200.0; l.distance_fade_length = 60.0; l.visible = false
	add_child(l); spots[g] = [l]

## Светящаяся линза: настоящие грани линзы из модели, на 1,5 мм наружу
func _lens_node(g: String) -> void:
	if not _lens.has(g): _lens[g] = _cut(HD[g])
	if _lens[g] == null: return
	var m := ShaderMaterial.new(); m.shader = preload("res://shaders/lamp_glow.gdshader"); m.set_shader_parameter("tint", TINT[g])
	var mi := MeshInstance3D.new(); mi.mesh = _lens[g]; mi.material_override = m; mi.visible = false; mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF; mi.set_meta("part_boxes", []); add_child(mi); glow[g] = [mi, m]

static func _cut(d: Array) -> ArrayMesh:
	var src := TruckV2.part("chassis"); if src == null: return null
	var st := SurfaceTool.new(); st.begin(Mesh.PRIMITIVE_TRIANGLES); var tri := []; var box := AABB(Vector3(d[1], d[3], d[5]), Vector3(d[2] - d[1], d[4] - d[3], d[6] - d[5]))
	for i in src.mesh.get_surface_count():
		var b: Material = src.mesh.surface_get_material(i); if b == null or not str(b.resource_name).begins_with(d[0]): continue
		if d[0] == "ext_amber_lens" and str(b.resource_name).begins_with("ext_amber_globe"): continue
		var a := src.mesh.surface_get_arrays(i); if a.is_empty(): continue
		var P: PackedVector3Array = a[Mesh.ARRAY_VERTEX]; var N: PackedVector3Array = a[Mesh.ARRAY_NORMAL]; var I: PackedInt32Array = a[Mesh.ARRAY_INDEX]
		for k in range(0, I.size() - 2, 3):
			if not box.has_point((P[I[k]] + P[I[k + 1]] + P[I[k + 2]]) / 3.0): continue
			tri.append([absf(P[I[k]].z + P[I[k + 1]].z + P[I[k + 2]].z), P[I[k]] + N[I[k]] * 0.0015, P[I[k + 1]] + N[I[k + 1]] * 0.0015, P[I[k + 2]] + N[I[k + 2]] * 0.0015, N[I[k]], N[I[k + 1]], N[I[k + 2]]])
	tri.sort_custom(func(a, b): return a[0] > b[0])                # наружные грани первыми: внутренний слой линзы отсекается глубиной и не светит вторым разом
	for t in tri: for q in 3: st.set_normal(t[4 + q]); st.add_vertex(t[1 + q])
	src.free(); return st.commit() if not tri.is_empty() else null

## Что включено: ближний — всегда на ходу (правила: и днём), дальний — в темноте без встречных, маяк — при работающем двигателе
func _logic(dt: float) -> void:
	var e = G.world.env_ctrl; var dark: float = 1.0 - (e.daylight if e != null else 1.0); var foul: bool = e != null and e.weather in ["fog", "blizzard", "rain", "snow", "dust"]
	var sp := 0.0; var run := false; var bp := 0.0; var bk := false; var yr := 0.0
	if v is WheeledVehicle:
		sp = v.linear_velocity.dot(v.global_transform.basis.z); run = v.engine_on and not (v.parked and absf(sp) < 0.1); bk = v.reverse; yr = v.angular_velocity.y
		bp = v.hd.bp if v.get("hd") != null else (1.0 if v.brake > 0.5 else 0.0)
	else:                                   # вспомогательная техника едет по траектории: замедление и поворот — по её движению
		bk = v.rev; sp = v.v_cur * (-1.0 if bk else 1.0); run = v.moving or v.status == "work" or absf(sp) > 0.1; var y: float = v.global_rotation.y
		if dt > 0.0: yr = wrapf(y - _y0, -PI, PI) / dt; bp = 1.0 if absf(sp) < absf(_v0) - 0.4 * dt else 0.0
		_y0 = y; _v0 = sp
	_brk = lerpf(_brk, bp, minf(1.0, dt * 12.0))
	var w: Dictionary = {"low": 1.0 if run else 0.0, "high": 0.0, "fog": 1.0 if run and foul else 0.0, "side": 1.0 if run and dark > 0.6 else 0.0, "back": 1.0 if run and (bk or sp < -0.15) else 0.0}
	w["high"] = 1.0 if run and dark > 0.6 and sp > 3.0 and not _far and not foul else 0.0
	if manual >= 0: w.low = 1.0 if manual > 0 else 0.0; w.high = 1.0 if manual > 1 else 0.0
	for g in w: on[g] = move_toward(on.get(g, 0.0), w[g], dt * 12.0)
	on.head = maxf(on.low, on.high); on.stop = maxf(1.0 if _brk > 0.03 else 0.0, 0.1 if run else 0.0)
	_yaw = lerpf(_yaw, yr, minf(1.0, dt * 1.5)); var bl := 1.0 if fmod(_t, 0.7) < 0.36 else 0.0      # 85 включений в минуту
	on.turn_l = bl if run and _yaw > 0.09 else 0.0; on.turn_r = bl if run and _yaw < -0.09 else 0.0
	on.beacon = pow(maxf(0.0, cos(TAU * _t * 2.0)), 6.0) if run else 0.0                                   # отражатель делает 2 оборота в секунду (ОЦЕНКА)

func _process(dt: float) -> void:
	_t += dt
	if G.world == null or not is_instance_valid(v): return
	if fmod(_t, 1.0) < dt: _seldom()
	_logic(dt)
	var k := NightLight.k() * (1.0 - 0.7 * dirt); var kk := NightLight.k(); var cam := get_viewport().get_camera_3d() if get_viewport() != null else null; var near := cam != null and cam.global_position.distance_to(global_position) < 140.0
	for g in spots:
		var a: float = on.get(g, 0.0); var cd: float = CD.get(g, CD.turn); var e := a * cd * k * (1.0 if g != "stop" else 0.5)
		for l in spots[g]:
			var vis := e / 25.0 > 0.0004                                                    # на 5 м меньше четырёх десятитысячных — не видно
			if l.visible != vis: l.visible = vis
			if vis: l.light_energy = e
			if l.get_meta("main", false) and l.shadow_enabled != (near and vis): l.shadow_enabled = near and vis
	for g in glow:
		var a: float = on.get(g, 0.0); var mi: MeshInstance3D = glow[g][0]; var vis := a > 0.02
		if mi.visible != vis: mi.visible = vis
		if vis: (glow[g][1] as ShaderMaterial).set_shader_parameter("power", a * _lum(g) * clampf(sqrt(kk * 31250.0), 1.0, 20.0))
static func _lum(g: String) -> float: return {"head": 9.0, "fog": 5.0, "side": 5.0, "back": 5.0, "stop": 2.2, "turn_l": 3.0, "turn_r": 3.0, "beacon": 4.0}.get(g, 3.0)

func _seldom() -> void:
	var so = v.get_node_or_null("Soiling"); if so != null: dirt = clampf(so.side * 0.5 + so.mud * 0.4, 0.0, 1.0)
	_far = false; var f: Vector3 = v.global_transform.basis.z                                             # дальний гасят за 150 м до встречной
	for o in G.world.vehicles:
		if o == v or not is_instance_valid(o): continue
		var d: Vector3 = o.global_position - v.global_position; var L := d.length()
		if L < 150.0 and d.dot(f) > L * 0.8: _far = true; break

## Сколько люкс дают лампы у точки p — к этому свету привыкает глаз
static func lux_at(p: Vector3) -> float:
	var s := LightMast.lux_at(p)
	for x in all:
		var d := p.distance_squared_to(x.global_position); if d > 40000.0: continue
		s += (float(x.on.get("low", 0.0)) * CD.low + float(x.on.get("high", 0.0)) * CD.high * 0.3) * 2.0 / maxf(d, 400.0) * 0.25
	return s
