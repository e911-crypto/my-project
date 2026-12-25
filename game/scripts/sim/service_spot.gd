class_name ServiceSpot
extends RefCounted
## Где встать служебной машине. Замечание заказчика 25.12.2026: Урал-ПРМ стоял на гребне между двумя дорогами — место было задано
## сдвигом от узла, рельеф под ним не проверялся. Теперь место ищется: ровная площадка со стороной 16 м, не ближе 8 м к бровке и откосу,
## в стороне от петли самосвалов и вне круга поворота экскаватора, а подъезд к ней от узла тоже идёт по ровному.

const HALF: float = 8.0          # полуширина проверяемой площадки, м
const TOL: float = 0.7           # перепад на площадке и на подъезде, м
const LOOP_GAP: float = 9.0      # до оси петли самосвалов: половина HD785 (3,4 м) + половина Урала (1,3 м) + запас
const SWING: float = 17.0        # вылет PC1250 на уровне стоянки 15,3 м (каталог) + запас

## Место у экскаватора: чем ближе к машине и дальше от петли, тем лучше. INF — места нет, обслуживание откладывается
static func at_face(F: Dictionary) -> Vector3:
	var E: Vector3 = F.E
	var level: float = F.level
	var q: Vector3 = Vector3(F.Q.x, level, F.Q.z)
	var L: PackedVector2Array = _loop(F, q)
	var best: Vector3 = Vector3.INF
	var score: float = INF
	for a: int in range(-60, 8, 3):
		for b: int in range(-45, 61, 3):
			var p: Vector3 = E + (F.f as Vector3) * a + (F.s as Vector3) * b
			p.y = level
			var d: float = Vector2(a, b).length()
			if d < SWING or d > 60.0:
				continue
			var c: float = _to_loop(L, Vector2(p.x, p.z))
			var sc: float = d + maxf(0.0, 14.0 - c) * 2.0 + (15.0 if a > -6 else 0.0)
			if c < LOOP_GAP or sc >= score or not flat(p, level) or not way(q, p, level):
				continue
			best = p
			score = sc
	return best

## Ближайшее к желаемой точке ровное место вне дороги (стоянка у склада, у съезда, у РМУ)
static func near(want: Vector3, from: Vector3) -> Vector3:
	for r: int in range(0, 46, 3):
		var n: int = maxi(1, r * 2)
		for i: int in n:
			var w: float = TAU * i / n
			var p: Vector3 = want + Vector3(sin(w), 0.0, cos(w)) * r
			var level: float = G.world.terrain.height_at(p.x, p.z)
			if _road(p) or not flat(p, level, 4.0) or not way(from, p, level):
				continue
			return Vector3(p.x, level, p.z)
	return Vector3.INF

static func flat(p: Vector3, level: float, half: float = HALF) -> bool:
	var x: float = -half
	while x <= half:
		var z: float = -half
		while z <= half:
			if absf(G.world.terrain.height_at(p.x + x, p.z + z) - level) > TOL:
				return false
			z += 2.0
		x += 2.0
	return true

## Прямая от узла дороги: без ям и уступов (плавный общий уклон допустим)
static func way(a: Vector3, b: Vector3, level: float) -> bool:
	var n: int = maxi(2, int(a.distance_to(b) / 3.0))
	var y0: float = G.world.terrain.height_at(a.x, a.z)
	for i: int in n + 1:
		var k: float = float(i) / n
		var p: Vector3 = a.lerp(b, k)
		if absf(G.world.terrain.height_at(p.x, p.z) - lerpf(y0, level, k)) > TOL + 0.1:
			return false
	return true

## Дорога с запасом на полмашины: стоянка не занимает полосу
static func _road(p: Vector3) -> bool:
	for o: Vector2 in [Vector2.ZERO, Vector2(4, 0), Vector2(-4, 0), Vector2(0, 4), Vector2(0, -4)]:
		if G.world.roads.lift_at(p.x + o.x, p.z + o.y) > 0.0:
			return true
	return false

## Путь самосвала у забоя: узел → карман ожидания → петля → под погрузку → выезд → узел
static func _loop(F: Dictionary, q: Vector3) -> PackedVector2Array:
	var L: PackedVector2Array = PackedVector2Array([Vector2(q.x, q.z)])
	for w: Array in [F.wait_route, F.uturn, [F.spot, F.exit_pt, q]]:
		for p: Vector3 in w:
			L.append(Vector2(p.x, p.z))
	return L

static func _to_loop(L: PackedVector2Array, p: Vector2) -> float:
	var d: float = INF
	for i: int in range(1, L.size()):
		d = minf(d, Geometry2D.get_closest_point_to_segment(p, L[i - 1], L[i]).distance_to(p))
	return d
