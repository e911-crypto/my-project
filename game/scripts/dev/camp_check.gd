extends SceneTree
## Проверка кода городка без мира и графики: сборка всех скриптов, створки кабин душевых, замок, дверь выхода, этажи.
## godot --headless --path . -s scripts/dev/camp_check.gd
var bad := 0
func _init() -> void: _go.call_deferred()
func ck(ok: bool, s: String) -> void:
	print("ПРОВЕРКА ", "ДА  " if ok else "НЕТ ", s); if not ok: bad += 1
func secs(t: float) -> void: await create_timer(t, true, true).timeout
func files(d: String, out: PackedStringArray) -> void:
	for f in DirAccess.get_files_at(d): if f.ends_with(".gd"): out.append(d + "/" + f)
	for s in DirAccess.get_directories_at(d): files(d + "/" + s, out)
func _go() -> void:
	await process_frame
	var fl := PackedStringArray(); files("res://scripts", fl); var fail := PackedStringArray()
	for f in fl: var sc: Variant = load(f); if sc == null or not (sc as GDScript).can_instantiate(): fail.append(f)
	ck(fail.is_empty(), "собрано скриптов %d из %d %s" % [fl.size() - fail.size(), fl.size(), ", ".join(fail)])
	var w := Node3D.new(); root.add_child(w); var inf: Node3D = load("res://scripts/world/infrastructure.gd").new(); w.add_child(inf); inf.set_process(false)
	var svc: Node = load("res://scripts/sim/shower_service.gd").new(); svc.infra = inf; var man := Node3D.new(); man.add_to_group("workers_all"); w.add_child(man); man.visible = false
	var n := 0
	for t in [["room_shower_m", 0.0], ["room_shower_f", PI], ["room_shower_m", PI / 2.0]]:
		var xf := Transform3D(Basis(Vector3.UP, t[1]), Vector3(60.0 * n, 3.0 * n, 20.0)); n += 1; inf._doors(t[0], xf.origin, t[1])
		for cab in 3:
			var x: float = svc.CAB_X[cab]; var d: Node3D = svc._cabin_door(xf, cab); var nm: String = "%s поворот %.0f° кабина %d: " % [t[0], rad_to_deg(t[1]), cab + 1]
			if d == null: ck(false, nm + "створка не найдена"); continue
			man.visible = true; man.position = xf * Vector3(x + 0.42, 3.36, -0.27); await secs(1.5); ck(d.angle == 0.0, nm + "человек этажом выше — закрыта, %.0f°" % rad_to_deg(d.angle))
			man.position = xf * Vector3(x + 0.42, 0.36, -0.27); await secs(1.5); ck(absf(d.angle) > 1.39, nm + "подошёл — открыта на %.0f°" % rad_to_deg(d.angle))
			man.position = xf * Vector3(x, 0.44, svc.CAB_Z); await secs(0.5); d.locked = true; await secs(3.0); ck(d.angle == 0.0, nm + "вошёл и запер — %.0f°" % rad_to_deg(d.angle))
			d.locked = false; await secs(1.5); ck(absf(d.angle) > 1.39, nm + "отпер изнутри — открыта на %.0f°" % rad_to_deg(d.angle)); man.visible = false; await secs(3.6); ck(d.angle == 0.0, nm + "ушёл — закрылась")
	for q in [Vector3(0, 0, 1), Vector3(0, 0, -1), Vector3(1, 0, 0)]:
		var before: Array = inf.find_children("*", "AutoDoor", true, false); var p := Vector3(-80.0 - 40.0 * n, 0.0, 0.0); n += 1; inf._exit_door(p, q); var d: Node3D = null
		for c in inf.find_children("*", "AutoDoor", true, false): if not before.has(c): d = c
		if d == null: ck(false, "дверь выхода %s: створки нет" % q); continue
		for s: float in [-1.0, 1.0]:
			man.visible = true; man.position = p + q * 0.9 * s; await secs(1.6); var tip: Vector3 = d.leaf.global_transform * d.leaf.get_aabb().get_center() - d.global_position; ck(absf(d.angle) > 1.6, "дверь выхода %s, человек %s: открыта на %.0f°, полотно ушло наружу на %.2f м" % [q, "внутри" if s < 0.0 else "снаружи", rad_to_deg(d.angle), tip.dot(q)]); man.visible = false; await secs(3.6)
	svc.free(); print("ИТОГ: не прошло ", bad); quit(mini(bad, 100))
