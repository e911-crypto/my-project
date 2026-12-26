class_name ShopJob
extends Node3D
## Пост 2 цеха РМУ в работе: у двигателя на стенде разложен инструмент, светит прожектор на треноге, рядом стойка с ноутбуком для диагностики;
## прожектор и ноутбук включены в удлинитель, он — в розетку щитка на колонне. Пост 1 и проезды свободны (решение заказчика 26.12.2026).
## Предметы и трассы — tools/town/pickup/shop_things.py, тени под ними — shop_shade.py. Оси цеха: x, z — как у здания, y = 0 — пол.
const DIR := "res://assets/models/props/shop/"
static var _mt: Dictionary = {}
var _src: Dictionary = {}

var _set: String = "shop"

## Набор «units» — настоящие узлы самосвала: двигатель SAA12V140E-3 на стенде, цилиндр подъёма кузова, стойка подвески, стеллаж с головками, поршнями
## и турбокомпрессором, инструментальные тележки (сценарии shop_eng.py, shop_un.py, shop_units.py; источник — полная модель самосвала)
## kit — набор предметов: <kit>.glb, места <kit>.json, тени на полу <kit>_shade.png
static func build(par: Node3D, floor_at: Vector3, kit: String = "shop") -> void:
	if not ResourceLoader.exists(DIR + kit + ".glb") or not FileAccess.file_exists(DIR + kit + ".json"):
		return
	var j: Node3D = new()
	j.name = "Job_" + kit
	j.set("_set", kit)
	j.position = floor_at
	par.add_child(j)
	j.call("_make", JSON.parse_string(FileAccess.get_file_as_string(DIR + kit + ".json")))

func _make(d: Dictionary) -> void:
	var r: Node = (load(DIR + _set + ".glb") as PackedScene).instantiate()
	for q: MeshInstance3D in r.find_children("*", "MeshInstance3D", true, false):
		_src[str(q.name)] = q.mesh
		for i: int in q.mesh.get_surface_count():
			q.mesh.surface_set_material(i, mat(q.mesh.surface_get_material(i).resource_name))
	r.free()
	for a: Array in d.items:
		_item(a[0], Transform3D(Basis(Vector3.UP, deg_to_rad(a[4])), Vector3(a[1], a[2], a[3])))
	if _src.has("fix"):
		_item("fix", Transform3D.IDENTITY)
	_shade(d)
	_lamp(d)

func _item(k: String, x: Transform3D) -> void:
	if not _src.has(k):
		push_warning("ShopJob: нет предмета " + k)
		return
	var mi: MeshInstance3D = MeshInstance3D.new()
	mi.name = "shop_" + k
	mi.mesh = _src[k]
	mi.transform = x
	mi.visibility_range_end = 60.0 if k in ["lamp", "reel", "fix", "bucket", "cart", "engst", "hoist", "strut", "rack", "trolr", "trolb"] else 32.0
	if k == "saw":
		mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(mi, true)

## Тени под предметами на полу с запечённым светом: карта посчитана для светильников цеха
func _shade(d: Dictionary) -> void:
	if not d.has("shade") or not ResourceLoader.exists(DIR + _set + "_shade.png"):
		return
	var s: Array = d.shade      # x0, x1, z0, z1
	var p: PlaneMesh = PlaneMesh.new()
	p.size = Vector2(s[1] - s[0], s[3] - s[2])
	var m: StandardMaterial3D = StandardMaterial3D.new()
	m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	m.albedo_texture = load(DIR + _set + "_shade.png")
	m.texture_filter = BaseMaterial3D.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS_ANISOTROPIC
	m.texture_repeat = false
	p.material = m
	var mi: MeshInstance3D = MeshInstance3D.new()
	mi.name = "shop_shade"
	mi.mesh = p
	mi.position = Vector3((s[0] + s[1]) * 0.5, 0.0096, (s[2] + s[3]) * 0.5)
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	mi.visibility_range_end = 60.0
	mi.set_meta("rt", false)
	add_child(mi)

## Свет прожектора на ступицу
func _lamp(d: Dictionary) -> void:
	for a: Array in d.items:
		if a[0] != "lamp":
			continue
		var x: Transform3D = Transform3D(Basis(Vector3.UP, deg_to_rad(a[4])), Vector3(a[1], a[2], a[3]))
		var l: SpotLight3D = SpotLight3D.new()
		l.name = "shop_spot"
		l.transform = x * Transform3D(Basis(Vector3.UP, PI) * Basis(Vector3.RIGHT, -deg_to_rad(28.0)), Vector3(0, 1.545, 0.06))
		l.spot_range = 5.0
		l.spot_angle = 52.0
		l.spot_attenuation = 1.0
		l.light_energy = 1.6
		l.light_color = Color(0.93, 0.97, 1.0)
		l.shadow_enabled = false
		l.set_meta("no_shadow", true)
		add_child(l)

