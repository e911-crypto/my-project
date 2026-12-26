class_name CabinThings
extends Node3D
## Вещи водителя в кабине (идеи 480, 487, 488, 490): рабочие перчатки, журнал приёма-сдачи смены с ручкой на шнурке,
## рация с тангентой на витом шнуре, стакан с крышкой. Модели — tools/town/pickup/cabin_things.py, glove.py; наклейки — cabin_tex.py.
const DIR := "res://assets/models/props/cabin/"
const PEN_ROLL := 117.0      # поворот ручки, при котором зажим касается обложки, °
static var _src: Dictionary = {}
static var _hull: ConvexPolygonShape3D
var _kind: String = ""
var _lcd: StandardMaterial3D
var _veh: Node
var _t: float = 0.0
var _fan: Node3D            # крыльчатка: крутится в жару и при запотевании стёкол, разгоняется и останавливается постепенно
var _fan_w: float = 0.0     # обороты, рад/с

## list: вид → [точка на опоре, поворот°, наклон опоры назад°]; рация стоит на скобе, остальное лежит низом на точке
static func fit(veh: Node, par: Node3D, list: Dictionary) -> void:
	if not ResourceLoader.exists(DIR + "cabin.glb"):
		return
	var c: CabinThings = CabinThings.new()
	c.name = "CabinThings"
	c._veh = veh
	c._kind = str(veh.get("kind"))
	par.add_child(c)
	for k: String in list:
		c._put_thing(k, list[k])

func _put_thing(k: String, a: Array) -> void:
	if _src.is_empty():
		var r: Node = (load(DIR + "cabin.glb") as PackedScene).instantiate()
		for q: MeshInstance3D in r.find_children("*", "MeshInstance3D", true, false):
			_src[str(q.name)] = q.mesh
			for i: int in q.mesh.get_surface_count():
				q.mesh.surface_set_material(i, _mat(q.mesh.surface_get_material(i).resource_name))
		r.free()
	var n: Node3D = Node3D.new()
	n.name = k
	n.position = a[0]
	n.basis = Basis(Vector3.RIGHT, deg_to_rad(a[2])) * Basis(Vector3.UP, deg_to_rad(a[1]))
	add_child(n)
	var up: float = 0.0597 if k == "radio" else 0.0
	var mi: MeshInstance3D = _mesh(n, k, Vector3(0, up, 0))
	var mo: CabMotion = CabMotion.of(get_parent() as Node3D)
	if k == "gloves":
		if _hull == null:
			_hull = ConvexPolygonShape3D.new()
			var P: PackedVector3Array = PackedVector3Array()
			for p: Vector3 in ((_src["gloves"] as Mesh).create_convex_shape(true, true) as ConvexPolygonShape3D).points:
				P.append(p * CabPhys.K)
			_hull.points = P
		CabPhys.of(get_parent() as Node3D, _kind).put(n, 0.085, 0.72, [[_hull, Transform3D.IDENTITY]], 2.0)
	elif k == "cup":
		mo.add(LooseItem.make(n, [mi], "cup", 0.0, Vector4.ZERO))
	elif k == "journal":
		_sticker(n, "journal", Vector3(0.006, 0.0175, -0.030), Vector3.RIGHT, Vector3.FORWARD, 0.094, 0.0671, false)
		_journal(n)
	elif k == "fan":
		_fan = _mesh(n, "fan_rot", Vector3(0.0, 0.128, 0.0))
	elif k == "radio":
		_sticker(n, "radio", Vector3(0.004, up - 0.022, -0.0102), Vector3.LEFT, Vector3.UP, 0.060, 0.0155, true)
		var mic: MeshInstance3D = _mesh(n, "mic", Vector3(0, up, 0))
		var sm: ShaderMaterial = ShaderMaterial.new()
		sm.shader = load("res://shaders/coil_cord.gdshader")
		for i: int in mic.mesh.get_surface_count():
			if mic.mesh.surface_get_material(i).resource_name == "cordb":
				mic.set_surface_override_material(i, sm)
		n.remove_child(mic)
		var at: Vector3 = mic.position
		mic.position = Vector3.ZERO
		RadioCord.make(get_parent() as Node3D, n, at, mic, sm)

## Журнал и ручка — свободные тела (CabPhys). Ручка лежит на обложке, упёршись зажимом; шнурок от неё — к корешку
func _journal(n: Node3D) -> void:
	var ph: CabPhys = CabPhys.of(get_parent() as Node3D, _kind)
	var b: BoxShape3D = BoxShape3D.new()
	b.size = Vector3(0.152, 0.0174, 0.212) * CabPhys.K
	ph.put(n, 0.31, 0.46, [[b, Transform3D(Basis.IDENTITY, Vector3(0, 0.0087, 0))]])
	if not _src.has("pen"):
		return
	var pen: Node3D = Node3D.new()
	pen.name = "pen"
	var z: Vector3 = Vector3(0.074, 0.0, 0.024).normalized()      # пишущий конец
	var q: Basis = Basis(Vector3.UP.cross(z), Vector3.UP, z).rotated(z, deg_to_rad(PEN_ROLL))
	pen.transform = n.transform * Transform3D(q, Vector3(-0.012, 0.0174 + 0.0043, 0.062))
	add_child(pen)
	_mesh(pen, "pen", Vector3.ZERO)
	var c: CapsuleShape3D = CapsuleShape3D.new()
	c.radius = 0.0042 * CabPhys.K
	c.height = 0.1535 * CabPhys.K
	var cl: BoxShape3D = BoxShape3D.new()
	cl.size = Vector3(0.0034, 0.0030, 0.039) * CabPhys.K
	ph.put(pen, 0.011, 0.34, [[c, Transform3D(Basis(Vector3.RIGHT, PI / 2.0), Vector3(0, 0, 0.0068))], [cl, Transform3D(Basis.IDENTITY, Vector3(0, 0.0046, -0.0478))]], 1.2)
	add_child(ph.tie(n, Vector3(-0.0824, 0.0085, -0.094), pen, Vector3(0, 0, -0.0734), 0.235))

