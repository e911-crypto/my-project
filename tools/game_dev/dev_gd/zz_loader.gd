extends RefCounted
## Отладка: погрузчик ZL50 — путь, курс, стрела через каждые 3 с
static func run(m: Node, sec: float) -> void:
	m.hud._set_speed(10)
	m.get_viewport().disable_3d = true
	var a: AuxVehicle = null
	for v: Node in m.vehicles:
		if v is AuxVehicle and v.kind == "loader":
			a = v
	a.global_position = Vector3(245, 0, -152)
	var t: float = 0.0
	var next: float = 0.0
	while t < sec:
		await m.get_tree().physics_frame
		t += 1.0 / 60.0
		if t >= next:
			next += 3.0
			var f: Vector3 = a.fwd()
			var w: PitWork = PitWork.me
			print("ZL ", snappedf(t, 0.1), " (", snappedf(a.global_position.x, 0.1), ", ", snappedf(a.global_position.z, 0.1), ") курс ", int(rad_to_deg(atan2(f.x, f.z))), " v ", snappedf(a.v_cur, 0.1), " стр ", int(w._boom), " ковш ", int(w._buck), " toe ", snappedf(w._toe(a.global_position.x), 0.1), " | ", a.status_text, " | ", w.buckets)
	OS.kill(OS.get_process_id())
