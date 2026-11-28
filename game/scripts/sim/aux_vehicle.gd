class_name AuxVehicle
extends StaticBody3D
## Вспомогательная техника (бульдозер SD32, погрузчик ZL50GN, УРАЛ ПРМ с КМУ, УАЗ Фермер, автогрейдер СДМ-25):
## сборка модели из узлов Blender (шарниры и точки крепления цилиндров — по построению моделей),
## постановка на стоянку РМУ. Рабочие сценарии подключаются поэтапно.

var number := ""
var model_name := ""
var kind := ""
var kind_name := ""
var status := "idle"
var status_text := "На стоянке"
var fault = null
var engine_hours := 0.0
var fuel := 100.0
var fuel_cap := 100.0
var health := {"engine": 1.0}
var service := false
var at_service := false
var cyls: Array = []
var parts := {}
var dims := Vector3(3.0, 3.4, 8.0)
var priority := 2
var parked := true
var blocker = null

func speed() -> float: return 0.0

static func _glb(dir: String, f: String) -> MeshInstance3D:
	var p := "res://assets/models/%s/%s" % [dir, f]
	return GlbModel.load_merged(p) if ResourceLoader.exists(p) else null

func _part(name: String, dir: String, f: String, pos: Vector3, parent: Node3D = null) -> Node3D:
	var n := Node3D.new(); n.name = name; n.position = pos
	(parent if parent else self).add_child(n)
	var m := _glb(dir, f)
	if m: n.add_child(m)
	parts[name] = n
	return n

func _wheel(dir: String, f: String, x: float, y: float, z: float, flip = null) -> void:
	var n := _part("wheel_%s_%s" % [x, z], dir, f, Vector3(x, y, z))
	if (x < 0.0 if flip == null else flip): n.rotation.y = PI   # наружная сторона колеса — наружу

func _col(size: Vector3, pos: Vector3) -> void:
	var c := CollisionShape3D.new(); var b := BoxShape3D.new(); b.size = size; c.shape = b; c.position = pos; add_child(c)

