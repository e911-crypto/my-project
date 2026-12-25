class_name PitGrowth
extends RefCounted
## Карьер растёт. Каждый массовый взрыв вынимает из уступа блок: 34 м по фронту, вглубь — столько, чтобы объём целика равнялся
## массе развала. Блоки берутся по очереди вдоль фронта, поэтому уступ отступает ровной стенкой, а не щелью. Если до верхнего
## уступа остаётся меньше предохранительной бермы, вместе с блоком разносится и он: борт карьера уходит наружу.
## Экскаватор, место погрузки, петля самосвалов и развал переезжают вслед за забоем.
## Высота уступа 12 м — проект карьера (Layout.PIT). Угол рабочего откоса ≤ 80° — Правила РК (приказ № 352, п. 1719); здесь 75°.
## ОЦЕНКА: ширина блока, берма 8 м, плотность целика 2,6 т/м³, разрыхление взорванной скалы 1,4.

const W: float = 34.0               # ширина блока по фронту, м
const RHO: float = 2.6              # порода в целике, т/м³
const SWELL: float = 1.4            # взорванная порода занимает в 1,4 раза больше места
const BENCH: float = 12.0
const FACE_K: float = 3.73          # tg 75°
const BERM: float = 8.0
const REACH: float = 35.0           # от оси экскаватора до новой подошвы: 5 м до развала, 29 м развала, 1 м зазор
const PANELS: Array[float] = [0.0, -17.0, 17.0, -34.0, 34.0, -51.0, 51.0, -68.0, 68.0]
const ROAD_GAP: float = 9.0         # целик до дороги, м

## Высота борта над подошвой на расстоянии u от неё: откос — берма — откос
static func prof(u: float) -> float:
	if u <= 0.0:
		return 0.0
	var step: float = BENCH / FACE_K + BERM
	var n: float = floorf(u / step)
	return n * BENCH + minf(BENCH, (u - n * step) * FACE_K)

## Подошва уступа в полосе p: расстояние от исходного места экскаватора по направлению забоя
static func toe(F: Dictionary, p: float) -> float:
	var T: Terrain = G.world.terrain
	var fa: float = -6.0
	while fa < 160.0:
		var up: int = 0
		for i: int in 7:
			var q: Vector3 = _at(F, fa, p + (float(i) - 3.0) * 4.0)
			if T.height_at(q.x, q.z) > float(F.level) + 2.5:
				up += 1
		if up >= 4:
			return fa
		fa += 1.0
	return INF

static func _at(F: Dictionary, fa: float, sa: float) -> Vector3:
	return (F.E0 as Vector3) + (F.f as Vector3) * fa + (F.s as Vector3) * sa

## Что будет вынуто, если подошву полосы p отодвинуть до t: объём целика, м³. Вместе с блоком подчищается площадка под петлю самосвала.
## Дорога на пути или ближе 9 м — блок не берётся
static func _measure(F: Dictionary, p: float, t: float, cut := false) -> Dictionary:
	var T: Terrain = G.world.terrain
	var o: Vector3 = _at(F, t, p)
	var f: Vector3 = F.f
	var s: Vector3 = F.s
	var level: float = F.level
	var out: Dictionary = {"v": 0.0, "road": false, "box": Rect2()}
	const R: float = 116.0
	var i0: int = maxi(2, int((o.x - R - Layout.WORLD_MIN) / Terrain.RES))
	var i1: int = mini(T.n - 3, int((o.x + R - Layout.WORLD_MIN) / Terrain.RES))
	var j0: int = maxi(2, int((o.z - R - Layout.WORLD_MIN) / Terrain.RES))
	var j1: int = mini(T.n - 3, int((o.z + R - Layout.WORLD_MIN) / Terrain.RES))
	for j: int in range(j0, j1 + 1):
		var z: float = Layout.WORLD_MIN + j * Terrain.RES
		for i: int in range(i0, i1 + 1):
			var k: int = j * T.n + i
			var y: float = T.h[k]
			if y <= level + 0.3:
				continue
			var x: float = Layout.WORLD_MIN + i * Terrain.RES
			var fa: float = (x - o.x) * f.x + (z - o.z) * f.z
			var sa: float = (x - o.x) * s.x + (z - o.z) * s.z
			var u: float = Vector2(maxf(0.0, maxf(fa, -27.0 - fa)), maxf(0.0, absf(sa) - W * 0.5)).length()
			u = minf(u, Vector2(maxf(0.0, maxf(fa + 33.0, -74.0 - fa)), maxf(0.0, maxf(-6.0 - sa, sa - 42.0))).length())
			var lim: float = level + prof(u)
			var road: bool = false
			if u < ROAD_GAP or y > lim + 0.3:
				road = y > level + 2.0 and (T.zone[k] == 3 or G.world.roads.lift_at(x, z) > 0.0)
			if road:
				out.road = true
			if y <= lim + 0.3:
				continue
			var y1: float = minf(y, lim + T.noise2.get_noise_2d(x * 2.0, z * 2.0) * (0.35 if u <= 0.0 else 0.9))
			out.v += (y - y1) * Terrain.RES * Terrain.RES
			if cut:
				T.h[k] = y1
				if T.zone[k] == 0:
					T.zone[k] = 1
				var c: Rect2 = Rect2(x, z, 0.1, 0.1)
				out.box = c if (out.box as Rect2).size == Vector2.ZERO else (out.box as Rect2).merge(c)
	return out

