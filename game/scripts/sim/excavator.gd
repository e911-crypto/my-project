class_name Excavator
extends StaticBody3D
## Экскаватор Komatsu PC1250SP-7. Рабочий цикл: поворот к забою → зуб на откос развала → черпание вдоль откоса → доворот ковша →
## подъём → поворот платформы к кузову самосвала (по настоящему месту кузова) → разгрузка. Положение задаётся точкой пальца ковша (вылет, высота)
## и углом ковша, углы стрелы и рукояти считает Pc1250.ik в пределах хода цилиндров. За отступающим забоем машина подъезжает своим ходом.

var number := ""
var model_name := "Komatsu PC1250SP-7"
var kind := "excavator"
var kind_name := "Экскаватор"
var status := "idle"
var status_text := "Ожидание"
var fault = null
var engine_hours := 0.0
var fuel := 1360.0
var fuel_cap := 1360.0
var health := {"engine": 1.0, "hydraulics": 1.0, "undercarriage": 1.0, "bucket_teeth": 1.0, "cutting_edge": 1.0}
var bucket_t := 0.0
var bucket_cap := 12.0
var dims := Vector3(5.3, 4.5, 7.5)
var priority := 4
var parked := false
var blocker = null
var face: Dictionary
var upper: Node3D
var boom: Node3D
var stick: Node3D
var bucket: Node3D
var bucket_load: MeshInstance3D
var rocker: Node3D
var tie: Node3D
var parts := {}
var tracks: Array = []
var sprockets: Array = []
var ang := Vector3.ZERO              # углы стрелы, рукояти, ковша (абсолютные, °)
var st := Vector3(8.0, 5.0, -160.0)  # палец ковша: вылет, высота над площадкой; угол ковша
var creep := 0.0                     # подъезд за забоем от исходного места, м
var lens: StandardMaterial3D
var beacon: StandardMaterial3D
var lamps: Array[SpotLight3D] = []
var _fall: Fall
var _bt := 0.0
var _gp := Vector3.INF
var _pass := 0
var flex: Array = []      # гибкие рукава (MachineKit.Flex)
var cyls: Array = []
var working := false
var vhms_hold := false
var vhms_soon := false   # к экскаватору едет инженер для съёма VHMS — новые самосвалы не направляются
var blast_hold := false

func speed() -> float: return 0.0

static func create(s: Dictionary) -> Excavator:
	var e := Excavator.new(); e.number = s.number; e.engine_hours = s.get("engine_hours", 0.0); e.bucket_cap = s.get("bucket_t", 12.0)
	var col := CollisionShape3D.new(); var bs := BoxShape3D.new(); bs.size = Vector3(5.2, 3.5, 7.0); col.shape = bs; col.position = Vector3(0, 1.8, -0.6); e.add_child(col)
	Pc1250.build(e); Pc1250.reach(e, Vector2(e.st.x, e.st.y), e.st.z); e._make_load(); e._make_lamps()
	var lbl := Kit.plate(s.number, 0.90, 0.32); lbl.position = Vector3(0.10, 2.13, -4.862); lbl.rotation = Vector3(0.12, PI, 0); e.upper.add_child(lbl)
	for c in e.cyls: c.update()
	return e

