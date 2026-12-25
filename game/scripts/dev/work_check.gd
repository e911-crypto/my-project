extends RefCounted
## Отладка (--workcheck=минут): карьер в работе — кто сколько проехал, чем занят, где застрял. Печать раз в 5 минут игры и итог
static func run(m: Node, minutes: float) -> void:
	var way: Dictionary = {}
	var last: Dictionary = {}
	var seen: Dictionary = {}
	var end: float = G.minutes + minutes
	var next: float = G.minutes + 5.0
	m.hud._set_speed(int(m.args.get("speed", "20")))
	m.get_viewport().disable_3d = true
	while G.minutes < end:
		await m.get_tree().physics_frame
		for v: Node3D in m.vehicles:
			if not is_instance_valid(v):
				continue
			var no: String = str(v.get("number"))
			var p: Vector3 = v.global_position
			if last.has(no):
				var d: float = p.distance_to(last[no])
				if d > 0.5:
					way[no] = float(way.get(no, 0.0)) + d
					last[no] = p
			else:
				last[no] = p
			var st: String = str(v.get("status_text"))
			if not seen.has(no):
				seen[no] = {}
			seen[no][st] = true
		if G.minutes >= next:
			next += 5.0
			_table(m, way)
	print("ИТОГ за ", minutes, " мин:")
	_table(m, way)
	for no: String in seen:
		print("ДЕЛА №", no, ": ", " · ".join(seen[no].keys()))
	var w: PitWork = PitWork.me
	print("СЧЁТ рейсов ", m.dispatcher.trips, " руда ", int(m.mining.ore_t), " вскрыша ", int(m.mining.dumped_t), " ковшей погрузчика ", w.buckets, " проходов бульдозера ", w.ridges, " скважин ", w.holes, " объезды ", w.trips)
	OS.kill(OS.get_process_id())

static func _table(m: Node, way: Dictionary) -> void:
	print("== ", G.format_time())
	for v: Node3D in m.vehicles:
		if is_instance_valid(v):
			var no: String = str(v.get("number"))
			print("  ", no, " | ", int(way.get(no, 0.0)), " м | ", v.get("status_text"), " | ", Vector3i(v.global_position))
