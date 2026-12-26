class_name ShedShell
extends RefCounted
## Наружная оболочка цеха РМУ и склада: сэндвич-панели и стеновой профлист С-21 настоящей геометрией, угловые и оконные нащельники
## на саморезах, цоколь с отливом, отмостка, двускатная кровля с коньком, снегозадержателями, желобами и трубами, вытяжка сварочного
## поста, пожарная лестница, полоса заземления. Прежде стены были ящиками с шумовой «грязью» — издали серые пятна (кадры 172, 175).

const FACE := 0.06            # наружная грань стены от оси каркаса, м
const PITCH := 0.1            # С-21: шаг гофра, м
const AMP := 0.021            # С-21: высота гофра, м

static var _m: Dictionary = {}

static func _mats(gy: float) -> Dictionary:
	if not _m.is_empty() and is_instance_valid(_m["panel"]):
		return _m
	var st: Dictionary = Kit.mats()
	_m["panel"] = TexLib.facade(Color(0.80, 0.81, 0.82), 0, false, gy)
	_m["trim"] = TexLib.facade(Color(0.12, 0.30, 0.55), 2, false, gy)
	_m["steel"] = TexLib.facade(Color(0.40, 0.42, 0.44), 2, false, gy)
	_m["zinc"] = TexLib.facade(Color(0.62, 0.64, 0.65), 2, false, gy)
	for q: Array in [["near", Color(0.70, 0.725, 0.74), PITCH, AMP, 1.0], ["roof", Color(0.10, 0.25, 0.62), 0.2, 0.035, 1.0]]:
		var f: ShaderMaterial = TexLib.facade(q[1], 1, false, gy).duplicate()
		f.set_shader_parameter("pitch", q[2])
		f.set_shader_parameter("amp", q[3])
		f.set_shader_parameter("geo", q[4])
		if G.world != null and G.world.terrain != null:
			G.world.terrain.maps.bind(f)
		_m[q[0]] = f
	var c: StandardMaterial3D = StandardMaterial3D.new()
	c.albedo_color = Color(0.62, 0.61, 0.59)
	c.roughness = 0.9
	_m["conc"] = TexLib.ext_mat(c, "concrete")
	_m["dark"] = st["dark_grey"]
	return _m

## Куски стены L × H без проёмов: [u0, y0, ширина, высота]
static func _cells(L: float, y0: float, y1: float, holes: Array) -> Array:
	var xs: Array = [0.0, L]
	for h: Array in holes:
		xs.append(h[0])
		xs.append(h[1])
	xs.sort()
	var out: Array = []
	for i: int in xs.size() - 1:
		var a: float = xs[i]
		var b: float = xs[i + 1]
		if b - a < 0.01:
			continue
		var y: float = y0
		var cut: Array = holes.filter(func(h: Array) -> bool: return h[0] < b - 0.005 and h[1] > a + 0.005)
		cut.sort_custom(func(p: Array, q: Array) -> bool: return p[2] < q[2])
		for h: Array in cut:
			if h[2] > y + 0.01:
				out.append([a, y, b - a, h[2] - y])
			y = maxf(y, h[3])
		if y1 > y + 0.01:
			out.append([a, y, b - a, y1 - y])
	return out

