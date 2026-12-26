class_name RoadDents
extends RefCounted
## Выбоины и просевшие участки колеи на технологических дорогах (замечание заказчика 25.12.2026: «где колея, просадки, лужи»).
## Пишутся в сетку живого грунта: колёса их чувствуют (WheelFeel), в дождь в них стоит вода, автогрейдер их срезает и засыпает ножом.
## Частота и глубина — ОЦЕНКА: глубже у забоя и отвала, где машины гружёные и грунт сырой.

static func lay(sf: SoilField) -> int:
	var R: Roads = G.world.roads
	var r: RandomNumberGenerator = RandomNumberGenerator.new()
	r.seed = 6173
	var n: int = 0
	for e: Dictionary in R.edges:
		if TownGround.paved(e) or float(e.w) < 9.0 or not R._cums.has(e.id):
			continue
		var L: float = e.len
		var s: float = 14.0
		while s < L - 12.0:
			var q: Array = R._at(e, s)
			var p: Vector3 = q[0]
			var d: Vector2 = q[1]
			var f: Vector3 = Vector3(d.x, 0.0, d.y)
			var side: Vector3 = Vector3(-d.y, 0.0, d.x)
			var hard_k: float = 1.35 if p.y < -20.0 or p.z < -600.0 else 1.0
			var sg: float = -1.0 if r.randf() < 0.5 else 1.0
			var track: float = float(e.w) * 0.5 * (0.28 if r.randf() < 0.5 else 0.66) * sg
			if TownGround.zone(p.x, p.z):
				s += 10.0
				continue
			var k: float = r.randf()
			if k < 0.40:                                   # просевшая колея
				var len_: float = r.randf_range(7.0, 20.0)
				_sag(sf, r, p + side * track, f, side, len_, r.randf_range(0.42, 0.62), r.randf_range(0.035, 0.085) * hard_k)
				n += 1
			else:                                          # выбоины, часто по две-три подряд
				for i: int in r.randi_range(1, 3):
					var c: Vector3 = p + side * (track + r.randf_range(-0.5, 0.5)) + f * i * r.randf_range(1.1, 2.6)
					_hole(sf, r, c, f, side, r.randf_range(0.30, 0.85), r.randf_range(0.22, 0.55), r.randf_range(0.04, 0.11) * hard_k)
					n += 1
			s += r.randf_range(16.0, 46.0)
		n += _wash_ends(sf, r, e)
	return n

## Гребёнка (стиральная доска): поперечные валики в колеях там, где тормозят и разгоняются, — перед перекрёстками.
## Рождается сама от подпрыгивания колёс на сухом зернистом грунте; шаг 0,6–1,0 м, перепад 2–4,5 см — ОЦЕНКА по дорогам с лёгкими и средними машинами (растёт со скоростью проезда).
static func _wash_ends(sf: SoilField, r: RandomNumberGenerator, e: Dictionary) -> int:
	var R: Roads = G.world.roads
	var n: int = 0
	var L: float = e.len
	for end: int in 2:
		if R.adj[e.b if end == 1 else e.a].size() < 3 or L < 70.0 or r.randf() < 0.25:
			continue
		var len_: float = minf(r.randf_range(22.0, 46.0), L * 0.4)
		var from: float = r.randf_range(9.0, 14.0)
		for sg: float in [-1.0, 1.0]:
			if r.randf() < 0.3:
				continue
			for tr: float in [0.28, 0.66]:                 # обе колеи полосы: сдвиг фазы у левых и правых колёс небольшой
				var ph: float = r.randf() * TAU
				var half: float = r.randf_range(0.55, 0.85)
				var amp: float = r.randf_range(0.010, 0.022) * (1.0 if tr < 0.5 else 0.8)
				var lam: float = r.randf_range(0.62, 0.95)
				var s: float = 0.0
				while s <= len_:
					var at: float = from + s if end == 0 else L - from - s
					var q: Array = R._at(e, at)
					var d: Vector2 = q[1]
					var p: Vector3 = q[0]
					if TownGround.zone(p.x, p.z):
						s += SoilField.C
						continue
					var side: Vector3 = Vector3(-d.y, 0.0, d.x)
					var env: float = smoothstep(0.0, 5.0, s) * (1.0 - smoothstep(len_ * 0.55, len_, s)) * (0.75 + 0.25 * sin(s * 0.7 + ph))
					var w: float = -half * 1.25
					while w <= half * 1.25:
						var a: float = TAU * s / lam + ph + 0.9 * sin(s * 0.21 + ph) + 0.55 * sin(w * 2.3 + s * 0.4)      # валики не по линейке: изгибаются и сливаются
						var h: float = sin(a) + 0.28 * sin(2.0 * a + 0.9)                                     # пологий подъём, крутой спад
						var k: float = env * (1.0 - smoothstep(0.60, 1.25, absf(w) / half))
						_press(sf, p + side * (float(e.w) * 0.5 * tr * sg + w), amp * k * (h + 0.35))
						w += SoilField.C
					s += SoilField.C * 0.9
				n += 1
	return n

