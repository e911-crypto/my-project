class_name TrackHistory
extends RefCounted
## Следы прошлых смен: карьер работал до начала игры, поэтому у забоев, на отвале и у стоянки грунт уже изъезжен.
## Пишутся в ту же сетку, что и живые следы, поэтому новые проходы ложатся поверх. Число проходов — ОЦЕНКА.

const BUDGET_US: int = 7000      # не дольше 7 мс на кадр: загрузка мира не замирает

static func start(host: Node) -> void:
	var sf: SoilField = SoilField.get_me()
	if sf == null or not sf.tiles.is_empty() or not sf.cold.is_empty():      # загружена игра — следы уже в сохранении
		return
	var L: Array = _ways()
	var t0: int = Time.get_ticks_usec()
	var used: int = 0
	var id: int = 5000000
	for w: Array in L:
		id += 1
		var P: PackedVector3Array = w[0]
		var kind: String = w[1]
		for i: int in range(1, P.size()):
			var a: Vector3 = P[i - 1]
			var b: Vector3 = P[i]
			var d: Vector3 = b - a
			d.y = 0.0
			var n: int = maxi(1, int(ceil(d.length() / 0.4)))
			var f: Vector3 = d.normalized()
			var r: Vector3 = Vector3(f.z, 0.0, -f.x)
			for j: int in n:
				_axle(sf, id, a.lerp(b, (j + 1.0) / n), f, r, kind)
			if Time.get_ticks_usec() - t0 > BUDGET_US:
				used += Time.get_ticks_usec() - t0
				await host.get_tree().process_frame
				if not is_instance_valid(sf):
					return
				t0 = Time.get_ticks_usec()
	used += Time.get_ticks_usec() - t0
	var dents: int = RoadDents.lay(sf)
	print("выбоин и просадок на дорогах: ", dents, ", участков колеи на петлях забоев: ", RoadDents.pads(sf, G.world.mining.faces))
	print("следы прошлых смен: ", L.size(), " проходов, плиток ", sf.tiles.size() + sf.cold.size(), ", ", used / 1000, " мс")

static func _axle(sf: SoilField, id: int, p: Vector3, f: Vector3, r: Vector3, kind: String) -> void:
	if G.world.roads.lift_at(p.x, p.z) > 0.0 and kind != "truck":
		return
	if kind == "truck":
		for sd: float in [-1.0, 1.0]:
			sf.roll(id * 8 + (0 if sd < 0.0 else 1), p + r * sd * 2.10, f, 270000.0, 7.0e5, 0.69)
			sf.roll(id * 8 + (2 if sd < 0.0 else 3), p + r * sd * 1.33, f, 270000.0, 7.0e5, 0.69)
	elif kind == "dozer":
		for sd: float in [-1.0, 1.0]:
			sf.roll(id * 8 + (0 if sd < 0.0 else 1), p + r * sd * 1.07, f, 98000.0, 7.0e4, 0.56, true)
	elif kind == "digger":
		for sd: float in [-1.0, 1.0]:
			sf.roll(id * 8 + (0 if sd < 0.0 else 1), p + r * sd * 1.95, f, 270000.0, 1.5e5, 0.70, true)
	else:
		for sd: float in [-1.0, 1.0]:
			sf.roll(id * 8 + (0 if sd < 0.0 else 1), p + r * sd * 0.80, f, 6000.0, 2.6e5, 0.23)

static func _curve(P: Array, off: float, wave: float, ph: float) -> PackedVector3Array:
	var cu: Curve3D = Curve3D.new()
	for i: int in P.size():
		var d: Vector3 = ((P[mini(i + 1, P.size() - 1)] as Vector3) - (P[maxi(i - 1, 0)] as Vector3)) * 0.18
		cu.add_point(P[i], -d, d)
	var o: PackedVector3Array = PackedVector3Array()
	var L: float = cu.get_baked_length()
	var s: float = 0.0
	while s <= L:
		var p: Vector3 = cu.sample_baked(s)
		var e: Vector3 = cu.sample_baked(minf(s + 1.0, L)) - cu.sample_baked(maxf(s - 1.0, 0.0))
		o.append(p + Vector3(-e.z, 0.0, e.x).normalized() * (off + sin(s * 0.07 + ph) * wave))
		s += 1.6
	return o