## Стена: c — середина низа на наружной грани, n — наружу, holes — проёмы [u0, u1, y0, y1] от левого (если смотреть снаружи) края
static func wall(par: Node3D, k: Kit, M: Dictionary, c: Vector3, n: Vector3, L: float, H: float, sheet: bool, holes: Array, base: float, ends: Vector2) -> void:
	var u: Vector3 = Vector3.UP.cross(n)
	var ry: float = atan2(n.x, n.z)
	var o: Vector3 = c - u * L * 0.5
	for q: Array in _cells(L, base, H, holes):
		var p: Vector3 = o + u * (q[0] + q[2] * 0.5) + Vector3.UP * (q[1] + q[3] * 0.5)
		if not sheet:
			k.box(M["panel"], Vector3(q[2], q[3], 0.012), p + n * 0.006, Vector3(0, ry, 0))
			continue
		Cladding.sheet(par, M["near"], p + n * 0.0015, -u, Vector3.DOWN, q[2], q[3], PITCH, AMP)
	var out: float = (AMP if sheet else 0.012) + 0.003
	# окна: обрамление с четырёх сторон и отлив
	for h: Array in holes:
		var m: Vector3 = o + u * (h[0] + h[1]) * 0.5
		var w: float = h[1] - h[0]
		for sd: float in [-1.0, 1.0]:
			k.box(M["trim"], Vector3(0.10, h[3] - h[2] + 0.20, 0.004), m + u * sd * (w * 0.5 + 0.045) + Vector3.UP * (h[2] + h[3]) * 0.5 + n * (out + 0.001), Vector3(0, ry, 0))
			k.box(M["trim"], Vector3(0.004, h[3] - h[2], out + 0.05), m + u * sd * (w * 0.5 - 0.002) + Vector3.UP * (h[2] + h[3]) * 0.5 + n * (out - 0.05) * 0.5, Vector3(0, ry, 0))
			for i: int in 4:
				_screw(k, M, m + u * sd * (w * 0.5 + 0.06) + Vector3.UP * lerpf(h[2] + 0.05, h[3] - 0.05, i / 3.0) + n * (out + 0.003), n)
		k.box(M["trim"], Vector3(w + 0.20, 0.10, 0.004), m + Vector3.UP * (h[3] + 0.045) + n * (out + 0.002), Vector3(0, ry, 0))
		k.box(M["trim"], Vector3(w + 0.16, 0.004, out + 0.10), m + Vector3.UP * (h[2] - 0.006) + n * (out + 0.03) * 0.5, Vector3(0.10, ry, 0))
		k.box(M["trim"], Vector3(w + 0.16, 0.03, 0.004), m + Vector3.UP * (h[2] - 0.026) + n * (out + 0.055), Vector3(0, ry, 0))
	# цоколь, отлив над ним, полоса заземления на держателях
	if base > 0.0:
		k.box(M["conc"], Vector3(L + 0.10, base + 0.35, 0.11), c + Vector3.UP * (base * 0.5 - 0.175) - n * 0.005, Vector3(0, ry, 0))
		k.box(M["trim"], Vector3(L + 0.12, 0.004, 0.10), c + Vector3.UP * (base + 0.016) + n * 0.045, Vector3(0.38, ry, 0))
		k.box(M["trim"], Vector3(L + 0.12, 0.05, 0.004), c + Vector3.UP * (base + 0.055) + n * (out + 0.001), Vector3(0, ry, 0))
		k.box(M["trim"], Vector3(L + 0.12, 0.022, 0.004), c + Vector3.UP * (base - 0.012) + n * 0.092, Vector3(0, ry, 0))
		for i: int in int(L / 0.5):
			_screw(k, M, o + u * (0.25 + i * 0.5) + Vector3.UP * (base + 0.055) + n * (out + 0.003), n)
		# отмостка с уклоном от стены: плиты через 2 м, на углах — стык на ус
		var sg: int = int(ceil(L / 2.0))
		for i: int in sg:
			var a: float = -L * 0.5 + L * i / sg
			var b: float = -L * 0.5 + L * (i + 1) / sg
			_slab(k, M["conc"], c, u, n, a + 0.006, b - 0.006, (a - ends.x if i == 0 else a) + 0.006, (b + ends.y if i == sg - 1 else b) - 0.006)