## Нет ли под площадкой провала (бровка нижнего уступа): подсыпать нечем
static func _room(F: Dictionary, p: float, t: float) -> bool:
	var T: Terrain = G.world.terrain
	var bad: int = 0
	var all: int = 0
	var a: float = -39.0
	while a <= 2.0:
		var b: float = -4.0
		while b <= 42.0:
			var q: Vector3 = _at(F, t - REACH + a, p + b)
			all += 1
			if float(F.level) - T.height_at(q.x, q.z) > 1.6:
				bad += 1
			b += 4.0
		a += 4.0
	return bad * 25 <= all

## Следующий блок забоя: полоса, которая отстала от соседних, если есть место для техники и целик до дороги. Пусто — забой отработан
static func next(F: Dictionary, need: float) -> Dictionary:
	var L: Array = []
	for p: float in PANELS:
		var t0: float = toe(F, p)
		if t0 != INF:
			L.append([t0 + absf(p - float(F.p)) * 0.02, p, t0])
	L.sort_custom(func(a: Array, b: Array) -> bool: return a[0] < b[0])
	for q: Array in L:
		var lo: float = q[2]
		var hi: float = lo + 26.0
		for i: int in 6:
			var m: float = (lo + hi) * 0.5
			if float(_measure(F, q[1], m).v) < need:
				lo = m
			else:
				hi = m
		var r: Dictionary = _measure(F, q[1], hi)
		if not r.road and r.v > need * 0.6 and r.v < need * 1.9 and _room(F, q[1], hi):
			return {"p": q[1], "t0": q[2], "t": hi, "v": r.v}
		if G.world.args.has("growlog"):
			print("РОСТ: ", F.id, " полоса ", q[1], " подошва ", snappedf(q[2], 0.1), " → ", snappedf(hi, 0.1), " не берётся: дорога ", r.road, ", объём ", int(r.v), ", площадка ", _room(F, q[1], hi))
	return {}

## Взрыв: блок вынут из массива, забой — у новой подошвы
static func apply(F: Dictionary, c: Dictionary) -> float:
	var r: Dictionary = _measure(F, c.p, c.t, true)
	var T: Terrain = G.world.terrain
	var b: Rect2 = r.box
	F.p = c.p
	F.a = float(c.t) - REACH
	F.n = int(F.n) + 1
	if b.size != Vector2.ZERO:
		T._mark_dirty(b.position.x, b.position.y, b.end.x, b.end.y)
		T.refresh()
		if SpillWorld.get_me() != null:
			SpillWorld.get_me().rebase(b)
	var m: Mining = G.world.mining
	m.pit_m3 += float(r.v)
	m.place(F)
	F.pile.max_t = float(r.v) * RHO
	F.pile.grow_to(float(r.v) * SWELL)
	F.pile.global_position = m.pile_at(F)
	F.pile.refill()
	WorkPads.publish(m.faces)
	LightMast.follow(F)
	return r.v

## Стенд: N взрывов подряд, печать каждого блока
static func stand(F: Dictionary, n: int) -> void:
	if F.is_empty():
		return
	for i: int in n:
		var t0: int = Time.get_ticks_msec()
		var c: Dictionary = next(F, BlastService.BLOCK_M3)
		var t1: int = Time.get_ticks_msec()
		if c.is_empty():
			print("РОСТ ", F.id, ": блок ", i + 1, " не берётся")
			return
		if F.ex != null:
			F.ex.rebase()
		var v: float = apply(F, c)
		if F.ex != null:
			F.ex.global_position = G.world.mining._gy(F.E)
		print("РОСТ ", F.id, ": блок ", i + 1, " полоса ", c.p, ", подошва ", snappedf(c.t0, 0.1), " → ", snappedf(c.t, 0.1), " м, ", int(v), " м³, развал ", int(F.pile.heap.volume), " м³ насыпью, ", int(F.pile.max_t), " т; поиск ", t1 - t0, " мс, выемка ", Time.get_ticks_msec() - t1, " мс, экскаватор ", (F.E as Vector3).round())

