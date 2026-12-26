class_name CabinLight
extends Node3D
## Дневной свет внутри кабин и салонов. Через окна заходит небо и свет от земли, белые стены и потолок отдают его дальше, поэтому днём в салоне светло, хотя солнце
## попадает только пятнами. Светят источники без теней вдоль салона, и только на детали со слоем LAYER; яркость идёт за освещённостью на улице, ночью их нет.
## at(p) — кабина, внутри которой точка: по ней глаз привыкает к полутьме (environment_ctrl.gd), а тополиный пух в салон не залетает.
const LAYER: int = 1 << 9
static var all: Array[CabinLight] = []
var box: AABB                        # объём салона в осях кузова
var gain: float = 1.0
var _om: Array[OmniLight3D] = []
var _t: float = 0.0

static func fit(par: Node3D, b: AABB, n: int, g := 1.0) -> CabinLight:
	var c: CabinLight = CabinLight.new()
	c.name = "CabinLight"
	c.box = b
	c.gain = g
	par.add_child(c)
	var r: float = maxf(maxf(b.size.x, b.size.y), b.size.z / n) * 0.5
	for i: int in n:
		var o: OmniLight3D = OmniLight3D.new()
		o.position = b.position + Vector3(b.size.x * 0.5, b.size.y * 0.66, b.size.z * (0.86 if n < 4 else 0.94) * (i + 0.5) / n)      # не вплотную к торпедо
		o.omni_range = r + 1.6
		o.omni_attenuation = 0.2      # свет из окон ровный: при 0,75 вещи у самой лампы (рация, журнал) были белыми (кадр 165)
		o.light_color = Color(0.97, 0.985, 1.0)
		o.light_specular = 0.0      # ламп в салоне нет: их блики засвечивали хром
		o.light_size = 0.4
		o.shadow_enabled = false
		o.light_cull_mask = LAYER
		o.set_meta("no_shadow", true)
		c.add_child(o)
		c._om.append(o)
	c.visible = false
	real(par)
	return c

## Цвета салона в коде записаны линейными числами (чёрный пластик 0,04, серебро 0,21), а материал ждёт sRGB: пластик выходил в 13 раз
## темнее настоящего, лампы подбирались под него в 10 раз ярче, и вещи с верным цветом (журнал, перчатки, брелок) горели белым (кадры 165, 177).
## Здесь цвет деталей слоя LAYER становится настоящим; материал, общий с наружной деталью, получает двойника.
const PIC: Dictionary = {"seat_a": 2.4, "stud_a": 3.0, "cheq_a": 1.5}      # рисунки ткани и пола тоже темнее настоящих
static func real(par: Node) -> void:
	var outer: Dictionary = {}
	var L: Array[Node] = par.find_children("*", "MeshInstance3D", true, false)
	for g: MeshInstance3D in L:
		if g.mesh != null and not (g.layers & LAYER):
			for i: int in g.mesh.get_surface_count():
				outer[_mat(g, i)] = true
	var twin: Dictionary = {}
	for g: MeshInstance3D in L:
		if g.mesh == null or not (g.layers & LAYER):
			continue
		for i: int in g.mesh.get_surface_count():
			var s: StandardMaterial3D = _mat(g, i) as StandardMaterial3D
			if s == null or s.has_meta("real"):
				continue
			if outer.has(s):
				if not twin.has(s):
					twin[s] = s.duplicate()
				s = twin[s]
				if g.material_override != null:
					g.material_override = s
				else:
					g.set_surface_override_material(i, s)
				if s.has_meta("real"):
					continue
			s.set_meta("real", true)
			if s.albedo_texture == null or s.albedo_texture.resource_path.contains("props/cabin/mat/"):      # карта зерна (CabSkin) — только множитель: без неё в условии чёрный пластик оставался в 13 раз темнее (кадр 167)
				s.albedo_color = s.albedo_color.linear_to_srgb()
			elif PIC.has(s.albedo_texture.resource_path.get_file().get_basename()):
				var f: float = PIC[s.albedo_texture.resource_path.get_file().get_basename()]
				s.albedo_color = Color(f, f, f).linear_to_srgb()

static func _mat(g: MeshInstance3D, i: int) -> Material:      # get_active_material вне дерева не отвечает
	if g.material_override != null:
		return g.material_override
	var m: Material = g.get_surface_override_material(i)
	return m if m != null else g.mesh.surface_get_material(i)

static func mark(n: Node) -> void:      # деталь салона: на неё светит свет из окон
	for g: Node in [n] + n.find_children("*", "GeometryInstance3D", true, false):
		if g is GeometryInstance3D:
			(g as GeometryInstance3D).layers |= LAYER

static func at(p: Vector3) -> CabinLight:
	for c: CabinLight in all:
		if c.box.has_point(c.to_local(p)):
			return c
	return null

static func near(p: Vector3, r: float) -> CabinLight:
	var best: CabinLight = null
	var bd: float = r
	for c: CabinLight in all:
		var d: float = (c.global_transform * c.box.get_center()).distance_to(p)
		if d < bd:
			bd = d
			best = c
	return best

func _enter_tree() -> void:
	if not all.has(self):
		all.append(self)

func _exit_tree() -> void:
	all.erase(self)

func _process(dt: float) -> void:
	_t -= dt
	if _t > 0.0:
		return
	_t = 0.3
	_upd()

## Снимок: мир заморожен, таймер стоит — свет салонов ставится сразу по камере кадра
static func settle() -> void:
	for c: CabinLight in all:
		c._upd()

func _upd() -> void:
	var cam: Camera3D = get_viewport().get_camera_3d()
	var e: float = G.world.env_ctrl.lum_now * gain if G.world != null and G.world.env_ctrl != null else 0.0
	var on: bool = cam != null and e > 0.004 and cam.global_position.distance_to(global_transform * box.get_center()) < 14.0 + box.size.z
	if visible != on:
		visible = on
	if on:
		for o: OmniLight3D in _om:
			o.light_energy = e * 0.115
