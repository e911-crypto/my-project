class_name AcUnits
extends Node3D
## Наружные блоки кондиционеров всех зданий: подробная модель (tools/town/ac), крыльчатка крутится, когда блок работает,
## от поддона вниз по фасаду — трубка конденсата на клипсах, с её конца капает вода, под ней мокрое пятно.
## Места: в модели здания — PLACES (стена, поворот), в городке — Infrastructure.AC. Оси блока: x вдоль стены, z от стены, стена z = 0.

const DIR: String = "res://assets/models/ac/"
const FAN: Vector3 = Vector3(-0.12, 0.0, 0.262)
const NIP: Vector3 = Vector3(0.05, -0.302, 0.22)
## здание → [точка на стене, поворот, четвертей; высота конца трубки над полом под блоком (< 0 — до земли)]
const PLACES: Dictionary = {
	"kpp": [[Vector3(-1.2, 2.25, 1.6), 0, -1.0]],
	"market": [[Vector3(-7.4, 2.55, 7.0), 0, -1.0], [Vector3(-4.6, 2.55, 7.0), 0, -1.0], [Vector3(1.2, 2.55, 7.0), 0, -1.0]],
	"abk": [[Vector3(-11.25, 3.55, 6.0), 0, -1.0], [Vector3(-3.75, 3.55, 6.0), 0, -1.0], [Vector3(3.75, 3.55, 6.0), 0, -1.0], [Vector3(11.25, 3.55, 6.0), 0, -1.0],
		[Vector3(-7.5, 4.95, -6.0), 2, -1.0], [Vector3(7.5, 4.95, -6.0), 2, -1.0], [Vector3(15.0, 3.6, -0.9), 1, -1.0], [Vector3(15.0, 3.6, 0.9), 1, -1.0]],
	"sport": [[Vector3(8.4, 4.88, -6.2), 0, 0.55], [Vector3(9.6, 4.88, -6.2), 0, 0.55], [Vector3(10.8, 4.88, -6.2), 0, 0.55]]}

static var me: AcUnits
static var spots: Array = []         ## [узел здания, имя модели]
static var all: Array = []           ## места всех блоков в мире

var _fans: Array = []                ## [узел крыльчатки, скорость об/с, уставка °C]
var _drops: Array = []
var _spot_m: ShaderMaterial
var _run: float = 0.0                ## доля работающих блоков: по жаре
var _t: float = 9.0

static func mark(mi: Node3D, path: String) -> void:
	var n: String = path.get_file().get_basename()
	if PLACES.has(n):
		spots.append([weakref(mi), n])

static func start(world: Node3D) -> void:
	if me != null and is_instance_valid(me):
		return
	me = AcUnits.new()
	me.name = "AcUnits"
	world.add_child(me)
	me._build()

static func _mats() -> Dictionary:
	var a: ShaderMaterial = TownProps._p(Color.WHITE, 1.0, 1.0, 0.30, "concrete_wall_003", 1.0, 2)
	a.set_shader_parameter("tx_d", load(DIR + "ac_d.jpg"))
	a.set_shader_parameter("tx_n", load(DIR + "ac_n.jpg"))
	a.set_shader_parameter("tx_a", load(DIR + "ac_a.jpg"))
	var d: Dictionary = {"ac_atlas": a}
	for i: String in ["1", "2"]:
		var l: ShaderMaterial = TownProps._p(Color.WHITE, 0.45, 0.0, 0.2, "concrete_wall_003", 1.0, 2, 0.0)
		l.set_shader_parameter("tx_d", load(DIR + "lab%s.png" % i))
		l.set_shader_parameter("tx_a", load(DIR + "ac_a.jpg"))
		d["ac_label" + i] = l
	for q: Array in [["wire", Color(0.09, 0.09, 0.095), 0.45, 0.0, 0.5], ["dark", Color(0.035, 0.035, 0.038), 0.80, 0.0, 0.4], ["steel", Color(0.52, 0.52, 0.51), 0.38, 1.0, 0.4], ["fins", Color(0.60, 0.61, 0.62), 0.42, 1.0, 0.8],
		["copper", Color(0.70, 0.37, 0.22), 0.34, 1.0, 0.3], ["brass", Color(0.70, 0.55, 0.26), 0.36, 1.0, 0.3], ["foam", Color(0.055, 0.055, 0.058), 0.95, 0.0, 0.5], ["tape", Color(0.66, 0.65, 0.61), 0.62, 0.0, 0.6],
		["strap", Color(0.06, 0.06, 0.06), 0.55, 0.0, 0.3], ["weld", Color(0.36, 0.35, 0.34), 0.5, 1.0, 0.5], ["cap", Color(0.12, 0.12, 0.13), 0.5, 0.0, 0.3], ["rubber", Color(0.032, 0.032, 0.033), 0.85, 0.0, 0.5], ["fan", Color(0.10, 0.10, 0.11), 0.42, 0.0, 0.7]]:
		d["ac_" + str(q[0])] = TownProps._p(q[1], q[2], q[3], q[4])
	return d