## Порода в ковше: шапка по плоскости зева (в осях ковша зев смотрит в +z) и камни на ней
func _make_load() -> void:
	var t := SurfaceTool.new(); t.begin(Mesh.PRIMITIVE_TRIANGLES); var nz := FastNoiseLite.new(); nz.seed = 77; nz.frequency = 1.1; var P := []; var nu := 14; var nv := 16
	for i in nu + 1:
		var row := []; var u := float(i) / nu
		for j in nv + 1:
			var v := float(j) / nv; var x := lerpf(-1.19, 1.19, v); var y := lerpf(0.30, 2.30, u); var d := (1.0 - pow(absf(2.0 * u - 1.0), 3.0)) * (1.0 - pow(absf(2.0 * v - 1.0), 3.0)); row.append(Vector3(x, y, lerpf(-0.10, -0.36, u) - 0.10 + 0.55 * d + nz.get_noise_2d(x, y) * 0.16 * minf(d * 3.0, 1.0)))
		P.append(row)
	for i in nu:
		for j in nv: for q: Vector3 in [P[i][j], P[i + 1][j], P[i + 1][j + 1], P[i][j], P[i + 1][j + 1], P[i][j + 1]]: t.set_smooth_group(0); t.add_vertex(q)
	t.index(); t.generate_normals(); bucket_load = MeshInstance3D.new(); bucket_load.name = "load"; bucket_load.mesh = t.commit(); bucket_load.visible = false; bucket.add_child(bucket_load)
	var mm := MultiMesh.new(); mm.transform_format = MultiMesh.TRANSFORM_3D; mm.mesh = RockShapes.hull(5); mm.instance_count = 34; var r := RandomNumberGenerator.new(); r.seed = 5
	for i in 34:
		var a: Vector3 = P[r.randi_range(1, nu - 1)][r.randi_range(1, nv - 1)]; var z := r.randf_range(0.10, 0.26) * (1.0 if i % 5 else 1.9); mm.set_instance_transform(i, Transform3D(Basis.from_euler(Vector3(r.randf() * TAU, r.randf() * TAU, 0)).scaled(Vector3.ONE * z), a))
	var mi := MultiMeshInstance3D.new(); mi.name = "stones"; mi.multimesh = mm; bucket_load.add_child(mi); _fall = Fall.new(); _fall.name = "fall"; add_child(_fall)
func _load_mat() -> void:
	var kd := "ore" if face.get("material", "") == "ore" else "rock"; bucket_load.material_override = RockMat.heap(kd); (bucket_load.get_child(0) as MultiMeshInstance3D).material_override = RockMat.stone(kd); _fall.material_override = RockMat.stone(kd)
## Рабочий свет: крыша кабины, лоб платформы, стрела, корма
func _make_lamps() -> void:
	for q: Array in [[upper, Vector3(1.30, 4.22, 1.72), Vector3(-0.10, -0.32, 1.0), 9.0], [upper, Vector3(-1.40, 2.36, 1.62), Vector3(-0.08, -0.22, 1.0), 7.0], [boom, Vector3(0.0, 2.15, 3.25), Vector3(0.0, -0.45, 1.0), 9.0], [upper, Vector3(0.10, 3.74, -4.60), Vector3(0, -0.45, -1.0), 5.0]]:
		var s := SpotLight3D.new(); s.position = q[1]; s.basis = Basis.looking_at((q[2] as Vector3).normalized()); s.spot_range = 45.0; s.spot_angle = 48.0; s.light_energy = q[3]; s.light_color = Color(1.0, 0.95, 0.86); s.visible = false; s.distance_fade_enabled = true; s.distance_fade_begin = 260.0; (q[0] as Node3D).add_child(s); lamps.append(s)

## Камни, падающие из ковша в кузов: каждый отрывается от кромки в свой момент и летит по баллистике до груза
class Fall extends MultiMeshInstance3D:
	const N := 60
	var ex: Excavator; var t := -1.0; var y1 := 0.0; var P := PackedVector3Array(); var V := PackedVector3Array(); var T0 := PackedFloat32Array(); var Z := PackedFloat32Array(); var X := PackedVector3Array(); var r := RandomNumberGenerator.new()
	func _ready() -> void:
		top_level = true; ex = get_parent(); r.seed = 91; multimesh = MultiMesh.new(); multimesh.transform_format = MultiMesh.TRANSFORM_3D; multimesh.mesh = RockShapes.hull(7); multimesh.instance_count = N; visible = false; set_process(false)
	func start(y: float) -> void:
		global_transform = Transform3D.IDENTITY; y1 = y; t = 0.0; P.resize(N); V.resize(N); T0.resize(N); Z.resize(N); X.resize(N)
		for i in N: T0[i] = r.randf() * 0.95; Z[i] = r.randf_range(0.08, 0.24) * (1.0 if i % 6 else 1.8); X[i] = Vector3(r.randf_range(-1, 1), r.randf_range(-1, 1), r.randf_range(-1, 1)).normalized(); P[i] = Vector3.INF
		visible = true; set_process(true)
	func _process(dt: float) -> void:
		t += dt; var live := false; var nul := Transform3D(Basis.from_scale(Vector3.ONE * 0.0001), Vector3(0, -500, 0))
		for i in N:
			var q := t - T0[i]
			if q < 0.0: live = true; multimesh.set_instance_transform(i, nul); continue
			if P[i] == Vector3.INF: P[i] = ex.bucket.global_transform * Vector3(r.randf_range(-1.1, 1.1), r.randf_range(1.5, 2.4), -0.25); V[i] = ex.global_transform.basis * Vector3(r.randf_range(-0.5, 0.5), -0.4, r.randf_range(-0.4, 0.4))
			var p := P[i] + V[i] * q + Vector3(0, -4.905 * q * q, 0)
			if p.y < y1: multimesh.set_instance_transform(i, nul); continue
			live = true; multimesh.set_instance_transform(i, Transform3D(Basis(X[i], q * 5.0).scaled(Vector3.ONE * Z[i]), p))
		if not live: visible = false; set_process(false)

