class_name SiteCables
extends Node3D
## Видимая электропроводка площадки: ввод на фасад или выход кабеля из земли → щит → труба, лоток или гофра → прибор.
## Заказчик 25.12.2026: «проводку не только в комнатах, а по всей игре и зданиях, чтобы был виден логичный подвод».
## Числа: кабель из земли защищён трубой на 2 м, пикеты кабельной трассы — на поворотах и через 50 м (ПУЭ, гл. 2.3);
## скобы трубы через 0,8 м; места щитов и трасс — ОЦЕНКА. Каждый запитанный прибор попадает в FED, прибор без питания — в отчёт.

const FAR := 190.0
static var FED: Dictionary = {}
static var _late: Array = []

var T: Terrain
var M: Dictionary
var k: Kit
var _n: int = 0
var report: Array = []


static func start(t: Terrain, root: Node3D) -> SiteCables:
	var s: SiteCables = SiteCables.new()
	s.name = "SiteCables"
	s.T = t
	s.M = Kit.mats()
	root.add_child(s)
	s._go.call_deferred()
	return s


func _go() -> void:
	for i: int in 4:                                        # фасады ищутся лучом: тела зданий должны встать в физику
		await get_tree().physics_frame
	if not is_inside_tree():
		return
	var t0: int = Time.get_ticks_msec()
	SiteCablesPlan.all(self)
	print("проводка площадки: трасс ", _n, ", запитано ", FED.size(), ", ", Time.get_ticks_msec() - t0, " мс", "" if report.is_empty() else "; ЗАМЕЧАНИЯ " + str(report))


# ---------------------------------------------------------------- участок: одна сетка на участок
func area(title: String) -> void:
	flush()
	k = Kit.new()
	set_meta("area", title)


func flush() -> void:
	if k == null:
		return
	var mi: MeshInstance3D = k.build(self)
	if mi != null:
		mi.name = "cable_" + str(get_child_count())
		mi.visibility_range_end = FAR
		mi.visibility_range_end_margin = 20.0
	k = null


func fed(what: String) -> void:
	FED[what] = FED.get(what, 0) + 1


func g(x: float, z: float) -> float:
	return T.height_at(x, z)


## Верх покрытия: плитка и бетон площадок лежат выше грунта — луч сверху
func top(x: float, z: float, from := 3.0) -> float:
	var y: float = g(x, z)
	var q: PhysicsRayQueryParameters3D = PhysicsRayQueryParameters3D.create(Vector3(x, y + from, z), Vector3(x, y - 0.6, z))
	var r: Dictionary = get_world_3d().direct_space_state.intersect_ray(q)
	return y if r.is_empty() else (r.position as Vector3).y


## Фасад: луч из точки a по направлению d; {} — стены нет
func wall(a: Vector3, d: Vector3, far := 12.0) -> Dictionary:
	var q: PhysicsRayQueryParameters3D = PhysicsRayQueryParameters3D.create(a, a + d.normalized() * far)
	var r: Dictionary = get_world_3d().direct_space_state.intersect_ray(q)
	if r.is_empty() or absf((r.normal as Vector3).y) > 0.35:
		return {}
	var n: Vector3 = Vector3(r.normal.x, 0.0, r.normal.z).normalized()
	return {"p": r.position, "n": n, "u": Vector3.UP.cross(n)}


# ---------------------------------------------------------------- кабель, труба, гофра
func line(m: Material, pts: Array, r: float, R := 0.06, seg := 8) -> void:
	var P: Array = [pts[0]]
	for p: Vector3 in pts.slice(1):
		if (P[-1] as Vector3).distance_to(p) > 0.004:
			P.append(p)
	if P.size() < 2:
		return
	k._append(m, MachineKit.tube(MachineKit.bend(P, R) if P.size() > 2 else P, r, seg), Transform3D.IDENTITY)
	_n += 1