## Плита отмостки шириной 1 м: a…b — кромка у стены, a2…b2 — наружная кромка
static func _slab(k: Kit, mat: Material, c: Vector3, u: Vector3, n: Vector3, a: float, b: float, a2: float, b2: float) -> void:
	var hi: Vector3 = Vector3.UP * 0.085 + n * 0.02
	var lo: Vector3 = Vector3.UP * 0.035 + n * 1.0
	var d: Vector3 = Vector3.UP * -0.25
	var t: Array = [c + u * a + hi, c + u * b + hi, c + u * b2 + lo, c + u * a2 + lo]
	var V: PackedVector3Array = PackedVector3Array()
	var N: PackedVector3Array = PackedVector3Array()
	var T: PackedVector2Array = PackedVector2Array()
	var I: PackedInt32Array = PackedInt32Array()
	var mid: Vector3 = (t[0] + t[1] + t[2] + t[3]) * 0.25 + d * 0.5
	for f: Array in [[t[0], t[1], t[2], t[3]], [t[3], t[2], t[2] + d, t[3] + d], [t[0], t[3], t[3] + d, t[0] + d], [t[2], t[1], t[1] + d, t[2] + d]]:
		var m: Vector3 = ((f[1] - f[0]) as Vector3).cross(f[2] - f[0]).normalized()
		var out: bool = m.dot((f[0] + f[2]) * 0.5 - mid) > 0.0
		var o: int = V.size()
		for q: Vector3 in f:
			V.append(q)
			N.append(m if out else -m)
			T.append(Vector2(q.dot(u), q.dot(n)) * 0.5)
		for q: int in ([0, 2, 1, 0, 3, 2] if out else [0, 1, 2, 0, 2, 3]):
			I.append(o + q)
	var A: Array = []
	A.resize(Mesh.ARRAY_MAX)
	A[Mesh.ARRAY_VERTEX] = V
	A[Mesh.ARRAY_NORMAL] = N
	A[Mesh.ARRAY_TEX_UV] = T
	A[Mesh.ARRAY_INDEX] = I
	k._append(mat, A, Transform3D.IDENTITY)

static func _screw(k: Kit, M: Dictionary, p: Vector3, n: Vector3) -> void:
	k.cyl(M["zinc"], 0.0065, 0.0065, 0.004, p + n * 0.002, Basis(Quaternion(Vector3.UP, n)).get_euler(), 6)

## Угловой нащельник: две полки, саморезы через 0,45 м
static func corner(k: Kit, M: Dictionary, p: Vector3, nx: float, nz: float, y0: float, y1: float, out: float) -> void:
	var w: float = 0.14
	k.box(M["trim"], Vector3(0.004, y1 - y0, w), p + Vector3(nx * (out + 0.002), (y0 + y1) * 0.5, nz * (out - w * 0.5 + 0.004)))
	k.box(M["trim"], Vector3(w, y1 - y0, 0.004), p + Vector3(nx * (out - w * 0.5 + 0.004), (y0 + y1) * 0.5, nz * (out + 0.002)))
	for i: int in int((y1 - y0) / 0.45):
		var y: float = y0 + 0.2 + i * 0.45
		_screw(k, M, p + Vector3(nx * (out + 0.004), y, nz * (out - w + 0.03)), Vector3(nx, 0, 0))
		_screw(k, M, p + Vector3(nx * (out - w + 0.03), y, nz * (out + 0.004)), Vector3(0, 0, nz))