func _process(dt: float) -> void:
	for c in cyls: c.update()
	if not is_inside_tree(): return
	var p := global_position
	if _gp != Vector3.INF:      # лента и ведущие колёса — по пройденному пути, кто бы машину ни двигал
		var d := (p - _gp).dot(global_transform.basis.z)
		if absf(d) > 0.0005 and absf(d) < 3.0:
			for t: MachineKit.Track in tracks: t.roll(d)
			for w: Node3D in sprockets: w.rotation.x = fposmod(w.rotation.x + d / 0.567, TAU)
	_gp = p; _bt -= dt
	if _bt > 0.0: return
	_bt = 0.5; var ec = G.world.get("env_ctrl") if G.world != null else null; var on: bool = ec != null and float(ec.daylight) < 0.30 and fault == null
	for s in lamps: s.visible = on
	if lens: lens.emission_energy_multiplier = 6.0 if on else 0.0

## Перевести палец ковша в точку r (вылет), y (высота), ковш — под угол k; tip — вести по прямой зуб, а не палец; yw — поворот платформы
func _move(r: float, y: float, k: float, dur: float, yw = null, tip := false, each := Callable()) -> void:
	var a := st; var b := Vector3(r, y, k); var y0 := upper.rotation.y; var y1: float = y0 if yw == null else y0 + wrapf(float(yw) - y0, -PI, PI); var ta := Vector2(a.x, a.y) + _tip(a.z); var tb := Vector2(b.x, b.y) + _tip(b.z)
	var f := func(u: float) -> void:
		st = a.lerp(b, u)
		if tip: var q := ta.lerp(tb, u) - _tip(st.z); st.x = q.x; st.y = q.y
		upper.rotation.y = lerpf(y0, y1, u); Pc1250.reach(self, Vector2(st.x, st.y), st.z)
		if each.is_valid(): each.call(u)
	var tw := create_tween().set_trans(Tween.TRANS_SINE).set_ease(Tween.EASE_IN_OUT); tw.tween_method(f, 0.0, 1.0, dur / maxf(0.4, health.hydraulics))      # изношенная гидравлика — медленнее
	await tw.finished
static func _tip(k: float) -> Vector2: return Vector2.from_angle(deg_to_rad(k)) * Pc1250.L3

## Высота развала над площадкой машины на вылете r под углом yw
func _pile_h(r: float, yw: float) -> float:
	var w := global_transform * Vector3(sin(yw) * r, 0, cos(yw) * r); return maxf(0.0, face.pile.height(w.x, w.z) + face.pile.global_position.y - global_position.y)
## Подошва развала: вылет, на котором порода поднимается выше 0,3 м
func _toe(yw: float) -> float:
	var r := 1.0; while r < 26.0 and _pile_h(r, yw) < 0.3: r += 0.2
	return r
static func _fits(p: Vector2) -> bool:
	var q := Pc1250.ik(p); var e_ := Vector2(Pc1250.P0.z, Pc1250.P0.y) + Vector2.from_angle(deg_to_rad(q.x)) * Pc1250.L1 + Vector2.from_angle(deg_to_rad(q.y)) * Pc1250.L2; return e_.distance_to(p) < 0.05