func cab(pts: Array, r := 0.011, R := 0.10) -> void:
	line(M.rubber, pts, r, R, 7)


## Кабель провисает между двумя точками
func sag(a: Vector3, b: Vector3, s: float, r := 0.011) -> void:
	var P: Array = []
	var n: int = clampi(int(a.distance_to(b) / 0.25), 6, 40)
	for i: int in n + 1:
		var t: float = float(i) / n
		P.append(a.lerp(b, t) - Vector3(0.0, 4.0 * s * t * (1.0 - t), 0.0))
	k._append(M.rubber, MachineKit.tube(P, r, 7), Transform3D.IDENTITY)
	_n += 1


## Кабель лежит на земле: точки (x, z), неровный след, прижат к рельефу
func lay(P2: Array, r := 0.016, seed_ := 1) -> void:
	var rn: RandomNumberGenerator = RandomNumberGenerator.new()
	rn.seed = seed_
	var P: Array = []
	for i: int in P2.size() - 1:
		var a: Vector2 = P2[i]
		var b: Vector2 = P2[i + 1]
		var n: int = maxi(1, int(a.distance_to(b) / 0.6))
		var s: Vector2 = (b - a).normalized().orthogonal()
		for j: int in n:
			var t: float = float(j) / n
			var q: Vector2 = a.lerp(b, t) + s * (sin((i * 7 + j) * 0.55) * 0.10 + rn.randf_range(-0.025, 0.025)) * (0.0 if j == 0 else 1.0)
			P.append(Vector3(q.x, top(q.x, q.y, 1.2) + r * 0.9, q.y))
	var e: Vector2 = P2[-1]
	P.append(Vector3(e.x, top(e.x, e.y, 1.2) + r * 0.9, e.y))
	k._append(M.rubber, MachineKit.tube(P, r, 7), Transform3D.IDENTITY)
	_n += 1


## Стальная труба по стене со скобами через 0,8 м; n — наружу от стены
func pipe(pts: Array, n: Vector3, r := 0.0125) -> void:
	line(M.steel_light, pts, r, 0.05, 9)
	for i: int in pts.size() - 1:
		var a: Vector3 = pts[i]
		var b: Vector3 = pts[i + 1]
		var L: float = a.distance_to(b)
		if L < 0.35:
			continue
		var d: Vector3 = (b - a) / L
		if absf(d.dot(n)) > 0.95:
			continue                                        # участок поперёк стены: скоба ставится только вдоль неё
		var s: Vector3 = d.cross(n).normalized()
		var c: int = maxi(1, int(L / 0.8))
		for j: int in c:
			var p: Vector3 = a + d * (L * (j + 0.5) / c)
			_box(M.steel_light, Vector3(r * 2.0 + 0.036, 0.004, 0.016), p - n * r, Basis(s, n, s.cross(n)))
			for e: float in [-1.0, 1.0]:
				_box(M.steel, Vector3(0.008, 0.005, 0.008), p - n * (r - 0.004) + s * e * (r + 0.011), Basis(s, n, s.cross(n)))
			_box(M.steel_light, Vector3(r * 2.0 + 0.006, 0.003, 0.016), p + n * (r + 0.001), Basis(s, n, s.cross(n)))


func _box(m: Material, s: Vector3, c: Vector3, b := Basis.IDENTITY) -> void:
	var bm: BoxMesh = BoxMesh.new()
	bm.size = s
	k._append(m, bm.get_mesh_arrays(), Transform3D(b, c))


## Сальник: кабель входит в корпус
func gland(p: Vector3, d: Vector3, r := 0.011) -> void:
	k._append(M.rubber, MachineKit.tube([p - d * 0.006, p + d * 0.022], r * 1.9, 6), Transform3D.IDENTITY)
	k._append(M.rubber, MachineKit.tube([p + d * 0.022, p + d * 0.040], r * 1.45, 10), Transform3D.IDENTITY)


