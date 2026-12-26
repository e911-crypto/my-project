extends RefCounted
## Что съедает шаг физики и кадр: по очереди выключаем _physics_process и _process у всех узлов одного сценария. prof.gd <минут разгона> <шагов>
static func run(m: Node, a: PackedStringArray) -> void:
	var warm: float = float(a[0]) if a.size() > 0 else 3.0
	var steps: int = int(a[1]) if a.size() > 1 else 90
	for v: Node in m.vehicles:
		if is_instance_valid(v):
			v.process_mode = Node.PROCESS_MODE_INHERIT
	MachineTracks.everywhere = true
	m.set_physics_process(true)
	m.set_process(true)
	m.hud._set_speed(20)
	var end: float = G.minutes + warm
	while G.minutes < end:
		await m.get_tree().physics_frame
	var by: Dictionary = {}
	for n: Node in m.find_children("*", "", true, false) + [m]:
		var s: Script = n.get_script()
		if s != null and (n.is_physics_processing() or n.is_processing()):
			var key: String = s.resource_path.get_file()
			if not by.has(key):
				by[key] = []
			by[key].append(n)
	var base: float = await _t(m, steps * 2)
	var out: Array = []
	for key: String in by:
		var st: Array = []
		for n: Node in by[key]:
			st.append([n.is_physics_processing(), n.is_processing()])
			n.set_physics_process(false)
			n.set_process(false)
		var t: float = await _t(m, steps)
		var i: int = 0
		for n: Node in by[key]:
			if is_instance_valid(n):
				n.set_physics_process(st[i][0])
				n.set_process(st[i][1])
			i += 1
		out.append([base - t, key, by[key].size()])
	var base2: float = await _t(m, steps * 2)
	out.sort_custom(func(x: Array, y: Array) -> bool: return x[0] > y[0])
	print("ШАГ ", snappedf(base, 0.01), " мс, в конце ", snappedf(base2, 0.01), " мс")
	for o: Array in out.slice(0, 22):
		print("   ", snappedf(o[0], 0.01), " мс — ", o[1], " × ", o[2])

static func _t(m: Node, n: int) -> float:
	var t0: int = Time.get_ticks_usec()
	for i: int in n:
		await m.get_tree().physics_frame
	return float(Time.get_ticks_usec() - t0) / 1000.0 / n