const YAWS := [0.0, -0.24, 0.26, -0.12, 0.36, 0.14, -0.36]      # заходки по ширине забоя, рад
func dig_once() -> void:
	_load_mat(); _pass += 1; var yw: float = YAWS[_pass % YAWS.size()]; var toe := clampf(_toe(yw), 5.0, 10.4)
	var r1 := toe + 4.4; var h1 := _pile_h(r1, yw); while r1 > toe + 1.2 and not _fits(Vector2(r1, h1 + 0.1) - _tip(-62.0)): r1 -= 0.2; h1 = _pile_h(r1, yw)
	var a := Vector2(r1, h1 + 0.1) - _tip(-62.0); await _move(a.x, minf(a.y + 0.9, 6.8), -62.0, 3.4, yw)
	working = true; await _move(a.x, a.y, -62.0, 0.8, null, true)
	var rm := lerpf(r1, toe, 0.5); var m := Vector2(rm, maxf(_pile_h(rm, yw) - 0.55, 0.45)) - _tip(-95.0); await _move(m.x, m.y, -95.0, 2.2, null, true)
	var got: float = face.pile.take(bucket_cap * WearSystem.fill_k(health.bucket_teeth))   # изношенные зубья — неполное наполнение
	G.world.fx.dust(bucket.global_position + Vector3(0, -1.5, 0), 22, 1.3); bucket_t = got; _fill(got / bucket_cap, 0.35)
	var c := Vector2(toe + 0.7, 0.32) - _tip(-122.0); await _move(c.x, c.y, -122.0, 2.0, null, true, func(u: float) -> void: _fill(got / bucket_cap, lerpf(0.35, 0.9, u)))
	# износ рабочего оборудования зависит от абразивности породы
	var abr := 1.4 if face.material == "ore" else 1.0
	health.bucket_teeth = maxf(0.0, health.bucket_teeth - 0.000006 * abr * got)   # ресурс зубьев ≈ 2–3 недели работы (≈ 85–125 тыс. т)
	health.cutting_edge = maxf(0.0, health.cutting_edge - 0.00002 * abr * got)
	await _move(c.x, c.y + 1.0, -170.0, 1.8, null, false, func(u: float) -> void: _fill(got / bucket_cap, lerpf(0.9, 1.0, u)))
	G.world.fx.dust(face.pile.global_position + Vector3(0, 2, 0), 12, 1.0); await _move(8.2, 6.4, -168.0, 2.2)
## Наполнение ковша: доля q от полной шапки, показанная часть u
func _fill(q: float, u: float) -> void: bucket_load.visible = q * u > 0.02; bucket_load.position = Vector3(0, 0, -0.75 * (1.0 - clampf(q * u, 0.0, 1.0)))

## Машинист изредка задевает борт пустым ковшом: чаще ночью и в туман. Частота (раз на 600 ковшей) и скорость касания — ОЦЕНКА; вмятина — по энергии удара
func _brush(truck: Node3D) -> void:
	var e: EnvironmentCtrl = G.world.env_ctrl
	var bad: float = 1.0 + 1.5 * (1.0 - e.daylight) + 2.0 * clampf(WeatherFront.me.v[7] * 60.0, 0.0, 1.0) if WeatherFront.me != null and e != null else 1.0
	if Dents.me == null or randf() > bad / 600.0:
		return
	var x: Transform3D = truck.global_transform
	var side: float = signf((x.affine_inverse() * global_position).x)
	var v: float = randf_range(0.6, 1.6)
	Dents.me.strike(truck, x * Vector3(side * 3.2, randf_range(4.2, 5.0), randf_range(-2.5, 1.5)), -x.basis.x * side, 0.5 * 9000.0 * v * v, Dents.STONE, 0.45)

