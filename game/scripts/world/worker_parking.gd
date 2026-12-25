class_name WorkerParking
extends SiteProps
## Парковка личного легкового транспорта работников — за КПП, у выезда с площадки (вне охраняемой зоны):
## два ряда мест с разметкой, проезд, освещение, указатели, ограждение; на местах — машины работников (зимой под снегом).

const X0 := 368.0
const X1 := 410.0
const ZA := 150.0      # ряд А (носом к проезду, на юг... по оси z+)
const ZB := 165.0      # ряд Б
const STALL := 2.7
var rng := RandomNumberGenerator.new()
const COLORS := [Color(0.85, 0.86, 0.88), Color(0.1, 0.1, 0.11), Color(0.55, 0.57, 0.6), Color(0.6, 0.08, 0.08), Color(0.12, 0.22, 0.45),
	Color(0.9, 0.9, 0.92), Color(0.32, 0.33, 0.35), Color(0.75, 0.62, 0.42), Color(0.15, 0.35, 0.2)]

func decorate() -> void:
	M = Kit.mats(); k = Kit.new(); rng.seed = 345; var tg: TownGround = G.world.roads.town; var tp := TownProps.ensure()
	var n := int((X1 - X0) / STALL); var bag := []
	for row: Array in [[ZA, 0.0], [ZB, PI]]:
		var z: float = row[0]; var rot: float = row[1]; var sg := 1.0 if rot == 0.0 else -1.0
		for i in n + 1: tg.line(Vector2(X0 + i * STALL, z - 2.5), Vector2(X0 + i * STALL, z + 2.5), 0.10)
		tg.line(Vector2(X0, z - sg * 2.5), Vector2(X0 + n * STALL, z - sg * 2.5), 0.10)
		for i in n + 1: tg.line(Vector2(X0 + i * STALL - 0.32, z + sg * 2.46), Vector2(X0 + i * STALL + 0.32, z + sg * 2.46), 0.10)      # поперечина на открытом конце — как размечают стоянки
		for i in n:
			var x := X0 + STALL * 0.5 + i * STALL; tp.add("wheel_stop", x, z - sg * 2.05, 0.0, 0.0, tg.road_y(x, z) - _y(x, z))
			if rng.randf() < 0.74:
				if bag.is_empty(): bag = CARS.keys(); _shuffle(bag)
				_car(x + rng.randf_range(-0.12, 0.12), z + rng.randf_range(-0.18, 0.18), rot + (PI if rng.randf() < 0.55 else 0.0) + rng.randf_range(-0.018, 0.018), bag.pop_back())
	for x: float in [X0 + 6.0, (X0 + X1) * 0.5, X1 - 5.0]: lamp(x, 145.0, 0.0); lamp(x + 2.0, 168.7, PI)
	banner(364.6, 148.4, -PI / 2.0, 3.4, 1.1, "parkovka"); rsign(366.8, 144.4, PI / 2.0, "park", "Для работников")
	for x: float in [372.0, 398.0]: bin(x, 146.3)
	tp.fence([Vector2(366.6, 170.6), Vector2(412.4, 170.6), Vector2(412.4, 142.0)]); k.build(self)
func _shuffle(a: Array) -> void: for i in range(a.size() - 1, 0, -1): var j := rng.randi_range(0, i); var t = a[i]; a[i] = a[j]; a[j] = t

