## perch.gd <пролёт> <птиц> <доля> — стая голубей для снимка 20 июня; печатает место и сторону, куда смотрят
static func run(m: Node, a: Array) -> void:
	PerchBirds.stage = [int(a[0]), int(a[1]), float(a[2])]
	var p: PerchBirds = PerchBirds.me
	if p._rows.is_empty():
		p._spans()
	p._day = -1
	p._fl.clear()
	p._rng.seed = 20 * 7919 + 13
	var g: Dictionary = p.seat(int(a[0]), int(a[1]), float(a[2]))
	print("СТАЯ ", g.B.size(), " от ", g.B[0].p, " до ", g.B[-1].p, " смотрят ", g.B[0].f, " ветер ", WeatherFront.me.now, " день ", G.date().day)