## Двускатная кровля с коньком вдоль x: c — середина на уровне верха стен, W × D — план по осям, top — высота дна листа в коньке над стеной
static func roof(par: Node3D, k: Kit, M: Dictionary, c: Vector3, W: float, D: float, pitch: float, top: float, ov: float, gy: float, front_pipes: bool) -> void:
	var half: float = D * 0.5 + FACE + ov
	var lu: float = W + (FACE + ov) * 2.0
	var tp: float = tan(pitch)
	for sd: float in [-1.0, 1.0]:
		var v: Vector3 = Vector3(0, -sin(pitch), sd * cos(pitch))
		var n: Vector3 = Vector3(0, cos(pitch), sd * sin(pitch))
		var mid: Vector3 = c + Vector3(0, top - half * 0.5 * tp, sd * half * 0.5)
		var lv: float = half / cos(pitch)
		Cladding.sheet(par, M["roof"], mid, Vector3.RIGHT, v, lu, lv)
		k.box(M["zinc"], Vector3(lu - 0.02, 0.03, lv - 0.02), mid - n * 0.022, Vector3(sd * pitch, 0, 0))      # обрешётка с подшивкой свеса
		for e: float in [-1.0, 1.0]:      # ветровая планка: щека и полка поверх гребней
			k.box(M["trim"], Vector3(0.004, 0.19, lv + 0.03), mid + Vector3(e * (lu * 0.5 + 0.012), 0, 0) - n * 0.045, Vector3(sd * pitch, 0, 0))
			k.box(M["trim"], Vector3(0.13, 0.004, lv + 0.03), mid + Vector3(e * (lu * 0.5 - 0.052), 0, 0) + n * 0.040, Vector3(sd * pitch, 0, 0))
		k.box(M["trim"], Vector3(lu, 0.12, 0.004), c + Vector3(0, top - half * tp - 0.075, sd * (half - 0.012)))      # лобовая доска
		var ge: Vector3 = mid + v * (lv * 0.5 - 0.65) + n * 0.036
		Cladding.snow_guard(k, M["trim"], ge - Vector3(lu * 0.5 - 0.15, 0, 0), ge + Vector3(lu * 0.5 - 0.15, 0, 0), n, v)
		# желоб на крюках и трубы по углам
		var gz: Vector3 = c + Vector3(0, top - half * tp - 0.06, sd * (half + 0.062))
		k.box(M["trim"], Vector3(lu, 0.004, 0.12), gz + Vector3(0, -0.055, 0))
		for w2: float in [-1.0, 1.0]:
			k.box(M["trim"], Vector3(lu, 0.11, 0.004), gz + Vector3(0, 0, w2 * 0.06))
			k.box(M["trim"], Vector3(0.004, 0.11, 0.12), gz + Vector3(w2 * lu * 0.5, 0, 0))
		k.tube(M["trim"], [gz + Vector3(-lu * 0.5, 0.055, sd * 0.062), gz + Vector3(lu * 0.5, 0.055, sd * 0.062)], 0.008, 8)      # завальцованный край
		for i: int in int(lu / 0.7):
			k.box(M["zinc"], Vector3(0.022, 0.004, 0.14), gz + Vector3(-lu * 0.5 + 0.3 + i * 0.7, 0.056, 0))
		if sd < 0.0 and not front_pipes:
			RainFx.outlet(gz + Vector3(lu * 0.5, -0.05, 0), Vector3(0.7, -1, 0), lu * half)
		for e: float in [-1.0, 1.0]:
			var x: float = e * (W * 0.5 - 0.32)
			var wz: float = sd * (D * 0.5 + FACE + 0.105)
			var a: Vector3 = Vector3(c.x + x, gz.y - 0.05, gz.z)
			var b: Vector3 = Vector3(c.x + x, gz.y - 0.42, c.z + wz)
			var f: Vector3 = Vector3(c.x + x, gy + 0.40, c.z + wz)
			var t: Vector3 = f + Vector3(0, -0.13, sd * 0.16)
			k.chain(M["trim"], [a, a + Vector3(0, -0.10, 0), b, f], [0.05, 0.05, 0.05, 0.05], 16)
			var od: Vector3 = (t - f).normalized()
			var oe: Vector3 = Basis(Quaternion(Vector3.UP, od)).get_euler()
			k.cyl(M["trim"], 0.053, 0.050, f.distance_to(t), (f + t) * 0.5, oe, 20)      # отмёт с открытым концом
			k.cyl(M["dark"], 0.046, 0.046, 0.002, t + od * 0.0005, oe, 20)
			for i: int in int((b.y - f.y) / 1.6) + 1:      # хомуты с шпилькой в стену, раструбы
				var h: Vector3 = Vector3(f.x, f.y + 0.35 + i * 1.6, f.z)
				k.cyl(M["zinc"], 0.054, 0.054, 0.03, h, Vector3.ZERO, 14)
				k.tube(M["zinc"], [h - Vector3(0, 0, sd * 0.05), h - Vector3(0, 0, sd * 0.105)], 0.006, 6)
			RainFx.outlet(t, Vector3(0, -1, sd * 0.7), lu * half * 0.5)
	# конёк: две полки с отгибом
	for sd: float in [-1.0, 1.0]:
		k.box(M["trim"], Vector3(lu + 0.03, 0.004, 0.24), c + Vector3(0, top + 0.040 - 0.115 * tp, sd * 0.115), Vector3(sd * pitch, 0, 0))
	k.tube(M["trim"], [c + Vector3(-lu * 0.5 - 0.015, top + 0.040, 0), c + Vector3(lu * 0.5 + 0.015, top + 0.040, 0)], 0.012, 8)

