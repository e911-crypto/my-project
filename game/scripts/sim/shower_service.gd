class_name ShowerService
extends Node
## Душевые городка: после смены сотрудники моются в душевой своего пола (мужские и женские — разные модули).
## Путь: выход санитарного блока → коридор → дверь душевой → раздевалка (скамья, вещи на крючке) → кабина.
## В кабине за матовой дверцей — только условный силуэт-манекен (без анатомии) с движениями рук, пар, шум воды.
## Нагота не изображается: кабины с непрозрачными (матовыми) дверцами, как в реальных душевых.

const CAB_X := [0.2, 1.26, 2.32]       # центры кабин вдоль модуля (локально, см. tools/blender/bld_camp.py room_shower)
const CAB_Z := 0.65
const FLY := 0.36
var infra
var cabins := {}                       # "комната:кабина" → true (занята)
var active := 0

func setup(i) -> void:
	infra = i
	if G.world.args.has("showerpose"):          # отладка: занятые кабины для снимка
		for r in infra.shower_rooms.slice(0, 2):
			for c in 3: _silhouette(r.xf, c, 600.0)
		return
	_loop()
	_laundry()

## Кастелянша: с 8 до 20 — в прачечной (загрузка машин, глажка, раскладка белья), на обед — в столовую; ночью её нет
func _laundry() -> void:
	var kp: Dictionary = {}
	for q in G.staff.people: if str(q.position).begins_with("Кастелянша"): kp = q
	if kp.is_empty() or infra.laundry_rooms.is_empty(): return
	var xf: Transform3D = infra.laundry_rooms[0]
	var w = Warehouse.Worker.new(kp, Color(0.92, 0.93, 0.95), Color(0.3, 0.55, 0.85)); G.world.add_child(w); w.visible = false
	var spots := [[Vector3(-0.9, FLY, 0.25), 0.0], [Vector3(-0.2, FLY, 0.25), 0.0], [Vector3(-2.0, FLY, -0.15), PI], [Vector3(2.0, FLY, -0.2), PI]]
	while is_instance_valid(w):
		var h := G.hour_f()
		if h < 8.0 or h >= 20.0 or (h >= 13.0 and h < 13.75):
			w.visible = false; await get_tree().create_timer(300.0, false).timeout; continue
		if not w.visible: w.position = xf * spots[0][0]; w.visible = true
		var sp: Array = spots[randi() % spots.size()]
		await w.walk_to(xf * (sp[0] as Vector3))
		await w.turn_to(xf.basis.get_euler().y + float(sp[1]))
		await w.work(randf_range(240.0, 600.0))

func _loop() -> void:
	await get_tree().create_timer(randf_range(20.0, 60.0), false).timeout
	while is_instance_valid(self):
		var h := G.hour_f()
		var after_shift := (h >= 19.4 and h < 23.0) or (h >= 7.4 and h < 10.0)
		if after_shift and active < 4 and not infra.shower_rooms.is_empty():
			var si := G.shift_info()
			var done_crew: String = G.other_crew(si.crew) if si.kind != "handover" else si.crew
			var pool: Array = G.staff.people.filter(func(p): return p.crew == done_crew and not p.get("_showered", "") == G.format_time().substr(0, 5))
			if not pool.is_empty(): _visit(pool[randi() % pool.size()])
		await get_tree().create_timer(90.0, false).timeout

func _room_for(male: bool) -> Dictionary:
	var rs: Array = infra.shower_rooms.filter(func(r): return r.male == male)
	return rs[randi() % rs.size()] if not rs.is_empty() else {}