## Модели машин работников и материал кузова, который можно перекрасить ("" — окраска в текстуре)
const CARS := {"damas": "material_3", "nexia": "", "cruze": "material_0", "malibu": "malibupaint", "logan": "", "duster": "varnish", "tucson": "varnish", "sportage": "ethihad_gold", "cx5": "Main", "passat": "paint", "niva": "", "vaz2106": "Steel"}
const PAINT := [Color(0.80, 0.80, 0.79), Color(0.80, 0.80, 0.79), Color(0.50, 0.495, 0.485), Color(0.035, 0.036, 0.040), Color(0.21, 0.215, 0.225), Color(0.030, 0.060, 0.16), Color(0.30, 0.020, 0.022), Color(0.36, 0.31, 0.24)]
static var _pm := {}
var _cb: Array = []      # цвета раздаются мешком: два одинаковых подряд не выпадают
var cars: Array = []
static var _ct := {}      # модель → точки касания четырёх колёс (самые нижние точки по четвертям), м
static func contacts(nd: Node3D, kind: String) -> Array:
	if _ct.has(kind): return _ct[kind]
	var P := PackedVector3Array(); for mi: MeshInstance3D in nd.find_children("*", "MeshInstance3D", true, false):
		var xf := Transform3D.IDENTITY; var n: Node = mi; while n != nd: xf = (n as Node3D).transform * xf; n = n.get_parent()
		for i in mi.mesh.get_surface_count(): P.append_array(xf * (mi.mesh.surface_get_arrays(i)[Mesh.ARRAY_VERTEX] as PackedVector3Array))
	var lo := Vector3(INF, INF, INF); var hi := -lo; for p in P: lo = lo.min(p); hi = hi.max(p)
	var c := (lo + hi) * 0.5; var y := [INF, INF, INF, INF]; for p in P: var k := (1 if p.x > c.x else 0) + (2 if p.z > c.z else 0); if absf(p.x - c.x) > (hi.x - lo.x) * 0.22 and p.y < y[k]: y[k] = p.y
	var s := [Vector3.ZERO, Vector3.ZERO, Vector3.ZERO, Vector3.ZERO]; var m := [0, 0, 0, 0]      # пятно — среднее по точкам в 12 мм от низа
	for p in P: var k := (1 if p.x > c.x else 0) + (2 if p.z > c.z else 0); if absf(p.x - c.x) > (hi.x - lo.x) * 0.22 and p.y < y[k] + 0.012: s[k] += p; m[k] += 1
	var o := []; for k in 4: o.append(Vector3(s[k].x / m[k], y[k], s[k].z / m[k]))
	_ct[kind] = o; return o
static func _plane(q: Array) -> Array:      # плоскость по четырём точкам: центр и нормаль вверх
	var c: Vector3 = (q[0] + q[1] + q[2] + q[3]) * 0.25; var a: Vector3 = (q[1] + q[3] - q[0] - q[2]); var b: Vector3 = (q[2] + q[3] - q[0] - q[1]); return [c, b.cross(a).normalized() if b.cross(a).y > 0.0 else a.cross(b).normalized()]
## Машина стоит на четырёх колёсах: плоскость пятен касания совмещается с плоскостью асфальта под ними; шина промята на 8 мм
func _stand(nd: Node3D, kind: String, x: float, z: float, rot: float) -> Transform3D:
	var ct := contacts(nd, kind); var pl := _plane(ct); var yaw := Basis(Vector3.UP, rot); var flat := Quaternion(pl[1], Vector3.UP); var g := []
	for p: Vector3 in ct: var w: Vector3 = yaw * (Basis(flat) * (p - pl[0])); var gx := x + w.x; var gz := z + w.z; g.append(Vector3(gx, G.world.roads.town.road_y(gx, gz), gz))
	var gp := _plane(g); var B := Basis(Quaternion(Vector3.UP, gp[1])) * yaw * Basis(flat); var o: Vector3 = gp[0] - B * (pl[0] as Vector3) - Vector3(0, 0.008, 0); return Transform3D(B, o)
func _car(x: float, z: float, rot: float, kind: String) -> void:
	if CarLook.maps == null and G.world != null and G.world.terrain != null: CarLook.maps = G.world.terrain.maps
	var nd: Node3D = (load("res://assets/models/cars/%s.glb" % kind) as PackedScene).instantiate(); add_child(nd); nd.transform = _stand(nd, kind, x, z, rot)
	if _cb.is_empty(): _cb = range(PAINT.size()); _shuffle(_cb)
	var c: int = _cb.pop_back(); cars.append([kind, nd]); if kind == "vaz2106": c = [0, 6, 5, 7][rng.randi() % 4]
	CarLook.plates(nd, kind); CarLook.extras(nd, kind)
	for mi: MeshInstance3D in nd.find_children("*", "MeshInstance3D", true, false):
		mi.visibility_range_end = 260.0; if mi.has_meta("plate"): continue
		for i in mi.mesh.get_surface_count():
			var m: Material = mi.mesh.surface_get_material(i); if m == null: continue
			var id := kind + str(m.get_instance_id()) + (str(c) if m.resource_name == CARS[kind] else ""); if not _pm.has(id): _pm[id] = CarLook.mat(m, m.resource_name == CARS[kind], PAINT[c], kind)
			mi.set_surface_override_material(i, _pm[id])