## Жалюзийная решётка вентиляции
static func louvre(k: Kit, M: Dictionary, p: Vector3, n: Vector3, w: float, h: float) -> void:
	var ry: float = atan2(n.x, n.z)
	var u: Vector3 = Vector3.UP.cross(n)
	k.box(M["dark"], Vector3(w, h, 0.01), p + n * 0.006, Vector3(0, ry, 0))
	for sd: float in [-1.0, 1.0]:
		k.box(M["zinc"], Vector3(0.04, h + 0.06, 0.05), p + u * sd * (w * 0.5 + 0.01) + n * 0.024, Vector3(0, ry, 0))
		k.box(M["zinc"], Vector3(w + 0.06, 0.04, 0.05), p + Vector3.UP * sd * (h * 0.5 + 0.01) + n * 0.024, Vector3(0, ry, 0))
	for i: int in int(h / 0.055):
		k.box(M["zinc"], Vector3(w, 0.003, 0.055), p + Vector3.UP * (-h * 0.5 + 0.03 + i * 0.055) + n * 0.026, Vector3(0.65, ry, 0))

## Пожарная лестница П1-2 на крышу: тетивы, ступени через 0,35 м, ограждение дугами, поручни над карнизом
static func ladder(k: Kit, M: Dictionary, p: Vector3, n: Vector3, y0: float, y1: float) -> void:
	var u: Vector3 = Vector3.UP.cross(n)
	var ry: float = atan2(n.x, n.z)
	var c: Vector3 = p + n * 0.62
	for sd: float in [-1.0, 1.0]:
		k.box(M["steel"], Vector3(0.006, y1 + 1.0 - y0, 0.06), c + u * sd * 0.33 + Vector3.UP * (y0 + y1 + 1.0) * 0.5, Vector3(0, ry, 0))
		k.box(M["steel"], Vector3(0.04, y1 + 1.0 - y0, 0.006), c + u * sd * 0.312 + Vector3.UP * (y0 + y1 + 1.0) * 0.5 + n * 0.028, Vector3(0, ry, 0))
		k.tube(M["steel"], [c + u * sd * 0.33 + Vector3.UP * (y1 + 1.0), c + u * sd * 0.33 + Vector3.UP * (y1 + 1.0) - n * 1.15, c + u * sd * 0.33 + Vector3.UP * (y1 + 0.02) - n * 1.15], 0.016, 10)
		for i: int in 5:      # кронштейны к стене
			var y: float = lerpf(y0 + 0.4, y1 - 0.9, i / 4.0)
			k.box(M["steel"], Vector3(0.05, 0.05, 0.60), c + u * sd * 0.33 + Vector3.UP * y - n * 0.30, Vector3(0, ry, 0))
			k.box(M["steel"], Vector3(0.14, 0.14, 0.008), p + u * sd * 0.33 + Vector3.UP * y + n * 0.018, Vector3(0, ry, 0))
	for i: int in int((y1 - y0) / 0.35) + 1:
		k.tube(M["steel"], [c - u * 0.33 + Vector3.UP * (y0 + 0.1 + i * 0.35), c + u * 0.33 + Vector3.UP * (y0 + 0.1 + i * 0.35)], 0.011, 8)
	var hoops: Array = []
	var y: float = y0 + 2.0
	while y < y1 + 1.0:
		var pts: Array = []
		for j: int in 13:
			var a: float = PI * j / 12.0
			pts.append(c + u * cos(a) * 0.35 + n * (0.10 + sin(a) * 0.62) + Vector3.UP * y)
		pts.push_front(c + u * 0.33 + Vector3.UP * y)
		pts.push_back(c - u * 0.33 + Vector3.UP * y)
		k.tube(M["steel"], pts, 0.010, 6)
		hoops.append(y)
		y += 0.7
	for j: int in [2, 4, 6, 8, 10]:
		var a2: float = PI * j / 12.0
		var q: Vector3 = c + u * cos(a2) * 0.35 + n * (0.10 + sin(a2) * 0.62)
		k.box(M["steel"], Vector3(0.04, hoops[-1] - hoops[0], 0.005), q + Vector3.UP * (hoops[0] + hoops[-1]) * 0.5, Vector3(0, ry + PI * 0.5 - a2, 0))

