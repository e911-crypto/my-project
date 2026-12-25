class_name FaceDozer
extends RefCounted
## Второй бульдозер держит в порядке рабочие площадки забоев (замечание заказчика 25.12.2026): срезает бугры до отметки площадки, засыпает ямы и
## колеи тем, что несёт нож, сгребает просыпь к навалу. По очереди: забой №1, забой №2, потом рудный штабель.
## Правила РК (приказ № 352, п. 1768): бульдозер и самосвал не работают в одном секторе — на полосу он выходит, когда самосвала рядом нет.

const LANE: float = 3.6            # шаг полос: нож 4,13 м с перекрытием
const FAR_TRUCK: float = 32.0      # ближе этого самосвал — полоса ждёт
const FAR_EX: float = 15.5         # до экскаватора: вылет на уровне стоянки 15,3 м

static var lanes: int = 0          # полос пройдено
static var cut_m3: float = 0.0

static func round_of(a: AuxVehicle, F: Dictionary) -> void:
	a.status = "moving"
	a.status_text = "Едет на планировку забоя " + str(F.id)
	if a.global_position.distance_to(F.E) > 75.0:
		await a.drive_to(F.queue_node, [G.world._gy(F.E + (F.f as Vector3) * -34.0 + (F.s as Vector3) * -4.0)], 2.8)
	if a.global_position.distance_to(F.E) > 90.0 or PitWork._held(a):
		return
	a.status = "work"
	var w: BladeWork = BladeWork.of(a)
	var L: PackedVector2Array = ServiceSpot._loop(F, Vector3(F.Q.x, F.level, F.Q.z))
	var kg: float = w.cut_kg
	for b: int in _order(F):
		if not is_instance_valid(a) or PitWork._held(a) or PitWork._blast_near(a.global_position):
			break
		var S: Array = lane(F, b * LANE)
		if S.is_empty():
			continue
		a.status_text = "Планирует площадку забоя " + str(F.id)
		if not await _clear(a, S, L):
			continue
		w.level = float(F.level) + 0.03
		var back: bool = (a.global_position - (S[0] as Vector3)).dot(a.fwd()) > 0.0
		await w.go([S[0]], 1.8, false, back)
		await w.go([S[1]], 1.0, true)
		lanes += 1
	w.level = NAN
	cut_m3 += (w.cut_kg - kg) / 1000.0 / 1.9
	await w.go([G.world._gy(F.E + (F.f as Vector3) * -40.0 + (F.s as Vector3) * -10.0)], 1.8, false, false)

## Полосы от борта к петле самосвалов: сперва те, где никто не ездит
static func _order(F: Dictionary) -> Array[int]:
	var o: Array[int] = []
	for b: int in range(-6, 13):
		o.append(b)
	o.sort_custom(func(x: int, y: int) -> bool: return absi(x - 2) > absi(y - 2))
	return o

## Полоса вдоль забоя на расстоянии z от экскаватора: [начало, конец]. Берётся только ровный участок, до подошвы навала 5 м
static func lane(F: Dictionary, z: float) -> Array:
	var o: Vector3 = F.E + (F.s as Vector3) * z
	var f: Vector3 = F.f
	var hi: float = -1000.0
	var lo: float = 1000.0
	var a: float = -52.0
	while a <= 14.0:
		var p: Vector3 = o + f * a
		var near: bool = Vector2(a, z).length() < FAR_EX
		if near or absf(G.world.terrain.height_at(p.x, p.z) - float(F.level)) > 1.1 or F.pile != null and p.distance_to(F.pile.global_position) < 24.0:
			if hi > lo + 14.0:
				break
			hi = -1000.0
			lo = 1000.0
		else:
			lo = minf(lo, a)
			hi = maxf(hi, a)
		a += 2.0
	if hi - lo < 14.0:
		return []
	return [G.world._gy(o + f * (lo + 3.0)), G.world._gy(o + f * (hi - 5.0))]

## Самосвал на петле рядом — ждать, но не дольше двух минут: полоса остаётся на следующий круг
static func _clear(a: AuxVehicle, S: Array, L: PackedVector2Array) -> bool:
	var t: float = 0.0
	while t < 120.0:
		var ok: bool = true
		for v: Variant in G.world.vehicles:
			if v is HaulTruck and is_instance_valid(v):
				var q: Vector3 = Geometry3D.get_closest_point_to_segment((v as Node3D).global_position, S[0], S[1])
				if q.distance_to((v as Node3D).global_position) < FAR_TRUCK:
					ok = false
		if ok:
			return true
		a.status_text = "Пропускает самосвал у забоя"
		await a.get_tree().create_timer(3.0, false).timeout
		t += 3.0
	return ServiceSpot._to_loop(L, Vector2(S[0].x, S[0].z)) > 24.0 and ServiceSpot._to_loop(L, Vector2(S[1].x, S[1].z)) > 24.0
