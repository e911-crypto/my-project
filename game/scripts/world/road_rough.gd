class_name RoadRough
extends RefCounted
## Неровности всех дорог (замечание заказчика 25.12.2026: «вся дорога… бугры, ямки… асфальт в городке также не должен быть идеально ровным»).
## Одна карта высот для всего: по ней строится сетка полотна, на ней стоят колёса (Roads.lift_at), её же читают шейдеры щебня и асфальта.
## Технологическая дорога: волны 20–25 м и бугры 3–8 м; мелкое (выбоины, гребёнка, наплывы) — в сетке живого грунта (RoadDents), его срезает автогрейдер.
## Асфальт городка: волны в миллиметры, просадки у люков и над траншеями, накат колёс, наплывы у остановки.
## Высоты — ОЦЕНКА; проверка — индекс IRI по расчётной модели «четверть автомобиля» (scripts/dev/road_iri.gd).

const N: int = 2001                 # карта мира: шаг 1 м
const W0: float = -1000.0
const TX: float = 96.0              # карта городка: шаг 0,25 м
const TZ: float = 88.0
const TC: float = 0.25
const TW: int = 1296
const TH: int = 656
const CELL: int = 24

## Люки колодцев (x, z) — те же, что ставит SiteProps
const HATCH: Array = [[159.0, 138.9], [201.5, 141.3], [262.0, 138.7], [309.0, 141.4], [211.0, 151.0], [338.8, 190.0]]
## Просевшие траншеи под сетями: [x0, z0, x1, z1, полуширина, глубина]
const TRENCH: Array = [[182.6, 133.0, 184.2, 147.0, 0.75, 0.014], [236.0, 133.0, 235.2, 147.0, 0.60, 0.011], [296.5, 133.0, 297.8, 152.0, 0.80, 0.016], [128.0, 144.0, 129.6, 163.0, 0.70, 0.012], [388.0, 141.0, 387.2, 170.0, 0.65, 0.010]]

static var w: PackedFloat32Array = PackedFloat32Array()
static var t: PackedFloat32Array = PackedFloat32Array()
static var _a: FastNoiseLite
static var _b: FastNoiseLite

static func _noise(sd: int, wave: float, oct: int) -> FastNoiseLite:
	var n: FastNoiseLite = FastNoiseLite.new()
	n.noise_type = FastNoiseLite.TYPE_SIMPLEX_SMOOTH
	n.seed = sd
	n.frequency = 1.0 / wave
	n.fractal_type = FastNoiseLite.FRACTAL_FBM
	n.fractal_octaves = oct
	n.fractal_gain = 0.55
	return n

## Доля асфальта: 0 — щебёночная дорога, 1 — городок
static func town_k(x: float, z: float) -> float:
	var a: float = maxf(absf(x - 219.0) - 121.0, absf(z - 188.5) - 58.5)
	var b: float = maxf(absf(x - 376.0) - 39.0, absf(z - 151.5) - 21.0)
	var c: float = maxf(absf(x - 176.0) - 27.0, absf(z - 111.0) - 21.0)
	return smoothstep(3.0, -1.0, minf(minf(a, b), c))

static func build(R: Roads) -> void:
	var t0: int = Time.get_ticks_msec()
	_a = _noise(41, 24.0, 2)
	_b = _noise(97, 7.0, 2)
	w = PackedFloat32Array()
	w.resize(N * N)
	var cells: Dictionary = {}
	for k: Vector2i in R._lift_hash:
		cells[k] = true
	for P: Array in Layout.PAVED:
		for j: int in range(int(floor((P[1] - 2.0) / CELL)), int(floor((P[3] + 2.0) / CELL)) + 1):
			for i: int in range(int(floor((P[0] - 2.0) / CELL)), int(floor((P[2] + 2.0) / CELL)) + 1):
				cells[Vector2i(i, j)] = true
	var rows: Dictionary = {}                       # полосы карты: потоки не пишут в одни и те же строки
	for k: Vector2i in cells:
		if not rows.has(k.y):
			rows[k.y] = []
		rows[k.y].append(k.x)
	for y: int in rows:
		for x: int in rows[y]:
			_cell(x, y)
	_town()
	if DisplayServer.get_name() != "headless":
		var im: Image = Image.create_from_data(N, N, false, Image.FORMAT_RF, w.to_byte_array())
		im.convert(Image.FORMAT_RH)
		RenderingServer.global_shader_parameter_set("rr_map", _keep(ImageTexture.create_from_image(im)))
	print("неровности дорог: клеток ", cells.size(), ", ", Time.get_ticks_msec() - t0, " мс")

static var _tex: Array = []
static func _keep(x: ImageTexture) -> ImageTexture:
	_tex.append(x)
	return x

static func _cell(cx: int, cz: int) -> void:
	for j: int in range(maxi(cz * CELL + 1000, 0), mini(cz * CELL + CELL + 1001, N)):
		var z: float = j + W0
		for i: int in range(maxi(cx * CELL + 1000, 0), mini(cx * CELL + CELL + 1001, N)):
			var x: float = i + W0
			var k: float = 1.0 - town_k(x, z)
			if k > 0.0:
				w[j * N + i] = haul(x, z) * k * _yard(x, z)

## Технологическая дорога и площадки, м. Вверх больше, чем вниз: россыпь прикатывают буграми, а ямы грейдер засыпает
static func haul(x: float, z: float) -> float:
	var v: float = 0.055 * _a.get_noise_2d(x, z) + 0.045 * _b.get_noise_2d(x, z)
	return 0.012 + (v if v > 0.0 else v * 0.7)