## Выброс вытяжки: патрубок с фланцем, скошенный колпак, сетка снизу
static func hood(k: Kit, M: Dictionary, p: Vector3, n: Vector3) -> void:
	var ry: float = atan2(n.x, n.z)
	k.box(M["zinc"], Vector3(0.56, 0.56, 0.006), p + n * 0.017, Vector3(0, ry, 0))
	var b: Basis = Basis(Vector3.UP, ry - PI * 0.5) * Basis(Vector3.UP, PI * 0.5)
	k.profile(M["zinc"], PackedVector2Array([Vector2(0.0, -0.22), Vector2(0.40, -0.30), Vector2(0.40, -0.10), Vector2(0.10, 0.24), Vector2(0.0, 0.24)]), 0.44, 0.0, 0.004, Transform3D(b, p + n * 0.018))
	for i: int in 4:
		_screw(k, M, p + n * 0.020 + Vector3.UP * (0.25 if i < 2 else -0.25) + Vector3.UP.cross(n) * (0.25 if i % 2 == 0 else -0.25), n)

## Цех РМУ: o — середина пола, 26 × 18 × 10 м, ворота на север
static func rmu(par: Node3D, o: Vector3) -> void:
	var M: Dictionary = _mats(o.y)
	var k: Kit = Kit.new()
	var hx: float = 13.0 + FACE
	var hz: float = 9.0 + FACE
	wall(par, k, M, o + Vector3(0, 0, hz), Vector3(0, 0, 1), hx * 2.0, 10.0, false, [], 0.42, Vector2(1, 1))
	wall(par, k, M, o + Vector3(-hx, 0, 0), Vector3(-1, 0, 0), hz * 2.0, 10.0, false, [], 0.42, Vector2(0, 1))
	# восточная стена: снаружи левый край — юг; окна кабинетов z 5,0…6,4 и 0,6…2,0
	wall(par, k, M, o + Vector3(hx, 0, 0), Vector3(1, 0, 0), hz * 2.0, 10.0, false, [[hz - 6.4, hz - 5.0, 1.1, 2.5], [hz - 2.0, hz - 0.6, 1.1, 2.5]], 0.42, Vector2(1, 0))
	for q: Array in [[-1.0, 1.0], [1.0, 1.0], [-1.0, -1.0], [1.0, -1.0]]:
		corner(k, M, o + Vector3(q[0] * hx, 0, q[1] * hz), q[0], q[1], 0.44, 9.98, 0.015)
	var tp: float = tan(0.10)
	for e: float in [-1.0, 1.0]:
		k.profile(M["panel"], PackedVector2Array([Vector2(-hz, 0.0), Vector2(hz, 0.0), Vector2(0.0, hz * tp)]), 0.05, 0.0, 0.0, Transform3D(Basis.IDENTITY, o + Vector3(e * (hx - 0.013), 10.0, 0)))
		louvre(k, M, o + Vector3(e * (hx + 0.012), 9.35, 0), Vector3(e, 0, 0), 0.9, 0.6)
	roof(par, k, M, o + Vector3(0, 10.0, 0), 26.0, 18.0, 0.10, hz * tp + 0.055, 0.35, o.y, true)
	hood(k, M, o + Vector3(2.5, 4.72, hz), Vector3(0, 0, 1))
	ladder(k, M, o + Vector3(10.6, 0, hz), Vector3(0, 0, 1), 1.5, 10.0)
	_earth(k, M, o + Vector3(0, 0, hz), 25.0)
	k.build(par)