## Распределительная коробка на стене
func jbox(p: Vector3, n: Vector3, w := 0.10) -> void:
	var u: Vector3 = Vector3.RIGHT if absf(n.y) > 0.9 else Vector3.UP.cross(n).normalized()      # коробка на потолке
	var b: Basis = Basis(u, n.cross(u), n)
	_box(M.grey, Vector3(w, w, 0.052), p + n * 0.026, b)
	_box(M.grey, Vector3(w + 0.006, w + 0.006, 0.010), p + n * 0.050, b)
	for sx: float in [-1.0, 1.0]:
		for sy: float in [-1.0, 1.0]:
			k._append(M.steel, MachineKit.tube([p + b * Vector3(sx * w * 0.40, sy * w * 0.40, 0.054), p + b * Vector3(sx * w * 0.40, sy * w * 0.40, 0.058)], 0.004, 8), Transform3D.IDENTITY)


## Щит наружный: корпус с козырьком, дверь с зазором, замок, индикаторы, знак; возвращает точки сальников снизу
func board(p: Vector3, n: Vector3, w := 0.50, h := 0.65, title := "", glands := 5) -> Array:
	var u: Vector3 = Vector3.UP.cross(n)
	var b: Basis = Basis(u, Vector3.UP, n)
	var d: float = 0.20
	_box(M.grey, Vector3(w, h, d), p + n * (d * 0.5 + 0.012), b)
	_box(M.dark_grey, Vector3(w - 0.030, h - 0.030, 0.004), p + n * (d + 0.0125), b)
	_box(M.grey, Vector3(w - 0.040, h - 0.040, 0.014), p + n * (d + 0.019), b)
	_box(M.steel_light, Vector3(w + 0.06, 0.006, d + 0.09), p + Vector3(0, h * 0.5 + 0.014, 0) + n * (d * 0.5 + 0.04), b * Basis(Vector3.RIGHT, 0.10))
	for sy: float in [-0.32, 0.32]:
		k._append(M.steel, MachineKit.tube([p + b * Vector3(-w * 0.5 + 0.012, sy * h - 0.03, d + 0.02), p + b * Vector3(-w * 0.5 + 0.012, sy * h + 0.03, d + 0.02)], 0.007, 8), Transform3D.IDENTITY)
	var l: Vector3 = p + b * Vector3(w * 0.5 - 0.055, -0.02, d + 0.026)
	_box(M.black_paint, Vector3(0.026, 0.085, 0.012), l, b)
	k._append(M.chrome, MachineKit.tube([l + n * 0.004, l + n * 0.012], 0.008, 12), Transform3D.IDENTITY)
	for i: int in 3:
		var c: Vector3 = p + b * Vector3(-0.07 + i * 0.07, h * 0.36, d + 0.026)
		k._append([M.red, M.yellow, M.green if M.has("green") else M.white][i], MachineKit.tube([c, c + n * 0.010], 0.010, 12), Transform3D.IDENTITY)
	var sg: Node3D = Kit.plate("380 В", 0.16, 0.085, Color(0.96, 0.78, 0.05), Color(0.05, 0.05, 0.05))
	sg.position = p + b * Vector3(-minf(0.035, w * 0.08), h * 0.08, d + 0.0275)
	sg.basis = b
	add_child(sg)
	if title != "":
		var tl: Node3D = Kit.plate(title, minf(w * 0.72, 0.36), 0.075, Color(0.93, 0.93, 0.91), Color(0.06, 0.06, 0.07))
		tl.position = p + b * Vector3(0.0, -h * 0.28, d + 0.0275)
		tl.basis = b
		add_child(tl)
	var o: Array = []
	for i: int in glands:
		var q: Vector3 = p + b * Vector3((i - (glands - 1) * 0.5) * minf(0.075, (w - 0.08) / maxf(glands - 1, 1)), -h * 0.5, d * 0.5 + 0.012)
		gland(q, Vector3.DOWN)
		o.append(q + Vector3(0, -0.036, 0))
	return o