## Площадки (стоянка, склад, АЗС) планируют чаще — там вдвое ровнее
static func _yard(x: float, z: float) -> float:
	for P: Array in Layout.PAVED:
		var d: float = maxf(maxf(P[0] - x, x - P[2]), maxf(P[1] - z, z - P[3]))
		if d < 4.0:
			return lerpf(0.5, 1.0, smoothstep(-2.0, 4.0, d))
	return 1.0

# ---------- асфальт городка ----------
static func _town() -> void:
	t = PackedFloat32Array()
	t.resize(TW * TH)
	var n1: FastNoiseLite = _noise(11, 14.0, 2)
	var n2: FastNoiseLite = _noise(12, 4.5, 2)
	for j: int in TH:
		var z: float = TZ + j * TC
		for i: int in TW:
			var x: float = TX + i * TC
			var k: float = town_k(x, z)
			if k <= 0.0:
				continue
			var h: float = 0.012 * n1.get_noise_2d(x, z) + 0.007 * n2.get_noise_2d(x, z)
			if z > 134.0 and z < 146.2:                # накат: по две полосы на каждую сторону
				var q: float = (absf(absf(absf(z - 140.0) - 2.9) - 0.95)) / 0.45
				h -= 0.006 * exp(-q * q)
			if x > 241.0 and x < 255.0 and z > 144.5 and z < 148.5:                # наплывы у остановки: автобус тормозит на одном месте
				h += 0.005 * sin(x * TAU / 1.6) * smoothstep(241.0, 243.5, x) * smoothstep(255.0, 252.5, x) * smoothstep(148.5, 147.6, z) * smoothstep(144.5, 145.4, z)
			t[j * TW + i] = h * k
	for q: Array in HATCH:                             # обойма люка просела: воронка до 1,5 м, у самой крышки — валик заплаты
		_stamp(Vector2(q[0], q[1]), Vector2(q[0], q[1]), 1.55, 0.020)
	for q: Array in TRENCH:
		_stamp(Vector2(q[0], q[1]), Vector2(q[2], q[3]), q[4], q[5])
	if DisplayServer.get_name() == "headless":
		return
	var im: Image = Image.create_from_data(TW, TH, false, Image.FORMAT_RF, t.to_byte_array())
	var lo: Image = im.duplicate()                     # вода стоит там, где покрытие ниже среднего по округе в 2–3 м
	lo.resize(TW / 10, TH / 10, Image.INTERPOLATE_TRILINEAR)
	lo.resize(TW, TH, Image.INTERPOLATE_CUBIC)
	var L: PackedFloat32Array = lo.get_data().to_float32_array()
	var o: PackedFloat32Array = PackedFloat32Array()
	o.resize(TW * TH * 2)
	for i: int in TW * TH:
		o[i * 2] = t[i]
		o[i * 2 + 1] = L[i] - t[i]
	var im2: Image = Image.create_from_data(TW, TH, false, Image.FORMAT_RGF, o.to_byte_array())
	im2.convert(Image.FORMAT_RGH)
	RenderingServer.global_shader_parameter_set("rr_town", _keep(ImageTexture.create_from_image(im2)))

static func _stamp(a: Vector2, b: Vector2, r: float, depth: float) -> void:
	for j: int in range(int((minf(a.y, b.y) - r - TZ) / TC), int((maxf(a.y, b.y) + r - TZ) / TC) + 1):
		for i: int in range(int((minf(a.x, b.x) - r - TX) / TC), int((maxf(a.x, b.x) + r - TX) / TC) + 1):
			if i < 0 or j < 0 or i >= TW or j >= TH:
				continue
			var p: Vector2 = Vector2(TX + i * TC, TZ + j * TC)
			var d: float = p.distance_to(p if a == b and p == a else Geometry2D.get_closest_point_to_segment(p, a, b)) if a != b else p.distance_to(a)
			t[j * TW + i] -= depth * (1.0 - smoothstep(0.35, 1.0, d / r)) * (0.75 + 0.25 * sin(p.x * 1.3 + p.y * 0.9))

## Высота неровностей в точке, м (к среднему уровню полотна)
static func h(x: float, z: float) -> float:
	if w.is_empty() or absf(x) >= 999.0 or absf(z) >= 999.0:
		return 0.0
	var fx: float = x - W0
	var fz: float = z - W0
	var i: int = int(fx)
	var j: int = int(fz)
	var k: int = j * N + i
	var u: float = fx - i
	var v: float = fz - j
	var o: float = lerpf(lerpf(w[k], w[k + 1], u), lerpf(w[k + N], w[k + N + 1], u), v)
	fx = (x - TX) / TC
	fz = (z - TZ) / TC
	if fx > 0.0 and fz > 0.0 and fx < TW - 1.0 and fz < TH - 1.0:
		i = int(fx)
		j = int(fz)
		k = j * TW + i
		u = fx - i
		v = fz - j
		o += lerpf(lerpf(t[k], t[k + 1], u), lerpf(t[k + TW], t[k + TW + 1], u), v)
	return o

## Уклон неровностей (dh/dx, dh/dz)
static func grad(x: float, z: float) -> Vector2:
	return Vector2(h(x + 0.5, z) - h(x - 0.5, z), h(x, z + 0.5) - h(x, z - 0.5))