## Склад: o — середина пола, 32 × 16 × 7 м, ворота на север
static func store(par: Node3D, o: Vector3) -> void:
	var M: Dictionary = _mats(o.y)
	var k: Kit = Kit.new()
	var hx: float = 16.0 + FACE
	var hz: float = 8.0 + FACE
	wall(par, k, M, o + Vector3(0, 0, hz), Vector3(0, 0, 1), hx * 2.0, 7.0, true, [], 0.42, Vector2(1, 1))
	wall(par, k, M, o + Vector3(-hx, 0, 0), Vector3(-1, 0, 0), hz * 2.0, 7.0, true, [], 0.42, Vector2(0, 1))
	wall(par, k, M, o + Vector3(hx, 0, 0), Vector3(1, 0, 0), hz * 2.0, 7.0, true, [], 0.42, Vector2(1, 0))
	for q: Array in [[-1.0, 1.0], [1.0, 1.0], [-1.0, -1.0], [1.0, -1.0]]:
		corner(k, M, o + Vector3(q[0] * hx, 0, q[1] * hz), q[0], q[1], 0.44, 6.98, AMP + 0.004)
	for e: float in [-1.0, 1.0]:      # стык профлиста с панелью фронтона
		k.box(M["trim"], Vector3(0.006, 0.12, hz * 2.0 + 0.04), o + Vector3(e * (hx + AMP + 0.006), 7.0, 0))
		louvre(k, M, o + Vector3(e * (hx + AMP + 0.004), 6.35, 0), Vector3(e, 0, 0), 0.9, 0.6)
	roof(par, k, M, o + Vector3(0, 7.0, 0), 32.0, 16.0, 0.15, 1.245, 0.29, o.y, true)
	_earth(k, M, o + Vector3(0, 0, hz), 31.0)
	k.build(par)

## Полоса заземления 40 × 4 по цоколю: держатели через метр, спуски в грунт с жёлто-зелёными метками
static func _earth(k: Kit, M: Dictionary, c: Vector3, L: float) -> void:
	k.box(M["steel"], Vector3(L, 0.04, 0.004), c + Vector3(0, 0.27, 0.062))
	for i: int in int(L) + 1:
		k.box(M["zinc"], Vector3(0.03, 0.06, 0.014), c + Vector3(-L * 0.5 + i, 0.27, 0.058))
	var ye: Material = TexLib.facade(Color(0.90, 0.74, 0.08), 2, false, c.y)
	var gr: Material = TexLib.facade(Color(0.10, 0.45, 0.18), 2, false, c.y)
	for e: float in [-1.0, 0.0, 1.0]:
		var x: float = e * (L * 0.5 - 0.6)
		k.box(M["steel"], Vector3(0.04, 0.42, 0.004), c + Vector3(x, 0.08, 0.066))
		for i: int in 4:
			k.box(ye if i % 2 == 0 else gr, Vector3(0.042, 0.03, 0.006), c + Vector3(x, 0.24 - i * 0.03, 0.066))
