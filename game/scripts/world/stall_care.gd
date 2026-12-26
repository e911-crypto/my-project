class_name StallCare
extends Node3D
## Стоянка самосвалов: пятна масла под моторами и редукторами и противооткатные башмаки.
## Капля падает с работавшей машины, пятно растёт со временем стоянки (площадь — по количеству), свежее блестит, старое впитывается в щебень и темнеет.
## Башмаки — литые полиуретановые, пара на канате: самосвал на линии готовности — лежат под передним левым колесом, уехал — у столба своего места. Размер 0,64 × 0,36 × 0,30 м — ОЦЕНКА по изделиям для машин этого класса.
const MAX: int = 24
const MERGE: float = 1.3
const FRONT: Vector3 = Vector3(2.17, 0.0, 2.475)      ## переднее левое колесо от центра машины, м
const R_TYRE: float = 1.32
static var me: StallCare
var oil: Array = []                 ## [x, z, количество 0…1, свежесть 0…1]
var _t: float = 0.0
var _sets: Array[Node3D] = []       ## пара башмаков каждого места

static func start(w: Node) -> void:
	me = StallCare.new()
	me.name = "StallCare"
	w.add_child(me)

func _ready() -> void:
	var r: RandomNumberGenerator = RandomNumberGenerator.new()
	r.seed = 785
	for i: int in 10:      # за прошлые смены: мотор у всех, задний мост — у части
		oil.append([6.0 + 8.0 * i + r.randf_range(-0.5, 0.5), 64.4 + r.randf_range(-0.7, 0.7), r.randf_range(0.25, 0.85), r.randf_range(0.0, 0.5)])
		if r.randf() < 0.45:
			oil.append([6.0 + 8.0 * i + r.randf_range(-0.3, 0.3), 59.5 + r.randf_range(-0.3, 0.3), r.randf_range(0.10, 0.35), r.randf_range(0.0, 0.3)])
	for i: int in 10:
		_sets.append(_pair(i))
	_push()
	_place()

## Два башмака носками к шине и канат между ними; начало — точка касания шины с землёй
func _pair(no: int) -> Node3D:
	var o: Node3D = Node3D.new()
	o.name = "Chocks%d" % no
	var body: StandardMaterial3D = StandardMaterial3D.new()
	body.albedo_color = Color(0.72, 0.50, 0.06).lerp(Color(0.48, 0.40, 0.25), 0.15 + 0.05 * (no * 7 % 9))      # выгорел и запылён, у каждой пары по-своему
	body.roughness = 0.78
	body.metallic_specular = 0.35
	var k: Kit = Kit.new()
	for s: float in [-1.0, 1.0]:
		var pts: PackedVector2Array = PackedVector2Array()
		pts.append(Vector2(0.20 * s, 0.0))
		for j: int in 9:      # рабочая грань по дуге шины, зазор 4 мм
			var z: float = lerpf(0.24, 0.74, j / 8.0)
			pts.append(Vector2(z * s, maxf(0.012, R_TYRE - sqrt(R_TYRE * R_TYRE - z * z) - 0.004)))
		pts.append(Vector2(0.80 * s, 0.232))
		pts.append(Vector2(0.86 * s, 0.075))
		pts.append(Vector2(0.86 * s, 0.0))
		k.profile(body, pts, 0.36, 0.0, 0.010)
		for x: float in [-0.12, 0.0, 0.12]:      # рёбра против скольжения на рабочей грани
			k.box(body, Vector3(0.035, 0.012, 0.34), Vector3(x, 0.105, s * 0.50), Vector3(-s * 0.39, 0, 0))
		k.box(TownProps.mat("white"), Vector3(0.20, 0.050, 0.0015), Vector3(0, 0.150, s * 0.8325), Vector3(-s * 0.365, 0, 0))      # световозвращающая полоса на тыльной грани
		k.cyl(TownProps.mat("zinc"), 0.012, 0.012, 0.030, Vector3(0.195, 0.15, s * 0.72), Vector3(0, 0, PI / 2.0), 12)      # рым под канат
		k.box(TownProps.mat("dark"), Vector3(0.34, 0.010, 0.56), Vector3(0, 0.004, s * 0.55))                             # резиновая подошва
	var rope: Array = []
	for j: int in 25:      # канат лежит на земле с наружной стороны колеса
		var t: float = j / 24.0
		var z: float = lerpf(-0.72, 0.72, t)
		var up: float = 0.15 * maxf(0.0, 1.0 - minf(t, 1.0 - t) * 9.0)
		rope.append(Vector3(0.205 + 0.20 * sin(t * PI) + 0.035 * sin(t * 17.0 + no), 0.012 + up * up / 0.15, z))
	var rm: StandardMaterial3D = StandardMaterial3D.new()
	rm.albedo_color = Color(0.62, 0.16, 0.05)
	rm.roughness = 0.9
	k.tube(rm, rope, 0.007, 7)
	k.build(o)
	add_child(o)
	return o

func _process(dt: float) -> void:
	_t += dt
	if _t < 1.0 or G.world == null or G.paused:
		return
	var h: float = _t * G.speed
	_t = 0.0
	_place()
	var ch: bool = false
	for v: Node3D in G.world.vehicles:
		if not is_instance_valid(v) or not (v is HaulTruck) or not (v as HaulTruck).at_park:
			continue
		var p: Vector3 = v.global_transform * Vector3(0.0, 0.0, 2.4)
		ch = _drip(p, h * 0.9e-5) or ch
	for o: Array in oil:
		o[3] = maxf(0.0, float(o[3]) - h * 1.2e-5)      # впитывается за сутки
	_push()

func _drip(p: Vector3, q: float) -> bool:
	for o: Array in oil:
		if Vector2(p.x - o[0], p.z - o[1]).length() < MERGE:
			o[2] = minf(1.0, float(o[2]) + q * (1.0 - float(o[2])))
			o[3] = minf(1.0, float(o[3]) + q * 4.0)
			return true
	if oil.size() < MAX:
		oil.append([p.x, p.z, 0.02, 1.0])
	return true

func _place() -> void:
	var by: Dictionary = {}
	for v: Node3D in G.world.vehicles:
		if is_instance_valid(v) and v is HaulTruck and (v as HaulTruck).at_park:
			by[clampi(roundi((v.global_position.x - 6.0) / 8.0), 0, 9)] = v
	for i: int in _sets.size():
		var n: Node3D = _sets[i]
		var p: Vector3 = Vector3(6.0 + 8.0 * i + 1.25, 0.0, 74.55)
		var yaw: float = PI / 2.0 + 0.06 * sin(i * 2.1)
		if by.has(i) and (by[i] as Node3D).global_position.distance_to(Vector3(6.0 + 8.0 * i, (by[i] as Node3D).global_position.y, 62.0)) < 4.0:
			var v: Node3D = by[i]
			p = v.global_transform * FRONT
			yaw = v.global_rotation.y
		p.y = G.world.ground_at(p.x, p.z)
		n.transform = Transform3D(Basis(Vector3.UP, yaw), p)

func _push() -> void:
	var a: PackedVector4Array = PackedVector4Array()
	for i: int in MAX:
		a.append(Vector4(oil[i][0], oil[i][1], oil[i][2], oil[i][3]) if i < oil.size() else Vector4(1.0e6, 1.0e6, 0.0, 0.0))
	for m: ShaderMaterial in G.world.roads.road_mats.values():
		m.set_shader_parameter("oil", a)

func state() -> Array:
	return oil.duplicate(true)

func restore(a: Array) -> void:
	oil = a.duplicate(true)
	_push()