static func _mesh(root: Node, name_: String, mats: Dictionary) -> Mesh:
	var mi: MeshInstance3D = root.find_child(name_ + "*", true, false) as MeshInstance3D
	var m: Mesh = mi.mesh
	for i: int in m.get_surface_count():
		var k: Material = m.surface_get_material(i)
		var n: String = k.resource_name if k != null else ""
		if mats.has(n):
			m.surface_set_material(i, mats[n])
		else:
			push_warning("кондиционер: нет материала " + n)
	return m

func _build() -> void:
	var t0: int = Time.get_ticks_msec()
	var L: Array = []                 # [место, высота конца трубки над полом или −1]
	for s: Array in spots:
		var b: Node3D = (s[0] as WeakRef).get_ref()
		if b == null or not b.is_inside_tree():
			continue
		for p: Array in PLACES[s[1]]:
			L.append([b.global_transform * Transform3D(Basis(Vector3.UP, float(p[1]) * PI / 2.0), p[0]), p[2]])
	for t: Transform3D in load("res://scripts/world/infrastructure.gd").get("AC"):
		L.append([t, -1.0])
	spots.clear()
	if L.is_empty():
		return
	var root: Node = (load(DIR + "ac_outdoor.glb") as PackedScene).instantiate()
	var mats: Dictionary = _mats()
	var body: Mesh = _mesh(root, "body", mats)
	var fan: Mesh = _mesh(root, "fan", mats)
	root.free()
	_spot_m = ShaderMaterial.new()
	_spot_m.shader = load("res://shaders/wet_spot.gdshader")
	var cells: Dictionary = {}
	all.clear()
	for q: Array in L:
		var t: Transform3D = q[0]
		all.append(t)
		var c: Vector2i = Vector2i(floori(t.origin.x / 24.0), floori(t.origin.z / 24.0))
		if not cells.has(c):
			cells[c] = []
		cells[c].append(q)
	for c: Vector2i in cells:
		_cell(cells[c], body, fan)
	print("кондиционеры: наружных блоков ", all.size(), ", граней в блоке ", body.get_faces().size() / 3 + fan.get_faces().size() / 3, ", ", Time.get_ticks_msec() - t0, " мс")

func _cell(L: Array, body: Mesh, fan: Mesh) -> void:
	var T: Terrain = G.world.terrain
	var n: int = L.size()
	var o: Vector3 = (L[0][0] as Transform3D).origin
	var mm: MultiMesh = MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.mesh = body
	mm.instance_count = n
	var dm: MultiMesh = WaterDrips.empty(n * 2)
	var kk: Kit = Kit.new()
	var ends: Array = []
	for i: int in n:
		var t: Transform3D = L[i][0]
		var lx: Transform3D = Transform3D(t.basis, t.origin - o)
		mm.set_instance_transform(i, lx)
		var gy: float = G.world.ground_at(t.origin.x + t.basis.z.x * 0.15, t.origin.z + t.basis.z.z * 0.15)
		var h: float = t.origin.y - gy
		var low: float = -(h - 0.34) if float(L[i][1]) < 0.0 else -float(L[i][1])
		var e: Vector3 = _pipe(kk, lx, minf(low, -0.55))
		var we: Vector3 = t * e
		var fall: float = maxf(we.y - gy, 0.1) if float(L[i][1]) < 0.0 else 0.35
		for j: int in 2:
			dm.set_instance_transform(i * 2 + j, Transform3D(Basis.IDENTITY, we - o + t.basis.x * (0.004 if j == 0 else -0.003)))
			dm.set_instance_custom_data(i * 2 + j, Color(fall, [0.30, 0.05][j], fposmod(we.x * 0.713 + we.z * 0.391 + j * 0.37, 1.0), 0.0))
		if float(L[i][1]) < 0.0:
			ends.append(Vector3(we.x + t.basis.z.x * 0.05, gy, we.z + t.basis.z.z * 0.05))
		var f: MeshInstance3D = MeshInstance3D.new()
		f.mesh = fan
		f.transform = t * Transform3D(Basis(Vector3.BACK, float(i) * 1.7), FAN)
		f.visibility_range_end = 70.0
		add_child(f)
		_fans.append([f, 13.5 + 1.5 * sin(we.x), 22.0 + 4.0 * fposmod(we.x * 0.37 + we.z * 0.61, 1.0)])
	var g: MultiMeshInstance3D = MultiMeshInstance3D.new()
	g.multimesh = mm
	g.position = o
	g.visibility_range_end = 420.0
	add_child(g)
	var pi_: MeshInstance3D = kk.build(self)
	if pi_ != null:
		pi_.position = o
		pi_.visibility_range_end = 120.0
	var d: MultiMeshInstance3D = MultiMeshInstance3D.new()
	d.name = "drips"
	d.multimesh = dm
	d.position = o
	d.custom_aabb = AABB(Vector3(-30, -8, -30), Vector3(60, 14, 60))
	d.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	d.visibility_range_end = WaterDrips.FAR
	d.set_meta("decal", true)
	add_child(d)
	_drops.append(d)
	if ends.is_empty():
		return
	var sm: MultiMesh = MultiMesh.new()
	sm.transform_format = MultiMesh.TRANSFORM_3D
	var pl: PlaneMesh = PlaneMesh.new()
	pl.size = Vector2(0.95, 0.95)
	pl.material = _spot_m
	sm.mesh = pl
	sm.instance_count = ends.size()
	for i: int in ends.size():
		var p: Vector3 = ends[i]
		var nn: Vector3 = Vector3(G.world.ground_at(p.x - 0.4, p.z) - G.world.ground_at(p.x + 0.4, p.z), 0.8, G.world.ground_at(p.x, p.z - 0.4) - G.world.ground_at(p.x, p.z + 0.4)).normalized()
		var bx: Vector3 = nn.cross(Vector3.BACK).normalized()
		sm.set_instance_transform(i, Transform3D(Basis(bx, nn, bx.cross(nn)), p - o + nn * 0.010))
	var sp: MultiMeshInstance3D = MultiMeshInstance3D.new()
	sp.multimesh = sm
	sp.position = o
	sp.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	sp.visibility_range_end = 60.0
	sp.set_meta("decal", true)
	add_child(sp)