## Щит на стойке у оборудования; возвращает сальники
func post_board(x: float, z: float, n: Vector3, title := "", w := 0.45, h := 0.60) -> Array:
	var y: float = top(x, z)
	var u: Vector3 = Vector3.UP.cross(n)
	for s: float in [-1.0, 1.0]:
		var c: Vector3 = Vector3(x, y, z) + u * s * (w * 0.5 - 0.05)
		_box(M.steel, Vector3(0.05, 1.78, 0.05), c + Vector3(0, 0.80, 0), Basis(u, Vector3.UP, n))
		_box(M.steel, Vector3(0.14, 0.012, 0.14), c + Vector3(0, 0.006, 0), Basis(u, Vector3.UP, n))
	for hh: float in [1.05, 1.50]:
		_box(M.steel, Vector3(w + 0.04, 0.04, 0.03), Vector3(x, y + hh, z) + n * 0.035, Basis(u, Vector3.UP, n))
	return board(Vector3(x, y + 1.30, z) + n * 0.045, n, w, h, title)


## Кабель выходит из земли у стены: труба 2 м, термоусадка сверху; возвращает верхнюю точку
func riser(p: Vector3, n: Vector3, r := 0.030, h := 1.0) -> Vector3:
	var y: float = top((p + n * 0.25).x, (p + n * 0.25).z)
	var a: Vector3 = Vector3(p.x, y - 0.25, p.z) + n * (r + 0.012)
	var b: Vector3 = Vector3(p.x, y + h, p.z) + n * (r + 0.012)
	pipe([a, b], n, r)
	k._append(M.rubber, MachineKit.tube([b - Vector3(0, 0.05, 0), b + Vector3(0, 0.05, 0)], r * 1.10, 12), Transform3D.IDENTITY)
	return b + Vector3(0, 0.05, 0)


## Подземная трасса: пикеты с табличкой на поворотах и через 50 м, осевшая засыпка траншеи видна полосой камешника
func buried(P2: Array, title := "КАБЕЛЬ 0,4 кВ") -> void:
	for i: int in P2.size() - 1:
		var a: Vector2 = P2[i]
		var b: Vector2 = P2[i + 1]
		var n: int = maxi(1, int(ceil(a.distance_to(b) / 50.0)))
		for j: int in n + (1 if i == P2.size() - 2 else 0):
			var q: Vector2 = a.lerp(b, float(j) / n)
			if (i == 0 and j == 0) or (i == P2.size() - 2 and j == n):
				continue                                    # у щитов пикет не нужен
			picket(q, title, atan2((b - a).x, (b - a).y))
	_n += 1


func picket(q: Vector2, title: String, yaw := 0.0) -> void:
	if T.zone_at(q.x, q.y) == 3:
		return                                              # на дороге столбик не ставят
	var y: float = top(q.x, q.y)
	var b: Basis = Basis(Vector3.UP, yaw)
	_box(M.yellow, Vector3(0.09, 0.95, 0.09), Vector3(q.x, y + 0.32, q.y), b)
	_box(M.black_paint, Vector3(0.093, 0.10, 0.093), Vector3(q.x, y + 0.70, q.y), b)
	for s: float in [0.0, PI]:
		var pl: Node3D = Kit.plate(title, 0.20, 0.13, Color(0.94, 0.94, 0.92), Color(0.55, 0.04, 0.03))
		var bb: Basis = b * Basis(Vector3.UP, s)
		pl.basis = bb
		pl.position = Vector3(q.x, y + 0.58, q.y) + bb * Vector3(0, 0, 0.049)
		pl.set("visibility_range_end", 60.0)
		add_child(pl)