## Петли самосвалов у забоев: две колеи по маршруту, глубже на развороте и у места погрузки, с наплывами по краям.
## Колея HD785 — 4,3 м по наружным парам, ширина пары ≈ 1,3 м; глубина 5–14 см — ОЦЕНКА по сырому полотну забоя.
static func pads(sf: SoilField, faces: Dictionary) -> int:
	var r: RandomNumberGenerator = RandomNumberGenerator.new()
	r.seed = 905
	var n: int = 0
	for F: Dictionary in faces.values():
		if not F.has("Q") or not F.has("uturn"):
			continue
		var L: PackedVector2Array = ServiceSpot._loop(F, Vector3(F.Q.x, F.level, F.Q.z))
		for pass_: int in 3:                               # самосвалы идут не след в след
			var off: float = [0.0, -0.95, 1.15][pass_] + r.randf_range(-0.2, 0.2)
			for i: int in range(1, L.size()):
				var a: Vector2 = L[i - 1]
				var b: Vector2 = L[i]
				var len_: float = a.distance_to(b)
				if len_ < 1.0:
					continue
				var d: Vector2 = (b - a) / len_
				var f: Vector3 = Vector3(d.x, 0.0, d.y)
				var side: Vector3 = Vector3(-d.y, 0.0, d.x)
				var turn: float = 1.25 if len_ < 12.0 else 1.0
				for sd: float in [-1.0, 1.0]:
					var s: float = 0.0
					while s < len_:
						var c: Vector3 = Vector3(a.x, 0.0, a.y) + f * minf(s + 3.0, len_) + side * (sd * 1.95 + off)
						if absf(G.world.terrain.height_at(c.x, c.z) - float(F.level)) < 1.2:
							_sag(sf, r, c, f, side, r.randf_range(6.5, 9.5), r.randf_range(0.50, 0.72), r.randf_range(0.05, 0.11) * turn * (1.0 - 0.22 * pass_))
							n += 1
						s += 5.0
	return n

static func _hole(sf: SoilField, r: RandomNumberGenerator, c: Vector3, f: Vector3, side: Vector3, a: float, b: float, depth: float) -> void:
	var ph: float = r.randf() * TAU
	var R: float = maxf(a, b) * 1.5
	var x: float = -R
	while x <= R:
		var z: float = -R
		while z <= R:
			var u: float = x / a
			var v: float = z / b
			var w: float = atan2(v, u)
			var k: float = sqrt(u * u + v * v) * (1.0 + 0.16 * sin(w * 3.0 + ph) + 0.09 * sin(w * 5.0 - ph * 2.0))
			_press(sf, c + f * x + side * z, depth * (1.0 - smoothstep(0.45, 1.0, k)) - 0.014 * smoothstep(0.95, 1.12, k) * (1.0 - smoothstep(1.12, 1.4, k)))
			z += SoilField.C
		x += SoilField.C

static func _sag(sf: SoilField, r: RandomNumberGenerator, c: Vector3, f: Vector3, side: Vector3, len_: float, half: float, depth: float) -> void:
	var ph: float = r.randf() * TAU
	var s: float = -len_ * 0.5
	while s <= len_ * 0.5:
		var e: float = 1.0 - smoothstep(0.55, 1.0, absf(s) / (len_ * 0.5))
		var o: float = sin(s * 0.35 + ph) * 0.12
		var wv: float = 0.75 + 0.25 * sin(s * 1.9 + ph * 1.7)
		var z: float = -half * 1.6
		while z <= half * 1.6:
			var k: float = absf(z) / half
			_press(sf, c + f * s + side * (z + o), depth * e * wv * (1.0 - smoothstep(0.55, 1.0, k)) - 0.018 * e * smoothstep(0.98, 1.15, k) * (1.0 - smoothstep(1.15, 1.55, k)))
			z += SoilField.C
		s += SoilField.C

## Опустить клетку на h (минус — валик у края)
static func _press(sf: SoilField, p: Vector3, h: float) -> void:
	if absf(h) < 0.001:
		return
	var ix: int = int((p.x + SoilField.W0) / SoilField.C)
	var iz: int = int((p.z + SoilField.W0) / SoilField.C)
	if ix < 1 or iz < 1 or ix > 15998 or iz > 15998:
		return
	var t: SoilField.Tile = sf._tile(ix >> 7, iz >> 7)
	var k: int = ((iz & 127) * SoilField.N + (ix & 127)) * 4
	t.d[k] = minf(t.d[k], -h) if h > 0.0 else maxf(t.d[k], -h)
	t.up = true
