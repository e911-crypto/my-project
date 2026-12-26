extends RefCounted
## Проверка дворников: у каждой машины — стекло, оси щёток, ход при дожде 0 / 1 / 5 / 20 мм/ч, отклонение концов щётки от рамки стекла
static func run(m: Node, _a: PackedStringArray) -> void:
	var seen: Dictionary = {}
	WeatherFront.me.aim("rain", true)
	print("ДВОРНИКИ: машин ", m.vehicles.size(), ", с дворниками ", Wipers.all.size())
	for v: Node in m.vehicles:
		var w: Wipers = v.get_node_or_null("Wipers") as Wipers
		var id: String = "%s|%s" % [v.get("kind"), str(v.get_script().resource_path).get_file()]
		if seen.has(id):
			continue
		seen[id] = 1
		if w != null and v.get("moving") != null:
			v.set("moving", true)
		if w == null:
			print("  НЕТ у ", id)
			continue
		var s: String = "  %s: стёкол %d, двигатель %s" % [id, w.items.size(), w._engine()]
		for e: Array in w.items:
			for b: Node3D in e[0]:
				var mi: MeshInstance3D = b.get_parent()
				s += " | %s ось %s" % [mi.name, str((v as Node3D).to_local(b.global_position).snappedf(0.01))]
		print(s)
		for mm: float in [0.0, 1.0, 5.0, 20.0]:
			WeatherFront.me.rain_fix = mm
			w.t = 0.0
			w.on = false
			var tr: int = 0
			var up: bool = false
			var mx: float = 0.0
			for i: int in 1200:
				w.t = w.t; w.step(0.05)
				var u: float = 0.5 - 0.5 * cos(TAU * w.t / w.tc) if w.on and w.t < w.tc else 0.0
				mx = maxf(mx, u)
				if u > 0.6 and not up:
					up = true
					tr += 1
				if u < 0.3:
					up = false
			print("     дождь ", mm, " мм/ч: ходов в минуту ", tr, ", размах ", snappedf(mx, 0.01))
	WeatherFront.me.rain_fix = -1.0
	for q: Array in [["РМУ", 127.0, 89.0, 153.0, 107.0], ["склад", 162.0, 92.0, 194.0, 108.0], ["мойка", 180.0, 36.0, 200.0, 48.0], ["шиномонтаж", 152.0, 37.0, 168.0, 49.0], ["КПП", 342.7, 148.0, 347.3, 151.2]]:
		var hi: float = -99.0
		var lo: float = 99.0
		var at: Vector2 = Vector2.ZERO
		var x: float = q[1]
		while x <= q[3]:
			var z: float = q[2]
			while z <= q[4]:
				var y: float = m.terrain.height_at(x, z)
				if y > hi:
					hi = y
					at = Vector2(x, z)
				lo = minf(lo, y)
				z += 0.5
			x += 0.5
		print("ГРУНТ под ", q[0], ": от ", snappedf(lo, 0.01), " до ", snappedf(hi, 0.01), " в ", at)