func _visit(p: Dictionary) -> void:
	var r := _room_for(not bool(p.get("female", false)))
	if r.is_empty(): return
	var cab := -1
	for c in 3:
		if not cabins.has("%s:%d" % [r.xf.origin, c]): cab = c; break
	if cab < 0: return
	var key := "%s:%d" % [r.xf.origin, cab]; cabins[key] = true; active += 1
	var xf: Transform3D = r.xf; var bc: Dictionary = infra.bar_corr
	var y: float = xf.origin.y + FLY
	var w = Warehouse.Worker.new(p, Color(1.0, 0.45, 0.0), Color(1.0, 0.85, 0.1)); G.world.add_child(w)
	var door_out: Vector3 = xf * Vector3(-3.03 - 0.9, FLY, 0.0)
	var start := Vector3(bc.x0 + 1.2 if door_out.x - bc.x0 < bc.x1 - door_out.x else bc.x1 - 1.2, y, bc.z)
	w.position = start
	await w.walk_to(Vector3(door_out.x, y, bc.z))
	await w.walk_to(door_out)
	await w.walk_to(xf * Vector3(-2.3, FLY, 0.0))
	await w.walk_to(xf * Vector3(-1.6, FLY, -0.45))
	if not is_instance_valid(w): _free(key); return
	await w.turn_to(xf.basis.get_euler().y + PI)       # лицом к скамье и крючкам
	await w.work(25.0)                               # раздевалка: вещи на крючок (за кадром — только движения рук)
	if not is_instance_valid(w): _free(key); return
	var door := _cabin_door(xf, cab)
	if door != null:                                 # распашная матовая створка: открывается от подошедшего, за вошедшим закрывается и запирается
		await w.walk_to(xf * Vector3(CAB_X[cab] + 0.42, FLY, -0.5)); await w.walk_to(xf * Vector3(CAB_X[cab] + 0.42, FLY, -0.27))
		await get_tree().create_timer(1.0, false).timeout
		if not is_instance_valid(w): _free(key); return
		await w.walk_to(xf * Vector3(CAB_X[cab] + 0.04, FLY, -0.05)); await w.walk_to(xf * Vector3(CAB_X[cab], FLY + 0.08, CAB_Z))
		if not is_instance_valid(w): _free(key); return
		door.locked = true; await get_tree().create_timer(2.5, false).timeout
		if not is_instance_valid(w): door.locked = false; _free(key); return
	w.visible = false                                # в кабине: дальше — только силуэт за матовым стеклом
	await _silhouette(xf, cab, randf_range(240.0, 480.0))
	if door != null and is_instance_valid(door): door.locked = false
	if not is_instance_valid(w): _free(key); return
	if door != null:
		w.visible = true; await get_tree().create_timer(1.2, false).timeout
		if not is_instance_valid(w): _free(key); return
		await w.walk_to(xf * Vector3(CAB_X[cab] + 0.04, FLY, -0.05)); await w.walk_to(xf * Vector3(CAB_X[cab] + 0.42, FLY, -0.5)); await w.walk_to(xf * Vector3(-1.6, FLY, -0.45))
		if not is_instance_valid(w): _free(key); return
		await w.turn_to(xf.basis.get_euler().y + PI)
	else: w.position = xf * Vector3(-1.6, FLY, -0.45); w.visible = true
	await w.work(20.0)                               # оделся
	await w.walk_to(xf * Vector3(-2.3, FLY, 0.0)); await w.walk_to(door_out); await w.walk_to(Vector3(door_out.x, y, bc.z))
	await w.walk_to(start)
	p["_showered"] = G.format_time().substr(0, 5)
	if is_instance_valid(w): w.queue_free()
	_free(key)

## Створка кабины (AutoDoor у фасада кабин) или null, если у здания старые кабины без распашных створок
func _cabin_door(xf: Transform3D, cab: int) -> AutoDoor:
	var p := xf * Vector3(CAB_X[cab] - 0.27, FLY + 0.11, 0.17)
	for d: AutoDoor in infra.find_children("*", "AutoDoor", true, false): if d.global_position.distance_to(p) < 0.1: return d
	return null

func _free(key: String) -> void:
	cabins.erase(key); active = maxi(0, active - 1)