static func _ways() -> Array:
	var r: RandomNumberGenerator = RandomNumberGenerator.new()
	r.seed = 9103
	var out: Array = []
	var m: Mining = G.world.mining
	for id: String in ["EX1", "EX2"]:
		var F: Dictionary = m.faces[id]
		var g: Callable = func(x: float, z: float) -> Vector3:
			return F.E + (F.f as Vector3) * x + (F.s as Vector3) * z
		var q0: Vector3 = Vector3(F.Q.x, F.level, F.Q.z)
		# бульдозер подбирает просыпь: параллельные полосы вдоль забоя и обратно
		for i: int in 7:
			var z: float = -22.0 + i * 6.2
			out.append([_curve([g.call(-26.0, z), g.call(-12.0, z + r.randf_range(-1.5, 1.5)), g.call(-3.0, z + r.randf_range(-1.0, 1.0))], 0.0, 0.25, r.randf() * TAU), "dozer"])
		# экскаватор отходит и подходит при взрывах
		for i: int in 3:
			out.append([_curve([g.call(-34.0 + i * 5.0, r.randf_range(-7.0, 7.0)), g.call(-14.0, r.randf_range(-3.0, 3.0)), g.call(0.0, 0.0)], 0.0, 0.1, 0.0), "digger"])
		# самосвалы: петля подъезда, установка задним ходом, выезд
		var L: PackedVector2Array = ServiceSpot._loop(F, q0)
		var way: Array = []
		for i: int in range(0, L.size(), maxi(1, L.size() / 14)):
			way.append(Vector3(L[i].x, F.level, L[i].y))
		for i: int in 5:
			if way.size() > 2:
				out.append([_curve(way, r.randf_range(-2.2, 2.2), 0.8, r.randf() * TAU), "truck"])
		for i: int in 3:
			out.append([_curve([q0, g.call(-22.0, 8.0), g.call(-10.0, 21.0), g.call(3.0, 20.0), g.call(6.0, 11.0)], r.randf_range(-2.0, 2.0), 0.7, r.randf() * TAU), "truck"])
		for i: int in 3:
			out.append([_curve([q0, g.call(-30.0, -14.0), g.call(-20.0, 24.0), g.call(-34.0, 30.0)], r.randf_range(-5.0, 5.0), 1.6, r.randf() * TAU), "light"])
	# отвал: бульдозер челноком к бровке, самосвалы разворачиваются и подают назад
	for i: int in 26:
		var x: float = -580.0 + i * 9.2 + r.randf_range(-1.5, 1.5)
		var zc: float = m.dump_crest_z(x)
		out.append([_curve([Vector3(x, 42.0, zc + 34.0), Vector3(x + r.randf_range(-1.0, 1.0), 42.0, zc + 18.0), Vector3(x, 42.0, zc + 4.5)], 0.0, 0.2, 0.0), "dozer"])
		if i % 2 == 0:
			var e: float = r.randf_range(-6.0, 6.0)
			out.append([_curve([Vector3(x + 46.0, 42.0, -780.0), Vector3(x + 18.0, 42.0, -786.0), Vector3(x + 2.0, 42.0, -794.0), Vector3(x - 6.0, 42.0, -804.0 + e * 0.3)], r.randf_range(-1.5, 1.5), 0.6, r.randf() * TAU), "truck"])
			out.append([_curve([Vector3(x - 6.0, 42.0, -803.0 + e * 0.3), Vector3(x - 1.0, 42.0, -812.0), Vector3(x, 42.0, zc + 8.0)], 0.0, 0.4, 0.0), "truck"])
	return out