## После загрузки: рельеф уже восстановлен, техника забоя встаёт на своё место
static func restore(F: Dictionary, q: Array) -> void:
	F.a = float(q[0])
	F.p = float(q[1])
	F.n = int(q[2])
	F.pile.max_t = float(q[3])
	F.pile.grow_to(F.pile.max_t / RHO * SWELL)
	var ex: Excavator = F.ex
	if ex != null and is_instance_valid(ex):
		ex.rebase()
	G.world.mining.place(F)
	F.pile.global_position = G.world.mining.pile_at(F)
	F.pile._drawn = -1.0
	if ex != null and is_instance_valid(ex):
		ex.global_position = G.world.mining._gy(F.E)

## Точки скважин: по кровле блока, рядами, шаг до 7 м, не ближе 3 м к бровке
static func holes(F: Dictionary, c: Dictionary, n: int) -> Array:
	var T: Terrain = G.world.terrain
	var out: Array = []
	var d: float = float(c.t) - float(c.t0)
	var rows: int = maxi(1, int(d / 7.0) + 1)
	var gap: float = (d - 4.0) / maxf(1.0, rows - 1.0)
	for i: int in n:
		var row: int = i % rows
		var col: int = i / rows
		var cols: int = maxi(1, int(ceilf(float(n) / rows)))
		var q: Vector3 = _at(F, float(c.t0) + 6.2 + row * gap, float(c.p) + (float(col) - (cols - 1) * 0.5) * minf(7.0, W / cols))
		out.append(Vector3(q.x, T.height_at(q.x, q.z), q.z))
	return out

## Середина блока на кровле — туда смотрят оцепление и взрыв
static func centre(F: Dictionary, c: Dictionary) -> Vector3:
	var q: Vector3 = _at(F, (float(c.t0) + float(c.t)) * 0.5 + 2.0, c.p)
	q.y = G.world.terrain.height_at(q.x, q.z)
	return q

## Дорога бурового станка на кровлю блока: спиральным съездом до отметки верхнего уступа, дальше по берме этого уступа.
## Берма — кольцо на своей отметке, съезд пересекает каждую (Layout.ramp_point)
static func rig_route(F: Dictionary, to: Vector3) -> Array:
	var P: Dictionary = Layout.PIT
	var out: Array = []
	var t1: float = clampf(-(float(F.level) + BENCH) / Layout.depth(), 0.0, 1.0)
	var n: int = maxi(2, int(t1 * 40.0))
	for i: int in range(1, n + 1):
		out.append(G.world._gy(Layout.ramp_point(t1 * i / n)))
	var th0: float = -t1 * Layout.SPAN
	var e0: float = 1.0 - (1.0 - float(P.floor_e)) * t1
	var d: Vector2 = Vector2((to.x - P.cx) / P.rx, (to.z - P.cz) / P.rz)
	var turn: float = wrapf(d.angle() - th0, -PI, PI)
	var m: int = maxi(3, int(absf(turn) * 12.0))
	for i: int in range(1, m):
		var k: float = float(i) / m
		out.append(_on_berm(Layout.pit_pt(lerpf(e0, d.length(), k), th0 + turn * k), float(F.level) + BENCH))
	return out

## Ближайшая к точке ровная полоса бермы на отметке y: поиск поперёк борта
static func _on_berm(p: Vector3, y: float) -> Vector3:
	var T: Terrain = G.world.terrain
	var r: Vector3 = Vector3(p.x - Layout.PIT.cx, 0.0, p.z - Layout.PIT.cz).normalized()
	var best: Vector3 = p
	var low: float = INF
	for i: int in range(-10, 11):
		var q: Vector3 = p + r * (i * 2.0)
		var bad: float = 0.0
		for j: int in range(-2, 3):
			var w: Vector3 = q + r * (j * 2.0)
			bad += absf(T.height_at(w.x, w.z) - y)
		bad += absf(i) * 0.05
		if bad < low:
			low = bad
			best = q
	return G.world._gy(best)
