class_name Excavator
extends StaticBody3D
## Экскаватор Komatsu PC1250SP-7. Рабочий цикл: поворот к забою → внедрение ковша в развал →
## черпание (поворот ковша) → подъём → поворот платформы к самосвалу → разгрузка ковша.
## Все движения — через шарниры (платформа, стрела, рукоять, ковш), гидроцилиндры следуют кинематике.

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
var cyls: Array = []
var working := false
var vhms_hold := false
var vhms_soon := false   # к экскаватору едет инженер для съёма VHMS — новые самосвалы не направляются
var blast_hold := false

func speed() -> float: return 0.0

static func create(s: Dictionary) -> Excavator:
	var e := Excavator.new(); e.number = s.number; e.engine_hours = s.get("engine_hours", 0.0); e.bucket_cap = s.get("bucket_t", 12.0)
	var col := CollisionShape3D.new(); var bs := BoxShape3D.new(); bs.size = Vector3(5.2, 3.5, 7.0); col.shape = bs; col.position = Vector3(0, 1.8, -0.6); e.add_child(col)
	var G_ := "res://assets/models/pc1250/"
	var hi := ResourceLoader.exists(G_ + "pc1250_under.glb")
	if hi: e.add_child(GlbModel.load_merged(G_ + "pc1250_under.glb"))
	else:
		e.add_child(ModelPC1250.undercarriage())
		e.add_child(ModelPC1250.track(-2.2)); e.add_child(ModelPC1250.track(2.2))
	e.upper = Node3D.new(); e.upper.position = Vector3(0, 1.75, 0); e.add_child(e.upper)   # ось поворота: высота по кабине 3,93 м
	e.upper.add_child(GlbModel.load_merged(G_ + "pc1250_upper.glb") if hi else ModelPC1250.upper())
	if hi:
		var k := Kit.new(); k.logo(2.0, 1.0, Vector3(2.79, 1.4, -2.2), PI / 2); k.logo(1.6, 0.8, Vector3(-2.82, 1.95, -0.55), -PI / 2)
		var lm := k.build(e.upper, false); lm.set_meta("part_boxes", [])
	var lbl := Kit.plate(s.number, 1.5, 0.55); lbl.position = Vector3(0, 1.3, -4.75); lbl.rotation.y = PI; e.upper.add_child(lbl)
	e.boom = Node3D.new(); e.boom.position = Vector3(-0.3, 1.5, 0.9); e.upper.add_child(e.boom); e.boom.add_child(GlbModel.load_merged(G_ + "pc1250_boom.glb") if hi else ModelPC1250.boom())
	e.stick = Node3D.new(); e.stick.position = ModelPC1250.BOOM_TIP; e.boom.add_child(e.stick); e.stick.add_child(GlbModel.load_merged(G_ + "pc1250_stick.glb") if hi else ModelPC1250.stick())
	e.bucket = Node3D.new(); e.bucket.position = ModelPC1250.STICK_TIP; e.stick.add_child(e.bucket); e.bucket.add_child(GlbModel.load_merged(G_ + "pc1250_bucket.glb") if hi else ModelPC1250.bucket())
	e.bucket_load = ModelHD785.load_mesh(); e.bucket_load.scale = Vector3(1.15, 0.6, 0.85); e.bucket_load.position = Vector3(0, -1.15, 1.05); e.bucket_load.visible = false; e.bucket.add_child(e.bucket_load)
	e.cyls = [
		HydCyl.new(e.upper, Vector3(-0.85, 0.75, 2.4), e.boom, Vector3(-0.55, 1.6, 3.4), 0.21),
		HydCyl.new(e.upper, Vector3(0.25, 0.75, 2.4), e.boom, Vector3(0.55, 1.6, 3.4), 0.21),
		HydCyl.new(e.boom, Vector3(0, 3.25, 3.7), e.stick, Vector3(0, 0.85, -1.0), 0.2),
		HydCyl.new(e.stick, Vector3(0, -0.1, 0.98), e.bucket, Vector3(0, 0.35, 0.6), 0.16),
	]
	e.set_pose(-0.15, 0.35, 0.5)
	return e