## Перфорированный лоток с кабелями: a→b, u — поперёк, консоли через 1,5 м к стене n
func tray(a: Vector3, b: Vector3, n: Vector3, w := 0.15, wires := 4, arms := true) -> void:
	var L: float = a.distance_to(b)
	var d: Vector3 = (b - a) / L
	var up: Vector3 = n.cross(d).normalized()
	if up.y < 0.0 or absf(up.y) < 0.2 and up.dot(Vector3.UP) < 0.0:
		up = -up
	var s: Vector3 = d.cross(up).normalized()
	var B: Basis = Basis(s, up, s.cross(up))
	_box(M.steel_light, Vector3(w, 0.0025, L), (a + b) * 0.5, B)
	for e: float in [-1.0, 1.0]:
		_box(M.steel_light, Vector3(0.0025, 0.05, L), (a + b) * 0.5 + s * e * w * 0.5 + up * 0.025, B)
	for i: int in int(L / 0.12):                             # перфорация
		_box(M.dark_grey, Vector3(w * 0.55, 0.0032, 0.022), a + d * (0.06 + i * 0.12), B)
	for i: int in wires:
		var x: float = (i - (wires - 1) * 0.5) * (w - 0.04) / maxf(wires, 1)
		var P: Array = []
		var c: int = maxi(2, int(L / 0.5))
		for j: int in c + 1:
			P.append(a + d * (L * j / c) + s * (x + sin(j * 1.9 + i * 2.1) * 0.006) + up * (0.012 + 0.003 * (i % 2)))
		k._append(M.rubber, MachineKit.tube(P, 0.0075 + 0.002 * (i % 3), 6), Transform3D.IDENTITY)
	if arms:
		var c: int = maxi(1, int(L / 1.5))
		for i: int in c + 1:
			var p: Vector3 = a + d * (L * i / c)
			_box(M.steel_light, Vector3(0.03, 0.02, w + 0.02), p - up * 0.012, Basis(d, up, d.cross(up)))
			_box(M.steel_light, Vector3(0.03, 0.12, 0.004), p - n * (w * 0.5 + 0.008) - up * 0.03, Basis(d, up, d.cross(up)))
	_n += 1


## Гирлянда крана: кабель петлями на каретках по струне
func festoon(a: Vector3, b: Vector3, loops := 8, drop := 0.8) -> void:
	k._append(M.steel, MachineKit.tube([a, b], 0.005, 6), Transform3D.IDENTITY)
	for i: int in loops:
		var p: Vector3 = a.lerp(b, float(i) / loops)
		var q: Vector3 = a.lerp(b, float(i + 1) / loops)
		_box(M.black_paint, Vector3(0.05, 0.07, 0.05), p - Vector3(0, 0.045, 0))
		sag(p - Vector3(0, 0.08, 0), q - Vector3(0, 0.08, 0), drop * (1.0 + 0.12 * sin(i * 2.3)), 0.012)


## Резиновый кабельный мост через проезд
func bridge(a: Vector2, b: Vector2) -> void:
	var L: float = a.distance_to(b)
	var n: int = maxi(1, int(L / 0.9))
	var d: Vector2 = (b - a) / L
	for i: int in n:
		var c: Vector2 = a + d * (L * (i + 0.5) / n)
		var y: float = top(c.x, c.y)
		var B: Basis = Basis(Vector3.UP, atan2(d.x, d.y))
		_box(M.black_paint, Vector3(0.30, 0.055, L / n - 0.008), Vector3(c.x, y + 0.026, c.y), B)
		_box(M.yellow, Vector3(0.12, 0.004, L / n - 0.03), Vector3(c.x, y + 0.055, c.y), B)
		for s: float in [-1.0, 1.0]:
			_box(M.black_paint, Vector3(0.16, 0.030, L / n - 0.008), Vector3(c.x, y + 0.020, c.y) + B * Vector3(s * 0.20, 0, 0), B * Basis(Vector3.BACK, -s * 0.30))
	_n += 1