## Занятая кабина: силуэт-манекен за матовой дверцей (обобщённые формы, без анатомии), пар, шум воды
func _silhouette(xf: Transform3D, cab: int, dur: float) -> void:
	var root := Node3D.new(); G.world.add_child(root)
	root.global_transform = xf * Transform3D(Basis(Vector3.UP, PI), Vector3(CAB_X[cab], FLY + 0.08, CAB_Z))   # лицом к лейке (к стене)
	var m := StandardMaterial3D.new(); m.albedo_color = Color(0.32, 0.29, 0.27); m.roughness = 1.0
	var cap := func(r: float, h: float, pos: Vector3, parent: Node3D) -> MeshInstance3D:
		var mi := MeshInstance3D.new(); var c := CapsuleMesh.new(); c.radius = r; c.height = h; mi.mesh = c; mi.material_override = m; mi.position = pos; parent.add_child(mi); return mi
	cap.call(0.17, 0.62, Vector3(0, 1.2, 0), root)                                   # корпус
	for sx in [-0.09, 0.09]: cap.call(0.075, 0.85, Vector3(sx, 0.45, 0), root)       # ноги
	var hd := MeshInstance3D.new(); var sp := SphereMesh.new(); sp.radius = 0.1; sp.height = 0.22; hd.mesh = sp; hd.material_override = m; hd.position = Vector3(0, 1.62, 0); root.add_child(hd)
	var arms := []
	for sx in [-0.21, 0.21]:
		var piv := Node3D.new(); piv.position = Vector3(sx, 1.44, 0); root.add_child(piv)
		cap.call(0.05, 0.62, Vector3(0, -0.28, 0), piv); arms.append(piv)
	# пар над кабиной и шум воды
	var steam := GPUParticles3D.new(); steam.amount = 36; steam.lifetime = 3.5; steam.position = Vector3(0, 1.8, 0)
	var pm := ParticleProcessMaterial.new(); pm.emission_shape = ParticleProcessMaterial.EMISSION_SHAPE_BOX; pm.emission_box_extents = Vector3(0.4, 0.1, 0.4)
	pm.gravity = Vector3(0, 0.25, 0); pm.initial_velocity_min = 0.05; pm.initial_velocity_max = 0.15; pm.scale_min = 0.6; pm.scale_max = 1.4
	steam.process_material = pm
	var q := QuadMesh.new(); q.size = Vector2(0.45, 0.45)
	var sm := StandardMaterial3D.new(); sm.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED; sm.billboard_mode = BaseMaterial3D.BILLBOARD_ENABLED
	sm.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA; sm.albedo_color = Color(1, 1, 1, 0.12); q.material = sm; steam.draw_pass_1 = q
	root.add_child(steam)
	if DisplayServer.get_name() != "headless" and G.world.audio and G.world.audio.s_rain:
		var snd := AudioStreamPlayer3D.new(); snd.stream = G.world.audio.s_rain; snd.unit_size = 2.5; snd.max_distance = 18.0; snd.volume_db = -6.0
		root.add_child(snd); snd.play()
	var t := 0.0
	while t < dur and is_instance_valid(root):
		var dt := get_process_delta_time() * Engine.time_scale
		t += maxf(dt, 0.016)
		# руки: моет голову (подняты), плечи, руки — плавная смена движений
		var ph := fmod(t, 12.0) / 12.0
		var up := 2.5 if ph < 0.4 else (1.3 if ph < 0.75 else 0.4)
		for i in 2:
			var a: Node3D = arms[i]
			a.rotation.x = lerpf(a.rotation.x, -up + 0.15 * sin(t * 6.0 + i * 1.7), 0.08)
			a.rotation.z = lerpf(a.rotation.z, (0.35 if i == 0 else -0.35) * (1.0 if ph < 0.4 else 0.4), 0.08)
		root.rotation.y = xf.basis.get_euler().y + PI + 0.25 * sin(t * 0.4)
		await get_tree().process_frame
	if is_instance_valid(root): root.queue_free()