static func mat(n: String) -> Material:
	if _mt.has(n):
		return _mt[n]
	var m: Material
	match n:
		"yel":
			m = CarLook.metal(Color(0.62, 0.36, 0.018), 0.42, 0.45)
		"steel":
			m = CarLook.metal(Color(0.42, 0.43, 0.44), 0.34, 0.25)
		"chrome":
			m = CarLook.metal(Color(0.70, 0.71, 0.72), 0.14, 0.12)
		"eng":
			m = CarLook.metal(Color(0.052, 0.056, 0.053), 0.50, 0.22)
		"frm":
			m = CarLook.metal(Color(0.024, 0.024, 0.025), 0.46, 0.30)
		"zinc":
			m = CarLook.metal(Color(0.50, 0.50, 0.475), 0.40, 0.15)
		"bronze":
			m = CarLook.metal(Color(0.56, 0.38, 0.17), 0.38, 0.12)
		"alu":
			m = CarLook.metal(Color(0.56, 0.57, 0.58), 0.36, 0.10)
		"exh":
			m = _p(Color(0.150, 0.082, 0.052), 0.88)
		"blackg":
			m = _p(Color(0.012, 0.012, 0.013), 0.16)
		"poly":
			m = _p(Color(0.034, 0.034, 0.036), 0.62)
		"bin":
			m = _p(Color(0.016, 0.085, 0.30), 0.42)
		"galv":
			m = CarLook.metal(Color(0.46, 0.48, 0.49), 0.46, 0.45)
		"rubber":
			m = _p(Color(0.026, 0.026, 0.028), 0.82)
		"red":
			m = _p(Color(0.36, 0.018, 0.014), 0.42)
		"blue":
			m = _p(Color(0.012, 0.075, 0.32), 0.45)
		"bluep":
			m = CarLook.metal(Color(0.030, 0.105, 0.29), 0.42, 0.25)
		"wood":
			m = _p(Color(0.60, 0.42, 0.25), 0.72, "oak_veneer_01", 3.0, true)
		"black":
			m = _p(Color(0.022, 0.022, 0.024), 0.55)
		"grey":
			m = _p(Color(0.24, 0.25, 0.26), 0.52)
		"cordo":
			m = _p(Color(0.62, 0.135, 0.012), 0.48)
		"cordr":
			m = _p(Color(0.020, 0.020, 0.021), 0.55)
		"hose":
			m = _p(Color(0.018, 0.060, 0.215), 0.40)
		"white", "label":
			m = _p(Color(0.62, 0.61, 0.57), 0.55)
		"card":
			m = _p(Color(0.36, 0.235, 0.125), 0.92)
		"rust":
			m = _p(Color(0.115, 0.055, 0.030), 0.88)
		"rag":
			m = _cloth(Color(0.34, 0.31, 0.26))
		"ragd":
			m = _cloth(Color(0.045, 0.070, 0.13))
		"saw":
			m = _p(Color(0.50, 0.33, 0.16), 0.95)
			(m as StandardMaterial3D).cull_mode = BaseMaterial3D.CULL_DISABLED
		"oil":
			m = _p(Color(0.010, 0.007, 0.004), 0.05)
		"bristle":
			m = _p(Color(0.045, 0.045, 0.050), 0.85)
		"clear":
			var g: StandardMaterial3D = _p(Color(0.75, 0.80, 0.82, 0.35), 0.10)
			g.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
			m = g
		"screen":
			var sc: StandardMaterial3D = _p(Color(0.02, 0.05, 0.09), 0.15)
			sc.emission_enabled = true
			sc.emission = Color(0.05, 0.16, 0.30)
			sc.emission_energy_multiplier = 1.0
			m = sc
		"lens":
			var e: StandardMaterial3D = _p(Color(0.85, 0.88, 0.90), 0.25)
			e.emission_enabled = true
			e.emission = Color(0.93, 0.97, 1.0)
			e.emission_energy_multiplier = 3.0
			m = e
		_:
			m = _p(Color(0.20, 0.20, 0.21), 0.6)
	_mt[n] = m
	return m

static func _p(c: Color, rough: float, id: String = "", scale: float = 1.0, alb: bool = false) -> StandardMaterial3D:
	var m: StandardMaterial3D = StandardMaterial3D.new()
	m.albedo_color = Color(c.linear_to_srgb(), c.a)      # цвета заданы как отражение материала
	m.roughness = rough
	if id != "":
		PBR.dress(m, id, scale, alb, 1.0, true)
	return m

static func _cloth(c: Color) -> StandardMaterial3D:
	var m: StandardMaterial3D = _p(c, 0.95, "denim_fabric", 7.0)
	m.cull_mode = BaseMaterial3D.CULL_DISABLED
	return m
