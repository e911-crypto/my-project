class_name RoadIri
extends RefCounted
## Ровность дорог: международный индекс IRI, м/км, по модели «четверть автомобиля» (Sayers, «золотая машина»: K1 = 653, K2 = 63,3, µ = 0,15, C = 6,0; 80 км/ч).
## Меряется то, что видно и по чему едут колёса: Roads.lift_at + рельеф вдоль левой колеи. Ориентиры: новый асфальт 1–2, городской 3–5, щебёночная карьерная 6–12.
const DX: float = 0.25
const V: float = 80.0 / 3.6

static func run(m: Node, _a: Array) -> void:
	var R: Roads = m.roads
	var T: Terrain = m.terrain
	var sum: Dictionary = {}
	for e: Dictionary in R.edges:
		if float(e.len) < 60.0:
			continue
		var h: PackedFloat32Array = PackedFloat32Array()
		var g: PackedFloat32Array = PackedFloat32Array()      # один рельеф, без полотна: сколько тряски даёт он сам
		var off: float = float(e.w) * 0.5 * 0.28
		var s: float = 12.0
		var lo: float = 9.0
		var hi: float = -9.0
		while s < float(e.len) - 12.0:
			var q: Array = R._at(e, s)
			var x: float = q[0].x - q[1].y * off
			var z: float = q[0].z + q[1].x * off
			var up: float = R.lift_at(x, z)
			lo = minf(lo, up)
			hi = maxf(hi, up)
			h.append(T.height_at(x, z) + up)
			g.append(T.height_at(x, z))
			s += DX
		var v: float = iri(h)
		var kind: String = "асфальт" if TownGround.paved(e) else "щебень"
		if not sum.has(kind):
			sum[kind] = Vector3(0.0, 0.0, -INF)
		sum[kind] = Vector3(sum[kind].x + v * h.size() * DX, sum[kind].y + h.size() * DX, maxf(sum[kind].z, hi))
		print("IRI %s %s–%s: %.1f м/км (рельеф %.1f), длина %.0f м, полотно над рельефом %.3f…%.3f м" % [kind, e.a, e.b, v, iri(g), h.size() * DX, lo, hi])
	for k: String in sum:
		print("ИТОГ IRI %s: %.1f м/км на %.0f м" % [k, sum[k].x / sum[k].y, sum[k].y])

static func iri(h: PackedFloat32Array) -> float:
	var y: PackedFloat32Array = PackedFloat32Array()      # скользящее среднее 250 мм — пятно контакта шины
	for i: int in h.size():
		y.append((h[i] + h[mini(i + 1, h.size() - 1)]) * 0.5)
	if y.size() < 50:
		return 0.0
	var g: float = (y[mini(44, y.size() - 1)] - y[0]) / (44.0 * DX)
	var zs: float = 0.0
	var vs: float = g * V
	var zu: float = 0.0
	var vu: float = g * V
	var sum: float = 0.0
	var dt: float = DX / V / 20.0
	for i: int in range(1, y.size()):
		for k: int in 20:
			var p: float = lerpf(y[i - 1], y[i], (k + 1) / 20.0) - y[0]
			var f: float = 63.3 * (zu - zs) + 6.0 * (vu - vs)
			vs += f * dt
			vu += (653.0 * (p - zu) - f) / 0.15 * dt
			zs += vs * dt
			zu += vu * dt
			sum += absf(vs - vu) * dt
	return sum / ((y.size() - 1) * DX) * 1000.0