func dump_to(truck) -> void:
	var q: Vector3 = global_transform.affine_inverse() * (truck.load_mi.global_position as Vector3); var fr := clampf(truck.load_t / maxf(truck.capacity, 1.0), 0.0, 1.0); var ax: Vector3 = global_transform.basis.inverse() * truck.global_transform.basis.z
	q += ax * [0.9, -1.0, 0.1][int(fr * 9.0) % 3]; var r := Vector2(q.x, q.z).length(); var y := 7.6 + 0.9 * fr; while r > 7.0 and not _fits(Vector2(r, y)): r -= 0.1      # ковш — над серединой кузова, при полном кузове выше
	await _move(r, y, -156.0, 4.2, atan2(q.x, q.z)); var y1: float = truck.load_mi.global_position.y + 0.4; var n := bucket_t / bucket_cap; var go := [false]
	await _move(r, y, -52.0, 1.9, null, false, func(u: float) -> void:
		_fill(n, 1.0 - smoothstep(0.30, 0.85, u))
		if u > 0.30 and not go[0]: go[0] = true; _fall.start(y1))
	_fill(0.0, 0.0); truck.add_load(bucket_t, face.material); bucket_t = 0.0
	_brush(truck)
	G.world.fx.dust(bucket.global_position + Vector3(0, -2, 0), 40, 1.7); await get_tree().create_timer(0.5, false, true).timeout

## Подъехать за отступившим забоем (или отойти от нового развала): подошва — в 6,4 м от оси; место установки самосвала сдвигается вместе с машиной
func advance(now := false) -> void:
	var t := (_toe(0.0) + _toe(0.2) + _toe(-0.2)) / 3.0; if t > 20.0 or (t < 8.4 and t > 5.0): return
	var d := clampf(creep + t - 6.4, -2.0, 20.0) - creep; if absf(d) < 0.3: return
	creep += d; face.spot = _ground(face.spot + face.f * d); var a := global_position; var b := _ground(a + face.f * d)
	if now: global_position = b; return
	working = false; status_text = "Переезд к забою"; await _move(7.6, 4.6 if bucket_t <= 0.0 else 5.4, -165.0, 1.6, 0.0)
	var tw := create_tween(); tw.tween_method(func(u: float) -> void: global_position = _ground(a.lerp(b, u)), 0.0, 1.0, absf(d) / 0.58); await tw.finished      # 2,1 км/ч — низшая передача хода
func _ground(p: Vector3) -> Vector3: return Vector3(p.x, G.world.terrain.height_at(p.x, p.z), p.z)
## Перед взрывом: вернуть путь от исходного места и считать машину стоящей на нём (новый развал ляжет до старой подошвы)
func rebase() -> float: var d := creep; creep = 0.0; face.spot = _ground(face.spot - face.f * d); return d
## Опустить оборудование на землю (стоянка, ремонт)
func _rest() -> void: await _move(8.6, 1.9 if bucket_t > 0.0 else 2.78, -170.0 if bucket_t > 0.0 else -92.0, 3.0)

func run() -> void:
	advance(true)
	while is_inside_tree():
		if fault:
			status = "broken"; status_text = "Неисправность: " + fault.name; working = false; await _rest()
			while fault: await get_tree().physics_frame
			continue
		if blast_hold:   # БВР: экскаватор отведён от забоя
			status = "idle"; status_text = "Отведён от забоя: массовый взрыв"; working = false
			while blast_hold: await get_tree().physics_frame
			continue
		if vhms_hold:   # остановка на время выгрузки данных VHMS
			status = "idle"; status_text = "Съём данных VHMS (ноутбук в кабине)"; working = false; await _rest()
			while vhms_hold: await get_tree().physics_frame
			continue
		if face.pile.tonnes < 30.0:
			status = "idle"; status_text = "Ожидание взрыва (подготовка блока)"; working = false
			G.world.mining.request_blast(face)
			while face.pile.tonnes < 30.0: await get_tree().create_timer(2.0, false, true).timeout
			continue
		var truck = face.loading
		if truck and truck.at_spot:
			status = "work"; status_text = "Погрузка самосвала №" + truck.number
			if bucket_t <= 0.0: await dig_once()
			await dump_to(truck)
			if truck.load_t >= truck.capacity * 0.95 or face.pile.tonnes < 20.0:
				truck.load_done = true; face.loading = null; await advance()
		else:
			status = "work" if face.queue.size() > 0 else "idle"
			status_text = "Блок готовится к массовому взрыву — погрузка приостановлена" if face.get("blast_block", false) and face.queue.is_empty() else ("Ожидание установки самосвала" if face.queue.size() > 0 else "Простой: нет самосвалов")
			if bucket_t <= 0.0: await advance(); await dig_once()
			else:
				working = false
				await get_tree().create_timer(1.0, false, true).timeout