func set_pose(b: float, s: float, k: float) -> void:
	boom.rotation.x = b; stick.rotation.x = s; bucket.rotation.x = k

func _process(_dt: float) -> void:
	for c in cyls: c.update()

func _tween_pose(b: float, s: float, k: float, dur: float, swing = null) -> void:
	var slow := 1.0 / maxf(0.4, health.hydraulics)   # изношенная гидравлика — медленнее
	var tw := create_tween().set_parallel(true).set_trans(Tween.TRANS_SINE).set_ease(Tween.EASE_IN_OUT)
	tw.tween_property(boom, "rotation:x", b, dur * slow); tw.tween_property(stick, "rotation:x", s, dur * slow); tw.tween_property(bucket, "rotation:x", k, dur * slow)
	if swing != null:
		var cur := upper.rotation.y; var tgt: float = cur + wrapf(float(swing) - cur, -PI, PI)
		tw.tween_property(upper, "rotation:y", tgt, dur * slow)
	await tw.finished

func dig_once() -> void:
	await _tween_pose(0.2, -0.6, -0.75, 3.2, 0.0)
	working = true
	await _tween_pose(0.32, 0.35, 0.95, 3.0)
	var got: float = face.pile.take(bucket_cap * WearSystem.fill_k(health.bucket_teeth))   # изношенные зубья — неполное наполнение
	bucket_t = got; bucket_load.visible = got > 0.0
	# износ рабочего оборудования зависит от абразивности породы
	var abr := 1.4 if face.material == "ore" else 1.0
	health.bucket_teeth = maxf(0.0, health.bucket_teeth - 0.000006 * abr * got)   # ресурс зубьев ≈ 2–3 недели работы (≈ 85–125 тыс. т)
	health.cutting_edge = maxf(0.0, health.cutting_edge - 0.00002 * abr * got)
	G.world.fx.dust(face.pile.global_position + Vector3(0, 2, 0), 12, 1.0)
	await _tween_pose(-0.45, 0.15, 1.0, 2.2)

func dump_to(truck) -> void:
	await _tween_pose(-0.4, -0.15, 1.0, 3.4, -PI / 2)
	await _tween_pose(-0.38, -0.2, -0.95, 1.4)
	bucket_load.visible = false
	truck.add_load(bucket_t, face.material); bucket_t = 0.0
	G.world.fx.dust(bucket.global_position + Vector3(0, -2, 0), 16, 1.3)
	await get_tree().create_timer(0.6, false, true).timeout
	await _tween_pose(-0.38, -0.2, 0.6, 1.0)

func run() -> void:
	while is_inside_tree():
		if fault:
			status = "broken"; status_text = "Неисправность: " + fault.name; working = false
			while fault: await get_tree().physics_frame
			continue
		if blast_hold:   # БВР: экскаватор отведён от забоя
			status = "idle"; status_text = "Отведён от забоя: массовый взрыв"; working = false
			while blast_hold: await get_tree().physics_frame
			continue
		if vhms_hold:   # остановка на время выгрузки данных VHMS
			status = "idle"; status_text = "Съём данных VHMS (ноутбук в кабине)"; working = false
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
				truck.load_done = true; face.loading = null
		else:
			status = "work" if face.queue.size() > 0 else "idle"
			status_text = "Блок готовится к массовому взрыву — погрузка приостановлена" if face.get("blast_block", false) and face.queue.is_empty() else ("Ожидание установки самосвала" if face.queue.size() > 0 else "Простой: нет самосвалов")
			if bucket_t <= 0.0: await dig_once()
			else:
				working = false
				await get_tree().create_timer(1.0, false, true).timeout