static func create(s: Dictionary) -> AuxVehicle:
	var v := AuxVehicle.new()
	v.number = s.number; v.model_name = s.model; v.kind = s.kind; v.kind_name = s.get("name", s.kind)
	v.fuel_cap = s.get("fuel_cap", 100.0); v.fuel = v.fuel_cap * 0.8
	match s.kind:
		"dozer":
			v._part("body", "sd32", "sd32_body.glb", Vector3.ZERO)
			var bl := v._part("blade", "sd32", "sd32_blade.glb", Vector3(0, 0.62, -0.55))
			var rp := v._part("ripper", "sd32", "sd32_ripper.glb", Vector3(0, 0.62, -2.98))
			for sx in [-1.0, 1.0]:
				v.cyls.append(HydCyl.new(v, Vector3(sx * 1.15, 2.05, 1.15), bl, Vector3(sx * 1.15, 0.60, 3.67), 0.12))
				v.cyls.append(HydCyl.new(v, Vector3(sx * 0.48, 1.62, -2.86), rp, Vector3(sx * 0.48, 0.56, -0.80), 0.11))
			v._col(Vector3(3.0, 3.4, 6.5), Vector3(0, 1.7, 0.3))
		"loader":
			v._part("rear", "zl50", "zl50_rear.glb", Vector3.ZERO)
			var fr := v._part("front", "zl50", "zl50_front.glb", Vector3(0, 1.05, 0))
			v._part("boom", "zl50", "zl50_boom.glb", Vector3(0, 2.10, 0.95))
			v._part("rocker", "zl50", "zl50_rocker.glb", Vector3(0, 2.12, 2.15))
			v._part("link", "zl50", "zl50_link.glb", Vector3(0, 1.30, 2.48))
			v._part("bucket", "zl50", "zl50_bucket.glb", Vector3(0, 0.60, 3.35))
			for x in [-1.125, 1.125]:
				for z in [-1.65, 1.65]: v._wheel("zl50", "zl50_wheel.glb", x, 0.79, z)
			for sx in [-1.0, 1.0]:
				v.cyls.append(HydCyl.new(v, Vector3(sx * 0.56, 1.15, 0.55), v, Vector3(sx * 0.56, 1.66, 1.75), 0.1))
				v.cyls.append(HydCyl.new(v, Vector3(sx * 0.62, 1.20, -0.80), v, Vector3(sx * 0.56, 1.20, 0.45), 0.06))
			v.cyls.append(HydCyl.new(v, Vector3(0, 2.30, 0.62), v, Vector3(0, 2.82, 1.88), 0.1))
			v._col(Vector3(3.0, 3.4, 8.0), Vector3(0, 1.7, 0.4))
		"ural_prm":
			v._part("body", "ural", "ural_body.glb", Vector3.ZERO)
			var col := v._part("crane_column", "ural", "ural_crane_column.glb", Vector3(0, 1.78, -3.50))
			v._part("crane_boom", "ural", "ural_crane_boom.glb", Vector3(0, 0.67, 0.08), col)
			for x in [-1.0, 1.0]:
				for z in [2.28, -1.245, -2.645]: v._wheel("ural", "ural_wheel.glb", x, 0.60, z)
			v._col(Vector3(2.5, 3.3, 7.7), Vector3(0, 1.7, -0.2))
		"uaz":
			v._part("body", "uaz", "uaz_body.glb", Vector3.ZERO)
			for x in [-0.72, 0.72]:
				for z in [1.60, -0.95]: v._wheel("uaz", "uaz_wheel.glb", x, 0.36, z)
			v._col(Vector3(1.96, 2.0, 5.1), Vector3(0, 1.05, 0))
		"kamaz_bus":
			v._part("body", "kamaz_bus", "kamaz_bus_body.glb", Vector3.ZERO)
			v._part("door", "kamaz_bus", "kamaz_bus_door.glb", Vector3(-1.25, 1.45, 1.695))
			for x in [-1.005, 1.005]:
				for z in [2.90, -0.79, -2.11]: v._wheel("kamaz_bus", "kamaz_bus_wheel.glb", x, 0.61, z)
			v._col(Vector3(2.5, 3.4, 8.5), Vector3(0, 1.7, 0))
		"paz":
			v._part("body", "paz", "paz_body.glb", Vector3.ZERO)
			v._part("door_front", "paz", "paz_door_front.glb", Vector3(-1.25, 0.40, 3.115))
			v._part("door_rear", "paz", "paz_door_rear.glb", Vector3(-1.25, 0.40, -2.355))
			for x in [-0.97, 0.97]: v._wheel("paz", "paz_wheel.glb", x, 0.405, 1.85)
			for x in [-0.985, 0.985]: v._wheel("paz", "paz_wheel.glb", x, 0.405, -1.75)
			v._wheel("paz", "paz_wheel.glb", 0.705, 0.405, -1.75, true); v._wheel("paz", "paz_wheel.glb", -0.705, 0.405, -1.75, false)
			v._col(Vector3(2.5, 2.9, 7.0), Vector3(0, 1.45, 0))
		"hilux", "l200", "patriot":
			var k: String = s.kind
			var W: Array = {"hilux": [0.772, 0.388, 1.5425, -1.5425], "l200": [0.76, 0.3745, 1.5, -1.5], "patriot": [0.80, 0.3745, 1.38, -1.38]}[k]
			var D: Array = {"hilux": [[0.927, 0.918, 1.035], [-0.927, 0.918, 1.035], [0.927, 0.925, -0.015], [-0.927, 0.925, -0.015], [0, 1.301, 1.29], [0, 0.665, -2.775]],
				"l200": [[0.907, 0.897, 0.995], [-0.907, 0.897, 0.995], [0.907, 0.897, -0.025], [-0.907, 0.897, -0.025], [0, 1.275, 1.25], [0, 0.66, -2.805]],
				"patriot": [[0.90, 0.945, 0.785], [-0.90, 0.945, 0.785], [0.90, 0.95, -0.265], [-0.90, 0.95, -0.265], [0, 1.315, 1.03], [-0.74, 1.0, -2.19]]}[k]
			v._part("body", k, "%s_body.glb" % k, Vector3.ZERO)
			var names := ["door_fl", "door_fr", "door_rl", "door_rr", "hood", "tailgate"]
			for i in 6: v._part(names[i], k, "%s_%s.glb" % [k, names[i]], Vector3(D[i][0], D[i][1], D[i][2]))
			for x in [-W[0], W[0]]:
				for z in [W[2], W[3]]: v._wheel(k, "%s_wheel.glb" % k, x, W[1], z)
			v._col(Vector3(1.9, 1.8, 5.3), Vector3(0, 0.95, 0))
		"grader":
			var c: String = s.get("color", "yellow")
			v._part("rear", "sdm25", "sdm25_rear_%s.glb" % c, Vector3.ZERO)
			v._part("front", "sdm25", "sdm25_front_%s.glb" % c, Vector3(0, 1.10, -0.70))
			v._part("circle", "sdm25", "sdm25_circle.glb", Vector3(0, 1.22, 3.05))
			v._part("blade", "sdm25", "sdm25_blade.glb", Vector3(0, 0.46, -0.02))
			v._part("dozer", "sdm25", "sdm25_dozer.glb", Vector3(0, 1.05, 4.58))
			v._part("ripper", "sdm25", "sdm25_ripper.glb", Vector3(0, 0.85, -5.69))
			for x in [-1.20, 1.20]:
				for z in [3.70, -2.35, -4.05]: v._wheel("sdm25", "sdm25_wheel.glb", x, 0.72, z)
			for sx in [-1.0, 1.0]:
				v.cyls.append(HydCyl.new(v, Vector3(sx * 0.62, 2.28, 1.65), v, Vector3(sx * 1.05, 1.08, 1.30), 0.08))
				v.cyls.append(HydCyl.new(v, Vector3(sx * 0.56, 1.05, -1.25), v, Vector3(sx * 0.32, 1.10, -0.10), 0.06))
				v.cyls.append(HydCyl.new(v, Vector3(sx * 0.30, 1.45, -5.69), v, Vector3(sx * 0.30, 1.10, -6.28), 0.07))
			v.cyls.append(HydCyl.new(v, Vector3(0.34, 1.98, 1.65), v, Vector3(-1.05, 1.08, 1.68), 0.06))
			v.cyls.append(HydCyl.new(v, Vector3(0, 1.78, 4.42), v, Vector3(0, 0.98, 5.02), 0.08))
			v._col(Vector3(2.9, 3.5, 11.5), Vector3(0, 1.75, -0.4))
			# бортовой номер: на бортах капота двигателя и на корме над решёткой
			HaulTruck._num(v, s.number, 0.32, Vector3(0.735, 2.0, -3.9), PI / 2, Color.BLACK)
			HaulTruck._num(v, s.number, 0.32, Vector3(-0.735, 2.0, -3.9), -PI / 2, Color.BLACK)
			HaulTruck._num(v, s.number, 0.26, Vector3(0, 2.32, -5.345), PI, Color.BLACK)
	return v

func _process(_dt: float) -> void:
	for c in cyls: c.update()

func place(p: Vector3, heading: float) -> void:
	var y: float = G.world.terrain.height_at(p.x, p.z)
	global_transform = Transform3D(Basis(Vector3.UP, heading), Vector3(p.x, y, p.z))

func run() -> void:
	pass