## Слив: гибкая вставка от штуцера поддона, муфта, труба Ø20 по стене на клипсах, внизу отвод от фасада. Возвращает место капли
func _pipe(kk: Kit, X: Transform3D, low: float) -> Vector3:
	var S: Dictionary = Kit.mats()
	var x: float = -0.16
	var z: float = 0.026
	kk._append(S.grey, MachineKit.tube(MachineKit.bend([NIP + Vector3(0, 0.012, 0), NIP + Vector3(0, -0.055, 0), Vector3(x + 0.02, -0.405, z + 0.02), Vector3(x, -0.470, z)], 0.035), 0.0085, 10), X)
	kk._append(S.white, MachineKit.tube([Vector3(x, -0.440, z), Vector3(x, -0.500, z)], 0.0135, 16), X)
	var e: Vector3 = Vector3(x, low, z + 0.095)
	kk._append(S.white, MachineKit.tube(MachineKit.bend([Vector3(x, -0.455, z), Vector3(x, low + 0.085, z), e], 0.045), 0.0100, 14), X)
	var bm: BoxMesh = BoxMesh.new()
	var y: float = -0.62
	while y > low + 0.12:
		bm.size = Vector3(0.030, 0.014, 0.030)
		kk._append(S.white, bm.get_mesh_arrays(), Transform3D(X.basis, X * Vector3(x, y, 0.015)))
		kk._append(S.steel, MachineKit.tube([Vector3(x + 0.0115, y, 0.029), Vector3(x + 0.0115, y, 0.0318)], 0.0035, 8), X)
		y -= 0.80
	return e + Vector3(0, -0.004, 0.006)

func _process(dt: float) -> void:
	var env: EnvironmentCtrl = G.world.env_ctrl
	if env == null:
		return
	var cam: Camera3D = get_viewport().get_camera_3d()
	for f: Array in _fans:
		var n: MeshInstance3D = f[0]
		if env.temp > float(f[2]) and cam != null and n.global_position.distance_squared_to(cam.global_position) < 4900.0:
			n.rotate_object_local(Vector3.BACK, -dt * float(f[1]) * TAU)
	_t += dt
	if _t > 1.0:
		_t = 0.0
		sync()

func sync() -> void:
	var env: EnvironmentCtrl = G.world.env_ctrl
	var hot: float = smoothstep(21.0, 30.0, env.temp)
	var wet: float = clampf(WeatherFront.me.rain / 3.0, 0.0, 1.0) * 0.5 if env.temp > 0.0 else 0.0      # дождь попадает в поддон и уходит туда же
	_run = clampf(maxf(hot * (0.55 + 0.45 * float(env.ground_wet)), wet), 0.0, 1.0)
	for d: MultiMeshInstance3D in _drops:
		d.visible = _run > 0.02
		d.set_instance_shader_parameter("drip_k", _run)
		d.set_instance_shader_parameter("drip_mud", 0.0)
	_spot_m.set_shader_parameter("on", smoothstep(0.02, 0.4, _run))