func _mesh(par: Node3D, k: String, at: Vector3) -> MeshInstance3D:
	var mi: MeshInstance3D = MeshInstance3D.new()
	mi.name = "thing_" + k
	mi.mesh = _src[k]
	mi.position = at
	mi.visibility_range_end = 20.0
	par.add_child(mi)
	CabinLight.mark(mi)
	return mi

## Наклейка: p — середина, u — вправо, v — вверх рисунка
func _sticker(par: Node3D, img: String, p: Vector3, u: Vector3, v: Vector3, w: float, h: float, glow: bool) -> void:
	var st: SurfaceTool = SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	for q: Vector2 in [Vector2(0, 0), Vector2(1, 0), Vector2(1, 1), Vector2(0, 0), Vector2(1, 1), Vector2(0, 1)]:
		st.set_uv(q)
		st.set_normal(u.cross(v))
		st.add_vertex(p + u * (q.x - 0.5) * w + v * (0.5 - q.y) * h)
	var m: StandardMaterial3D = StandardMaterial3D.new()
	m.albedo_texture = load(DIR + img + ".png")
	m.albedo_color = Color(0.62, 0.62, 0.60)
	m.set_meta("real", true)
	m.roughness = 0.75
	if glow:
		m.albedo_color = Color(0.20, 0.20, 0.20)
		m.roughness = 0.18
		m.emission_enabled = true
		m.emission_texture = m.albedo_texture
		m.emission_energy_multiplier = 0.0
		_lcd = m
	var mi: MeshInstance3D = MeshInstance3D.new()
	mi.name = "thing_" + img + "_l"
	mi.mesh = st.commit()
	mi.material_override = m
	mi.visibility_range_end = 20.0
	mi.set_meta("decal", true)
	par.add_child(mi)
	CabinLight.mark(mi)

func _process(dt: float) -> void:      # экран рации горит при включённой машине
	_t -= dt if G.fixed_dt <= 0.0 else 1.0
	if _fan != null:
		var on: bool = _veh.get("engine_on") == true and G.world != null and G.world.env_ctrl != null and (G.world.env_ctrl.temp > 22.0 or G.world.env_ctrl.weather == "rain")
		_fan_w = lerpf(_fan_w, 210.0 if on else 0.0, 1.0 - exp(-dt / (0.9 if on else 2.6)))
		if _fan_w > 0.05:
			_fan.rotate_object_local(Vector3.BACK, fposmod(_fan_w * dt, TAU))
	if _lcd == null or _t > 0.0:
		return
	_t = 0.5
	_lcd.emission_energy_multiplier = 0.9 if _veh.get("engine_on") == true else 0.0

static func _mat(nm: String) -> Material:
	var T: Dictionary = {"latex": [Color(0.030, 0.085, 0.215), 0.58, 0.0], "knit": [Color(0.47, 0.45, 0.40), 0.95, 0.0], "cover": [Color(0.022, 0.036, 0.095), 0.50, 0.0],
		"paper": [Color(0.62, 0.59, 0.50), 0.92, 0.0], "label": [Color(0.62, 0.59, 0.50), 0.85, 0.0], "pen": [Color(0.015, 0.045, 0.24), 0.28, 0.0], "steel": [Color(0.46, 0.46, 0.45), 0.32, 0.0],
		"cord": [Color(0.40, 0.37, 0.30), 0.9, 0.0], "case": [Color(0.020, 0.020, 0.022), 0.50, 0.0], "face": [Color(0.027, 0.027, 0.030), 0.42, 0.0], "lcd": [Color(0.010, 0.010, 0.011), 0.12, 0.0],
		"knob": [Color(0.016, 0.016, 0.018), 0.45, 0.0], "mark": [Color(0.6, 0.6, 0.6), 0.6, 0.0], "key": [Color(0.050, 0.050, 0.055), 0.5, 0.0], "cordb": [Color(0.018, 0.018, 0.019), 0.52, 0.0],
		"bracket": [Color(0.055, 0.055, 0.058), 0.45, 0.0], "slot": [Color(0.004, 0.004, 0.004), 0.9, 0.0], "cup": [Color(0.66, 0.64, 0.60), 0.72, 0.0], "sleeve": [Color(0.215, 0.130, 0.068), 0.88, 0.0],
		"lid": [Color(0.024, 0.022, 0.021), 0.34, 0.0], "smoke": [Color(0.060, 0.062, 0.068), 0.36, 0.0]}
	var a: Array = T.get(nm, [Color(0.2, 0.2, 0.2), 0.6, 0.0])
	var m: StandardMaterial3D = StandardMaterial3D.new()
	m.resource_name = nm
	m.set_meta("real", true)      # числа уже переведены (CabinLight.real)
	m.albedo_color = (a[0] as Color).linear_to_srgb()
	m.roughness = a[1]
	m.metallic = a[2]
	var nt: String = {"latex": "leat_n", "knit": "cloth_n", "sleeve": "cloth_n", "cover": "leat_n"}.get(nm, "")
	if nt != "":
		m.normal_enabled = true
		m.normal_texture = load("res://assets/models/l200n/" + nt + ".png")
		m.normal_scale = 0.8 if nm == "knit" else 0.45
		m.uv1_triplanar = true
		m.uv1_scale = Vector3.ONE * (28.0 if nm == "knit" else 16.0)
	return m
