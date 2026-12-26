class_name Pc1250
extends MachineKit
## Komatsu PC1250SP-7 — наружная модель, кабина и кинематика рабочего оборудования. Размеры — docs/measure/pc1250sp7.md (чертёж SP, транспортные размеры, фото).
## Сетки строятся в осях чертежа (транспортная поза), узлы стоят на своих пальцах. Углы — абсолютные, градусы от горизонта «вперёд»:
## b — пятка → палец рукояти, s — палец рукояти → палец ковша, k — палец ковша → зуб.
const P0 := Vector3(0.0, 3.210, 0.477)
const Q0 := Vector3(0.0, 3.462, 8.273)
const T0 := Vector3(0.0, 0.940, 5.974)
const TT := Vector3(0.0, 3.614, 6.330)
const BC := Vector3(0.615, 1.910, 1.350)     # низ цилиндра стрелы — ОЦЕНКА по его оси на чертеже
const BR := Vector3(0.615, 4.881, 4.991)
const SB := Vector3(0.0, 6.104, 4.131)
const SR := Vector3(0.0, 3.763, 9.737)
const KB := Vector3(0.19, 3.116, 9.703)
const LA := Vector3(0.0, 1.311, 6.436)
const LJ := Vector3(0.0, 0.159, 5.850)
const LK := Vector3(0.0, 0.841, 5.024)
const A0 := 1.8514
const S0 := -132.3516
const K0 := 82.4166
const L1 := 7.8001
const L2 := 3.4126
const L3 := 2.6976
const LIM := {"b": Vector2(-40.0, 53.0), "s": Vector2(-135.0, -28.0), "k": Vector2(-145.0, -4.0)}      # ход цилиндров: стрела, рукоять к стреле, ковш к рукояти
const CAR := 0.722                           # высота осей колёс гусеницы
var e: Excavator

static func build(x: Excavator) -> void:
	var m := Pc1250.new(); m.e = x; m.mats(Color(0.945, 0.655, 0.045), Color(0.085, 0.088, 0.094))
	m.M["edge"] = plain(Color(0.30, 0.285, 0.265), 0.42, 0.75); m.M["mat"] = plain(Color(0.040, 0.040, 0.042), 0.92); m.M["grey"] = plain(Color(0.36, 0.365, 0.37), 0.62); m.M["buck"] = plain(Color(0.115, 0.110, 0.105), 0.58, 0.45); m.M["pol"] = plain(Color(0.42, 0.40, 0.375), 0.34, 0.85)
	CabSkin.all(m.M, {"liner": "hard", "liner2": "satin", "cloth": "weave", "mat": "rubber", "grey": "hard"})
	var u := m._node("under", x, Vector3.ZERO); m._under(); m._centre(); m._flush(u, "pc_under")
	x.upper = m._node("upper", x, Vector3.ZERO); m._frame(); m._bodies(); m._weight(); m._decks(); m._right(); m._well(); m._cab(); m._flush(x.upper, "pc_upper"); m._cabin(); m._flush(x.upper, "pc_cabin").visibility_range_end = 60.0
	x.boom = m._node("boom", x.upper, P0); m.F = Transform3D(Basis.IDENTITY, -P0); m._boom(); m._flush(x.boom, "pc_boom")
	x.stick = m._node("stick", x.boom, Q0 - P0); m.F = Transform3D(Basis.IDENTITY, -Q0); m._arm(); m._flush(x.stick, "pc_arm")
	x.rocker = m._node("rocker", x.stick, LA - Q0); m.F = Transform3D(Basis.IDENTITY, -LA); m._rocker(); m._flush(x.rocker, "pc_rocker")
	x.tie = m._node("tie", x.stick, LJ - Q0); m.F = Transform3D(Basis.IDENTITY, -LJ); m._tie(); m._flush(x.tie, "pc_tie")
	x.bucket = m._node("bucket", x.stick, T0 - Q0); m.F = Transform3D(Basis.IDENTITY, -T0); m._bucket(); m._flush(x.bucket, "pc_bucket"); m.F = Transform3D.IDENTITY
	for sd: float in [1.0, -1.0]:
		var X := Vector3(sd, 1, 1); x.cyls.append(Sd32.Ram.new(x.upper, x.upper, BC * X, x.boom, (BR - P0) * X, 0.1365, 0.02, 3.30, 0.085, m, "body", 3.10)); x.cyls.append(Sd32.Ram.new(x.stick, x.stick, (KB - Q0) * X, x.rocker, LJ - LA + Vector3(sd * KB.x, 0, 0), 0.1025, 0.02, 2.60, 0.060, m, "body", 2.42))
	x.cyls.append(Sd32.Ram.new(x.boom, x.boom, SB - P0, x.stick, SR - Q0, 0.150, 0.02, 3.42, 0.0875, m, "body", 3.10))
	# рукава: пятка (верхняя часть → трубы стрелы) и рукоять (трубы стрелы → рукоять) — гнутся вместе с шарниром
	var foot: Array = []; var tipp: Array = []
	for i in 8:
		var c := i % 4; var sd := -1.0 if i < 4 else 1.0; var bx := sd * (0.285 + c * 0.052); var ux := -0.42 + (3 - c if i < 4 else 4 + c) * 0.12
		foot.append({"a": Vector3(ux, 3.07, 0.02), "da": Vector3.UP, "b": Vector3(bx, 4.10, 0.555) - P0, "db": Vector3(0, -0.243, -0.970), "l": 1.62 + 0.03 * c, "r": 0.030 if c < 2 else 0.025})
		tipp.append({"a": Vector3(bx, 4.500, 6.93) - P0, "da": Vector3(0, -0.490, 0.872), "b": Vector3(sd * (0.345 + 0.0 * c), 3.62 - 0.055 * c, 9.06 + 0.03 * c) - Q0, "db": Vector3(sd * 0.30, 0.80, 0.50).normalized(), "l": 2.52 + 0.05 * c, "r": 0.024 if c < 2 else 0.018})
	x.flex.append(Flex.new(x.upper, x.boom, m.M.hose, foot, -deg_to_rad(LIM.b.y - A0), -deg_to_rad(LIM.b.x - A0), 9)); x.flex.append(Flex.new(x.boom, x.stick, m.M.hose, tipp, -deg_to_rad(LIM.s.y - (S0 - A0)), -deg_to_rad(LIM.s.x - (S0 - A0)), 9))
	m._signs(); x.lens = m.M.lens; x.beacon = m.M.amber; var eye := Marker3D.new(); eye.name = "Eye"; eye.position = Vector3(CX, FL + 1.24, 0.70); eye.rotation.y = PI; x.upper.add_child(eye); pose(x, 14.0, -78.0, -190.0)
func _node(nm: String, par: Node3D, pos: Vector3) -> Node3D: var n := Node3D.new(); n.name = nm; n.position = pos; par.add_child(n); e.parts[nm] = n; return n
func _flush(n: Node3D, nm: String) -> MeshInstance3D: var mi := k.build(n); mi.name = nm; k = Kit.new(); return mi
static func _s(sd: float, P: Array) -> PackedVector2Array:      # (z, y) → оси листа борта
	var R := PackedVector2Array(); for q: Vector2 in P: R.append(Vector2(-sd * q.x, q.y))
	return R
static func _x(sd: float, x: float) -> Transform3D: return sheet(Vector3(sd * x, 0, 0), Vector3(0, 0, -sd), Vector3.UP)
static func v2(a: Array) -> Array:      # [z, y, z, y, …] в мм → точки в метрах
	var o := []; for i in range(0, a.size(), 2): o.append(Vector2(a[i], a[i + 1]) * 0.001)
	return o

# ================= кинематика =================
static func pose(x: Excavator, b: float, s: float, kk: float) -> void:
	b = clampf(b, LIM.b.x, LIM.b.y); s = b + clampf(s - b, LIM.s.x, LIM.s.y); kk = s + clampf(wrapf(kk - s, -270.0, 90.0), LIM.k.x, LIM.k.y); x.ang = Vector3(b, s, kk)
	x.boom.rotation.x = -deg_to_rad(b - A0); x.stick.rotation.x = -deg_to_rad((s - b) - (S0 - A0)); x.bucket.rotation.x = -deg_to_rad((kk - s) - (K0 - S0)); link(x)
	for f: Flex in x.flex: f.update()
## Рычаг и тяга ковша: общий палец — пересечение двух окружностей в осях рукояти
static func link(x: Excavator) -> void:
	var a := _zy(LA - Q0); var w := _zy(x.bucket.transform * (LK - T0)); var r1 := (_zy(LJ - LA)).length(); var r2 := (_zy(LK - LJ)).length(); var D := maxf(a.distance_to(w), 0.01); var t := (r1 * r1 - r2 * r2 + D * D) / (2.0 * D)
	var h := sqrt(maxf(r1 * r1 - t * t, 0.0)); var d := (w - a) / D; var j := a + d * t + Vector2(-d.y, d.x) * h * signf((_zy(LK - LA)).cross(_zy(LJ - LA)))
	x.rocker.rotation.x = -((_zy(LJ - LA)).angle_to(j - a)); x.tie.position = Vector3(0, j.y, j.x); x.tie.rotation.x = -((_zy(LK - LJ)).angle_to(w - j))
static func _zy(p: Vector3) -> Vector2: return Vector2(p.z, p.y)
## Углы стрелы и рукояти, при которых палец ковша стоит в точке (вылет, высота) над площадкой
static func ik(p: Vector2) -> Vector2:
	var c := _zy(P0); var d := clampf(c.distance_to(p), 3.6, L1 + L2 - 0.03); var a := rad_to_deg((p - c).angle()) + rad_to_deg(acos(clampf((L1 * L1 + d * d - L2 * L2) / (2.0 * L1 * d), -1.0, 1.0)))
	a = clampf(a, LIM.b.x, LIM.b.y); var q := c + Vector2.from_angle(deg_to_rad(a)) * L1; return Vector2(a, a + clampf(wrapf(rad_to_deg((p - q).angle()) - a, -180.0, 180.0), LIM.s.x, LIM.s.y))
## Поставить палец ковша в точку, ковш — под угол kk
static func reach(x: Excavator, p: Vector2, kk: float) -> void: var q := ik(p); pose(x, q.x, q.y, kk)

# ================= ход =================
## Башмак с двумя грунтозацепами и парой звеньев; y — внутрь ленты
static func _shoe(p: float, mt: Material, tip: Material) -> ArrayMesh:
	var g := Kit.new(); g.box(mt, Vector3(0.70, 0.020, p * 0.96), Vector3(0, -0.095, 0))
	for z: float in [-0.30, 0.34]: g.box(mt, Vector3(0.70, 0.036, 0.034), Vector3(0, -0.122, p * z)); g.box(tip, Vector3(0.70, 0.016, 0.026), Vector3(0, -0.147, p * z))
	for sd: float in [-1.0, 1.0]:
		g.box(mt, Vector3(0.060, 0.165, p * 0.56), Vector3(sd * 0.125, -0.005, -p * 0.20)); g.box(mt, Vector3(0.050, 0.150, p * 0.56), Vector3(sd * 0.178, -0.008, p * 0.22)); g.cyl(mt, 0.050, 0.050, 0.07, Vector3(sd * 0.160, 0.0, p * 0.5), Vector3(0, 0, PI / 2), 14)
		for z: float in [-0.075, 0.075]: g.cyl(mt, 0.019, 0.019, 0.020, Vector3(sd * 0.262, -0.076, z), Vector3.ZERO, 6)
	g.cyl(mt, 0.040, 0.040, 0.28, Vector3(0, 0, p * 0.5), Vector3(0, 0, PI / 2), 14); var mi := g.build(); var m: ArrayMesh = mi.mesh; mi.free(); return m
func _under() -> void:
	var W := 2.497; var RP := 0.567; var sh := _shoe(0.2815, M.track, M.edge)
	for sd: float in [-1.0, 1.0]:
		var x := sd * 1.95; var P := PackedVector2Array()
		for i in 12: P.append(Vector2(lerpf(-W, W, i / 11.0), 0.155))
		for i in range(1, 15): var a := deg_to_rad(lerpf(-90.0, 79.0, i / 14.0)); P.append(Vector2(W, CAR) + Vector2(cos(a), sin(a)) * RP)
		for q: Array in [[P[-1], Vector2(1.68, 1.425), 4, 0.0], [Vector2(1.68, 1.425), Vector2(0.0, 1.425), 7, 0.022], [Vector2(0.0, 1.425), Vector2(-1.68, 1.425), 7, 0.022], [Vector2(-1.68, 1.425), Vector2(-W, CAR) + Vector2.from_angle(deg_to_rad(101.0)) * RP, 4, 0.0]]:
			for i in range(1, int(q[2]) + 1): var u: float = i / float(q[2]); P.append((q[0] as Vector2).lerp(q[1], u) - Vector2(0, float(q[3]) * sin(PI * u)))
		for i in range(1, 14): var a := deg_to_rad(lerpf(101.0, 270.0, i / 14.0)); P.append(Vector2(-W, CAR) + Vector2(cos(a), sin(a)) * RP)
		var t := MachineKit.Track.new(); t.name = "track"; e.add_child(t); t.setup(P, x, 0.2815, sh); e.tracks.append(t)
		# рама тележки: гладкий короб с полками, у натяжного колеса — вилка
		var X := _x(sd, 2.255); pan("dark", X, rpoly(Array(_s(sd, v2([-2050, 580, -1920, 505, 1720, 505, 1960, 590, 1960, 900, 1760, 1000, -1850, 1000, -2050, 920]))), 0.05), [], 0.61)
		for y: float in [0.515, 0.990]: bar("dark", Vector3(x + sd * 0.315, y, -1.86), Vector3(x + sd * 0.315, y, 1.72), 0.035, 0.022)
		for c: float in [-1.0, 1.0]: rbx("dark", Vector3(0.060, 0.30, 1.30), Vector3(x + c * 0.262, CAR, 2.05), 0.02); bar("dark", Vector3(x + c * 0.245, 0.36, -1.90), Vector3(x + c * 0.245, 0.36, 2.02), 0.030, 0.17)
		for i in 9: cyl("steel", Vector3(x + c_(sd, 0.258), 0.31, -1.80 + i * 0.47), Vector3(x + c_(sd, 0.272), 0.31, -1.80 + i * 0.47), 0.020, 6)
		rbx("body", Vector3(0.004, 0.11, 0.24), Vector3(x + sd * 0.308, 0.84, -1.42), 0.001); bar("black", Vector3(x + sd * 0.311, 0.84, -1.50), Vector3(x + sd * 0.311, 0.84, -1.36), 0.002, 0.024)      # знак направления хода
		for z: float in [1.810, 1.320, 0.820, 0.320, -0.180, -0.660, -1.140, -1.620]:
			turn("steel", Vector3(x - 0.21, 0.355, z), Vector3(x + 0.21, 0.355, z), [Vector2(0.06, 0.0), Vector2(0.150, 0.02), Vector2(0.150, 0.045), Vector2(0.125, 0.05), Vector2(0.125, 0.37), Vector2(0.150, 0.375), Vector2(0.150, 0.40), Vector2(0.06, 0.42)], 22)
			for c: float in [-1.0, 1.0]: cyl("steel", Vector3(x + c * 0.262, 0.355, z), Vector3(x + c * 0.276, 0.355, z), 0.045, 16)
		for z: float in [1.605, 0.0, -1.605]:
			turn("dark", Vector3(x - 0.17, 1.235, z), Vector3(x + 0.17, 1.235, z), [Vector2(0.0, 0.0), Vector2(0.135, 0.0), Vector2(0.135, 0.03), Vector2(0.108, 0.04), Vector2(0.108, 0.30), Vector2(0.135, 0.31), Vector2(0.135, 0.34), Vector2(0.0, 0.34)], 24); cyl("dark", Vector3(x + sd * 0.17, 1.235, z), Vector3(x + sd * 0.195, 1.235, z), 0.08, 20); bolts(Vector3(x + sd * 0.195, 1.235, z), Vector3(sd, 0, 0), 0.052, 6, 0.008, 0.008)
			rbx("dark", Vector3(0.14, 0.40, 0.18), Vector3(x - sd * 0.22, 1.12, z), 0.02); rbx("dark", Vector3(0.36, 0.06, 0.26), Vector3(x - sd * 0.10, 1.015, z), 0.02)
		turn("dark", Vector3(x - 0.13, CAR, W), Vector3(x + 0.13, CAR, W), [Vector2(0.0, -0.03), Vector2(0.15, -0.03), Vector2(0.17, 0.02), Vector2(0.36, 0.05), Vector2(0.42, 0.02), Vector2(0.465, 0.02), Vector2(0.465, 0.055), Vector2(0.49, 0.06), Vector2(0.49, 0.20), Vector2(0.465, 0.205), Vector2(0.465, 0.24), Vector2(0.42, 0.24), Vector2(0.36, 0.21), Vector2(0.17, 0.24), Vector2(0.15, 0.29), Vector2(0.0, 0.29)], 40)
		for c: float in [-1.0, 1.0]: cyl("steel", Vector3(x + c * 0.275, CAR, W), Vector3(x + c * 0.305, CAR, W), 0.085, 20); bolts(Vector3(x + c * 0.292, CAR, W), Vector3(c, 0, 0), 0.115, 6, 0.013, 0.014)
		# ведущее колесо с бортовым редуктором: корпус неподвижен, звезда и крышка крутятся
		turn("dark", Vector3(x - sd * 0.42, CAR, -W), Vector3(x + sd * 0.10, CAR, -W), [Vector2(0.0, 0.0), Vector2(0.36, 0.0), Vector2(0.40, 0.03), Vector2(0.40, 0.26), Vector2(0.44, 0.27), Vector2(0.44, 0.33), Vector2(0.0, 0.33)], 40); rbx("dark", Vector3(0.50, 0.52, 0.62), Vector3(x - sd * 0.02, CAR, -1.90), 0.05); bolts(Vector3(x - sd * 0.15, CAR, -W), Vector3(-sd, 0, 0), 0.42, 24, 0.014, 0.02)
		var F0 := F; F = Transform3D.IDENTITY; var kb := k; k = Kit.new(); turn("dark", Vector3(-0.055, 0, 0), Vector3(0.055, 0, 0), [Vector2(0.0, 0.0), Vector2(0.475, 0.0), Vector2(0.475, 0.11), Vector2(0.0, 0.11)], 40)
		for i in 13: var a := TAU * i / 13.0; rbx("edge", Vector3(0.095, 0.125, 0.115), Vector3(0, sin(a) * 0.500, cos(a) * 0.500), 0.025, Vector3(-a, 0, 0))
		turn("dark", Vector3.ZERO, Vector3(sd, 0, 0), [Vector2(0.40, 0.03), Vector2(0.40, 0.20), Vector2(0.376, 0.23), Vector2(0.376, 0.27), Vector2(0.33, 0.295), Vector2(0.0, 0.30)], 44); bolts(Vector3(sd * 0.283, 0, 0), Vector3(sd, 0, 0), 0.345, 24, 0.013, 0.018); bolts(Vector3(sd * 0.300, 0, 0), Vector3(sd, 0, 0), 0.16, 8, 0.011, 0.012); cyl("steel", Vector3(sd * 0.30, 0.10, 0.20), Vector3(sd * 0.315, 0.10, 0.20), 0.030, 6)
		var w := Node3D.new(); w.name = "sprocket"; w.position = Vector3(x, CAR, -W); e.add_child(w); k.build(w); e.sprockets.append(w); k = kb; F = F0
		# подножка на раме тележки
		for z: float in [-0.60, -1.16]: tb("dark", bend([Vector3(x + sd * 0.31, 0.92, z), Vector3(x + sd * 0.45, 0.88, z), Vector3(x + sd * 0.49, 1.68, z), Vector3(x + sd * 0.40, 1.70, z)], 0.08), 0.022, 10)
		for y: float in [0.92, 1.28]: rbx("dark", Vector3(0.12, 0.03, 0.56), Vector3(x + sd * 0.46, y, -0.88), 0.008)
		rbx("dark", Vector3(0.16, 0.03, 0.50), Vector3(x + sd * 0.41, 0.63, -0.88), 0.008); for z: float in [-1.10, -0.66]: bar("dark", Vector3(x + sd * 0.31, 0.66, z), Vector3(x + sd * 0.45, 0.63, z), 0.03, 0.06)
static func c_(sd: float, d: float) -> float: return sd * d
## Средняя рама: четыре лапы от опорного круга к тележкам
func _centre() -> void:
	rbx("dark", Vector3(1.80, 0.50, 1.90), Vector3(0, 1.27, 0), 0.06); turn("dark", Vector3(0, 1.20, 0), Vector3(0, 2.0, 0), [Vector2(1.02, 0.0), Vector2(1.10, 0.30), Vector2(1.14, 0.36), Vector2(1.14, 0.42), Vector2(0.0, 0.42)], 56); turn("dark", Vector3(0, 1.62, 0), Vector3(0, 2.0, 0), [Vector2(1.15, 0.0), Vector2(1.225, 0.01), Vector2(1.225, 0.19), Vector2(0.0, 0.19)], 72)
	bolts(Vector3(0, 1.62, 0), Vector3(0, -1, 0), 1.185, 48, 0.016, 0.03); turn("dark", Vector3(0, 0.98, 0), Vector3(0, 1.4, 0), [Vector2(0.0, 0.0), Vector2(0.24, 0.0), Vector2(0.26, 0.04), Vector2(0.0, 0.05)], 28)
	for sd: float in [-1.0, 1.0]:
		for c: float in [-1.0, 1.0]:
			var R: Array = []
			for q: Array in [[0.60, 0.10, 0.98, 1.02, 1.55], [1.00, 0.34, 1.16, 1.02, 1.55], [1.26, 0.52, 1.32, 1.00, 1.50], [1.48, 0.62, 1.40, 0.80, 1.36], [1.67, 0.66, 1.43, 0.64, 1.25]]: R.append(PackedVector3Array([Vector3(sd * float(q[0]), q[3], c * float(q[1])), Vector3(sd * float(q[0]), q[3], c * float(q[2])), Vector3(sd * float(q[0]), q[4], c * float(q[2])), Vector3(sd * float(q[0]), q[4], c * float(q[1]))]))
			loft("dark", R); rbx("dark", Vector3(0.07, 0.72, 0.90), Vector3(sd * 1.655, 0.94, c * 1.045), 0.02); for i in 6: cyl("steel", Vector3(sd * 1.62, 0.70 if i < 3 else 1.24, c * (0.72 + (i % 3) * 0.32)), Vector3(sd * 1.59, 0.70 if i < 3 else 1.24, c * (0.72 + (i % 3) * 0.32)), 0.024, 6)
	tb("hose", bend([Vector3(0.20, 1.10, -0.30), Vector3(0.40, 1.05, -1.10), Vector3(1.30, 1.10, -1.60), Vector3(1.62, 0.95, -1.95)], 0.25), 0.028, 10); tb("hose", bend([Vector3(-0.20, 1.10, -0.30), Vector3(-0.40, 1.05, -1.10), Vector3(-1.30, 1.10, -1.60), Vector3(-1.62, 0.95, -1.95)], 0.25), 0.028, 10)

# ================= поворотная часть =================
const XL := 1.875      # левый борт корпуса
const XR := 1.600      # правый борт
func seam(sd: float, x: float, a: Vector2, b: Vector2) -> void: bar("black", Vector3(sd * x, a.y, a.x), Vector3(sd * x, b.y, b.x), 0.003, 0.012) if absf(a.y - b.y) < 0.01 else bar("black", Vector3(sd * x, a.y, a.x), Vector3(sd * x, b.y, b.x), 0.012, 0.003)
## Дверца борта: щель по контуру, утопленная защёлка, петли
func door(sd: float, x: float, z0: float, z1: float, y0: float, y1: float, latch := 1) -> void:
	var c := rrect(minf(-sd * z0, -sd * z1) + 0.012, y0 + 0.012, maxf(-sd * z0, -sd * z1) - 0.012, y1 - 0.012, 0.03); pan("body", _x(sd, x + 0.008), c, [], 0.012); var P := []; for p in c: P.append(_x(sd, x + 0.001) * Vector3(p.x, p.y, 0))
	P.append(P[0]); tb("black", P, 0.006, 5, false)
	if latch != 0: var z := (z0 if latch > 0 else z1) + (0.16 if (z0 < z1) == (latch > 0) else -0.16); rbx("black", Vector3(0.012, 0.13, 0.19), Vector3(sd * (x + 0.010), minf(2.87, (y0 + y1) * 0.5 + 0.1), z), 0.005); rbx("steel", Vector3(0.012, 0.05, 0.10), Vector3(sd * (x + 0.017), minf(2.87, (y0 + y1) * 0.5 + 0.1), z), 0.004)
func _frame() -> void:
	rbx("dark", Vector3(3.36, 0.10, 4.98), Vector3(0.135, 1.83, -1.49), 0.03); rbx("body", Vector3(1.50, 0.36, 5.20), Vector3(0, 2.02, -1.60), 0.03)
	for q: Vector2 in [Vector2(0.965, 1.815), Vector2(-1.545, -0.965)]: rbx("dark", Vector3(q.y - q.x, 0.10, 0.70), Vector3((q.x + q.y) * 0.5, 1.83, 1.27), 0.03)      # перед цилиндрами палуба вырезана: там ходят проушины
	# кронштейн стрелы: два листа с бобышками, между ними — пятка
	var B := v2([-1950, 1870, -1950, 2220, -1150, 2600, 100, 3440, 330, 3530, 600, 3530, 780, 3380, 830, 3120, 1000, 2700, 1055, 2420, 1055, 1870])
	for sd: float in [-1.0, 1.0]:
		pan("body", _x(sd, 0.735), rpoly(Array(_s(sd, B)), 0.06), [], 0.075); turn("body", Vector3(sd * 0.655, P0.y, P0.z), Vector3(sd * 0.785, P0.y, P0.z), [Vector2(0.0, 0.0), Vector2(0.24, 0.0), Vector2(0.24, 0.115), Vector2(0.21, 0.13), Vector2(0.0, 0.13)], 36); bolts(Vector3(sd * 0.785, P0.y, P0.z), Vector3(sd, 0, 0), 0.10, 4, 0.014, 0.014); cyl("steel", Vector3(sd * 0.785, P0.y, P0.z), Vector3(sd * 0.792, P0.y, P0.z), 0.065, 24)
		# проушины цилиндра стрелы на лобовом листе
		for c: float in [-0.195, 0.195]:
			pan("body", sheet(Vector3(sd * BC.x + c - 0.0325, 0, 0), Vector3(0, 0, -1), Vector3.UP), rpoly([Vector2(-0.99, 1.62), Vector2(-0.99, 2.34), Vector2(-1.16, 2.20), Vector2(-1.42, 2.09), Vector2(-1.53, 1.98), Vector2(-1.55, 1.84), Vector2(-1.47, 1.73), Vector2(-1.34, 1.69)], 0.05), [], 0.065)
			var o := Vector3(sd * BC.x + c, BC.y, BC.z); var u := Vector3(signf(c), 0, 0); turn("body", o + u * 0.030, o + u, [Vector2(0.0, 0.0), Vector2(0.140, 0.0), Vector2(0.140, 0.022), Vector2(0.128, 0.030), Vector2(0.0, 0.030)], 36)      # бобышка
			cyl("steel", o + u * 0.058, o + u * 0.074, 0.074, 30); cyl("steel", o + u * 0.074 + Vector3(0, 0.030, 0.030), o + u * 0.082 + Vector3(0, 0.030, 0.030), 0.008, 6)
			if c * sd > 0.0: rbx("steel", Vector3(0.012, 0.050, 0.150), o + u * 0.080 + Vector3(0, 0.074, 0), 0.004); for z: float in [-0.050, 0.050]: cyl("steel", o + u * 0.084 + Vector3(0, 0.085, z), o + u * 0.098 + Vector3(0, 0.085, z), 0.015, 6)      # стопорная планка пальца на двух болтах
			tb("body", bend([o + Vector3(-0.034, -0.26, -0.325), o + Vector3(-0.034, 0.36, -0.325)], 0.01), 0.010, 6, false); tb("body", bend([o + Vector3(0.034, -0.26, -0.325), o + Vector3(0.034, 0.36, -0.325)], 0.01), 0.010, 6, false)      # угловые швы
		cyl("steel", BC * Vector3(sd, 1, 1) - Vector3(0.22, 0, 0), BC * Vector3(sd, 1, 1) + Vector3(0.22, 0, 0), 0.070, 26)
		pan("body", sheet(Vector3(sd * 0.30 - 0.29 + (0.33 if sd > 0.0 else -0.33), 0, 1.02), Vector3.RIGHT, Vector3.UP), rrect(0.0, 1.62, 0.56, 2.36, 0.03), [], 0.05)      # лобовой лист под проушинами
		# рукава цилиндра стрелы: от муфт на лобовом листе к штуцеру донышка
		for i in 2: var hx := sd * (BC.x - 0.075 + i * 0.15); tb("hose", bend([Vector3(hx, 2.30, 1.03), Vector3(hx, 2.31, 1.17), Vector3(sd * BC.x + (hx - sd * BC.x) * 0.7, 2.18, 1.36), Vector3(sd * BC.x + (hx - sd * BC.x) * 0.55, 2.13, 1.47)], 0.07), 0.024, 12); cyl("steel", Vector3(hx, 2.30, 1.045), Vector3(hx, 2.30, 1.095), 0.036, 6)
	pan("body", sheet(Vector3(0, 0, 1.02), Vector3.RIGHT, Vector3.UP), rrect(-0.735, 1.66, 0.735, 2.66, 0.03), [rrect(-0.32, 2.05, 0.32, 2.52, 0.10)], 0.05); pan("body", sheet(Vector3(0, 0, -1.02), Vector3.RIGHT, Vector3.UP), rrect(-0.70, 1.86, 0.70, 2.62, 0.03), [rrect(-0.40, 2.05, 0.40, 2.50, 0.12)], 0.04)
	turn("dark", Vector3(0, 1.70, 0), Vector3(0, 2.4, 0), [Vector2(1.20, 0.0), Vector2(1.26, 0.02), Vector2(1.26, 0.12), Vector2(0.0, 0.12)], 72)
func _bodies() -> void:
	# левый корпус за кабиной, средний моторный отсек, правый ряд: бак, гидробак, насосы
	rbx("body", Vector3(1.13, 1.78, 4.00), Vector3(XL - 0.565, 2.755, -2.02), 0.03); rbx("body", Vector3(1.60, 1.76, 2.16), Vector3(0, 2.745, -2.94), 0.03); rbx("body", Vector3(0.85, 1.78, 5.26), Vector3(-XR + 0.425, 2.755, -1.39), 0.03)
	for q: Array in [[-0.03, -0.27, 1.90, 3.44], [-1.25, -1.80, 1.90, 3.14], [-1.80, -2.44, 1.90, 3.44], [-2.44, -3.23, 1.90, 2.98], [-3.23, -3.98, 1.90, 2.98]]: door(1.0, XL, q[0], q[1], q[2], q[3], 1 if int(float(q[0]) * 100.0) % 2 == 0 else -1)
	seam(1.0, XL + 0.002, Vector2(-0.02, 3.45), Vector2(-4.0, 3.45)); bar("body", Vector3(XL + 0.01, 1.90, -4.0), Vector3(XL + 0.01, 1.90, -0.02), 0.03, 0.10)
	# жёлтая решётка воздухозаборника слева у кормы
	for i in 9: rbx("body", Vector3(0.020, 0.030, 1.28), Vector3(XL + 0.012, 3.06 + i * 0.042, -3.30), 0.006, Vector3(0, 0, -0.5)); bx("black", Vector3(0.004, 0.012, 1.26), Vector3(XL + 0.004, 3.042 + i * 0.042, -3.30))
	# крыша: крышки, противоскользящие полосы, поручни
	for q: Array in [[1.30, -0.60, 0.80, 0.90], [1.30, -1.55, 0.80, 0.80], [-1.17, 0.30, 0.62, 1.10], [-1.17, -0.95, 0.62, 0.95], [-1.17, -1.62, 0.62, 0.30]]:
		rbx("body", Vector3(q[2], 0.030, q[3]), Vector3(q[0], 3.655, q[1]), 0.010)
		for i in int(float(q[3]) / 0.09) - 1: bx("mat", Vector3(float(q[2]) * 0.82, 0.004, 0.030), Vector3(q[0], 3.672, float(q[1]) - float(q[3]) * 0.5 + 0.10 + i * 0.09))
	turn("black", Vector3(-1.32, 3.64, 0.98), Vector3(-1.32, 4.64, 0.98), [Vector2(0.10, 0.0), Vector2(0.10, 0.04), Vector2(0.115, 0.045), Vector2(0.115, 0.11), Vector2(0.09, 0.125), Vector2(0.0, 0.13)], 26); turn("black", Vector3(-1.30, 3.64, -1.62), Vector3(-1.30, 4.64, -1.62), [Vector2(0.08, 0.0), Vector2(0.08, 0.06), Vector2(0.095, 0.065), Vector2(0.095, 0.12), Vector2(0.0, 0.13)], 24)      # горловины топливного и гидравлического баков
	for q: Array in [[Vector3(-0.82, 3.63, 0.26), Vector3(-0.82, 3.63, -0.96)], [Vector3(-0.82, 3.63, -1.07), Vector3(-0.82, 3.63, -1.89)], [Vector3(-1.54, 3.63, 0.95), Vector3(-1.54, 3.63, -0.35)], [Vector3(-1.54, 3.63, -0.45), Vector3(-1.54, 3.63, -1.89)], [Vector3(0.80, 3.63, -0.35), Vector3(0.80, 3.63, -1.60)]]: hoop(q[0], q[1], 1.03, 0.020, true, "dark"); var mm: Vector3 = (q[0] + q[1]) * 0.5; tb("dark", [mm, mm + Vector3(0, 1.03, 0)], 0.018, 8)
	# капот двигателя, предочиститель, выхлоп
	rbx("dark", Vector3(2.24, 0.34, 1.80), Vector3(0.44, 3.78, -3.02), 0.05); for i in 12: rbx("black", Vector3(0.006, 0.05, 0.10), Vector3(1.565, 3.80, -2.30 - i * 0.13), 0.002)
	for x: float in [-0.30, 0.44, 1.18]: bar("dark", Vector3(x, 3.955, -3.88), Vector3(x, 3.955, -2.16), 0.03, 0.02)
	turn("dark", Vector3(0.20, 3.60, -2.00), Vector3(0.20, 4.60, -2.00), [Vector2(0.09, 0.0), Vector2(0.09, 0.42), Vector2(0.17, 0.46), Vector2(0.215, 0.52), Vector2(0.215, 0.66), Vector2(0.18, 0.70), Vector2(0.18, 0.73), Vector2(0.0, 0.76)], 34); tb("dark", bend([Vector3(0.20, 3.98, -2.00), Vector3(0.20, 3.98, -2.20)], 0.05), 0.09, 16)
	turn("dark", Vector3(-0.90, 3.60, -3.35), Vector3(-0.90, 4.60, -3.35), [Vector2(0.18, 0.0), Vector2(0.18, 0.12), Vector2(0.135, 0.17), Vector2(0.135, 1.22), Vector2(0.146, 1.225), Vector2(0.146, 1.30), Vector2(0.128, 1.305), Vector2(0.128, 1.18)], 34); turn("black", Vector3(-0.90, 3.60, -3.35), Vector3(-0.90, 4.60, -3.35), [Vector2(0.128, 1.18), Vector2(0.0, 1.18)], 34)
	var hc := Vector3(-0.90, 4.93, -3.49); turn("dark", hc, hc + Vector3(0, 0.88, -0.47), [Vector2(0.0, -0.004), Vector2(0.150, -0.004), Vector2(0.150, 0.006), Vector2(0.0, 0.006)], 30); rbx("dark", Vector3(0.05, 0.07, 0.10), Vector3(-0.90, 4.89, -3.20), 0.010); bar("dark", Vector3(-0.90, 4.93, -3.18), Vector3(-0.90, 4.93, -3.34), 0.03, 0.012)      # дождевая заслонка на петле
## Противовес: семь граней — плоская середина и скошенные углы, ребро на y 2,38
func _weight() -> void:
	var Y := [1.805, 2.383, 3.643]; var ZC := [-4.36, -4.50, -4.44]; var ZR := [-4.79, -4.86, -4.78]; var pt := func(j: int, i: int) -> Vector3: return [Vector3(XL, Y[j], -4.02), Vector3(XL, Y[j], ZC[j]), Vector3(0.755, Y[j], ZR[j]), Vector3(-0.755, Y[j], ZR[j]), Vector3(-XR, Y[j], ZC[j]), Vector3(-XR, Y[j], -4.02)][i]
	for j in 2: for i in 5: quad("body", [pt.call(j, i), pt.call(j, i + 1), pt.call(j + 1, i + 1), pt.call(j + 1, i)])
	for j: int in [0, 2]: var P := []; for i in 6: P.append(Vector2(pt.call(j, i).z, pt.call(j, i).x)); pan("body", sheet(Vector3(0, Y[j], 0), Vector3.BACK, Vector3.RIGHT) if j == 2 else sheet(Vector3(0, Y[j], 0), Vector3.RIGHT, Vector3.BACK), PackedVector2Array(P) if j == 2 else PackedVector2Array(P.map(func(p: Vector2) -> Vector2: return Vector2(p.y, p.x))), [], 0.02)
	quad("body", [Vector3(-XR, 1.805, -4.02), Vector3(XL, 1.805, -4.02), Vector3(XL, 3.643, -4.02), Vector3(-XR, 3.643, -4.02)])
	for x: float in [0.95, -0.95]: turn("steel", Vector3(x - 0.02, 3.70, -4.35), Vector3(x + 0.02, 3.70, -4.35), [Vector2(0.035, 0.0), Vector2(0.075, 0.0), Vector2(0.075, 0.04), Vector2(0.035, 0.04), Vector2(0.035, 0.0)], 22)      # рым-скобы
	for sd: float in [1.0, -1.0]: var x := 1.62 if sd > 0.0 else -1.36; var z := lerpf(-4.86, -4.50, (absf(x) - 0.755) / ((XL if sd > 0.0 else XR) - 0.755)); rbx("red", Vector3(0.20, 0.17, 0.03), Vector3(x, 2.54, z - 0.004), 0.01, Vector3(0, -sd * 0.32, 0))
	rbx("dark", Vector3(0.26, 0.12, 0.14), Vector3(0.12, 3.72, -4.55), 0.03); cyl("black", Vector3(0.12, 3.71, -4.62), Vector3(0.12, 3.70, -4.645), 0.035, 18)      # камера заднего вида
	for x: float in [-1.30, 1.45]: lamp(Vector3(x, 3.74, -4.52), Vector3(0, -0.45, -1.0), 0.07)
## Левые мостки с перилами: передний у кабины, ступень, задний
func _decks() -> void:
	pan("dark", sheet(Vector3(0, 2.170, 0), Vector3.BACK, Vector3.RIGHT), PackedVector2Array([Vector2(1.90, 1.88), Vector2(2.16, 2.14), Vector2(2.16, 2.76), Vector2(1.90, 3.06), Vector2(-0.52, 3.06), Vector2(-0.52, 1.88)]), [], 0.03); pan("dark", _x(1.0, 3.06), PackedVector2Array([Vector2(-1.90, 1.90), Vector2(0.52, 1.85), Vector2(0.52, 2.17), Vector2(-1.90, 2.17)]), [], 0.02)
	quad("dark", [Vector3(2.76, 1.90, 2.16), Vector3(3.06, 1.90, 1.90), Vector3(3.06, 2.17, 1.90), Vector3(2.76, 2.17, 2.16)]); quad("dark", [Vector3(2.14, 1.90, 2.16), Vector3(2.76, 1.90, 2.16), Vector3(2.76, 2.17, 2.16), Vector3(2.14, 2.17, 2.16)]); quad("dark", [Vector3(1.88, 1.90, 1.90), Vector3(2.14, 1.90, 2.16), Vector3(2.14, 2.17, 2.16), Vector3(1.88, 2.17, 1.90)])
	rbx("dark", Vector3(0.62, 0.32, 2.72), Vector3(2.19, 2.01, -2.62), 0.015); rbx("dark", Vector3(0.60, 0.05, 0.70), Vector3(2.19, 1.98, -0.89), 0.012); for z: float in [1.6, 0.6, -0.4, -1.6, -2.6, -3.6]: bar("dark", Vector3(1.70, 1.84, z), Vector3(3.0 if z > -0.5 else 2.46, 1.88, z), 0.05, 0.09)
	for i in 14: for j in 6: bx("steel", Vector3(0.05, 0.006, 0.012), Vector3(1.98 + j * 0.19, 2.173, 1.78 - i * 0.165), Vector3(0, 0.6 if (i + j) % 2 == 0 else -0.6, 0))      # рифление
	for i in 16: for j in 3: bx("steel", Vector3(0.05, 0.006, 0.012), Vector3(1.99 + j * 0.19, 2.173, -1.35 - i * 0.165), Vector3(0, 0.6 if (i + j) % 2 == 0 else -0.6, 0))
	var y1 := 3.09; var ym := 2.52
	for q: Array in [[[Vector3(1.94, 0, 1.92), Vector3(2.16, 0, 2.13), Vector3(2.75, 0, 2.13), Vector3(3.03, 0, 1.88), Vector3(3.03, 0, -0.50)], [0, 1, 2, 3]], [[Vector3(2.48, 0, -1.28), Vector3(2.48, 0, -3.96), Vector3(1.93, 0, -3.96)], [1]]]:
		var P: Array = q[0]; var a := []; var b := []; for p: Vector3 in P: a.append(p + Vector3(0, y1, 0)); b.append(p + Vector3(0, ym, 0))
		a.insert(0, P[0] + Vector3(0, 2.02, 0)); a.append(P[-1] + Vector3(0, 2.02, 0)); tb("dark", bend(a, 0.10), 0.022, 10); tb("dark", b, 0.017, 8); for i: int in q[1]: tb("dark", [P[i] + Vector3(0, 1.98, 0), P[i] + Vector3(0, y1, 0)], 0.022, 10)
	for z: float in [1.39, 0.87, 0.25]: tb("dark", [Vector3(3.03, 1.98, z), Vector3(3.03, y1, z)], 0.022, 10); rbx("dark", Vector3(0.05, 0.30, 0.07), Vector3(3.045, 2.10, z), 0.01)
	for z: float in [-1.74, -2.38, -3.03, -3.68]: tb("dark", [Vector3(2.48, 1.98, z), Vector3(2.48, y1, z)], 0.022, 10); rbx("dark", Vector3(0.05, 0.30, 0.07), Vector3(2.495, 2.10, z), 0.01)
	# стойки входа с высокими поручнями и трап к гусенице
	for z: float in [-0.40, -1.36]: rbx("dark", Vector3(0.05, 1.28, 0.09), Vector3(2.52, 2.47, z), 0.012)
	for z: float in [-0.58, -1.20]: tb("dark", bend([Vector3(2.46, 1.98, z), Vector3(2.50, 1.50, z), Vector3(2.50, 1.46, z)], 0.02), 0.020, 8)
	rbx("dark", Vector3(0.18, 0.03, 0.62), Vector3(2.48, 1.50, -0.89), 0.008); rbx("dark", Vector3(0.18, 0.03, 0.62), Vector3(2.45, 1.75, -0.89), 0.008)
	# зеркало на перилах
	tb("dark", bend([Vector3(3.03, 3.05, 1.88), Vector3(3.10, 3.40, 2.00), Vector3(3.10, 3.50, 2.06)], 0.06), 0.014, 8); mir(Vector3(3.10, 3.42, 2.08), Vector3(CX, FL + 1.24, 0.70), 0.26, 0.40, 0.06, Vector3(0.02, -0.18, -1))
## Правый борт: чёрный короб радиаторов с жалюзи, жёлтая решётка, передняя площадка с лестницей
func _right() -> void:
	var x := -XR; rbx("dark", Vector3(0.46, 1.97, 2.015), Vector3(x - 0.09, 2.985, -3.05), 0.05); pan("dark", _x(-1.0, XR + 0.335), rrect(-3.98, 2.06, -2.12, 3.90, 0.05), [rrect(-3.86, 2.30, -2.40, 3.74, 0.03)], 0.03); bx("black", Vector3(0.006, 1.44, 1.46), Vector3(x - 0.324, 3.02, -3.13))
	for i in 17: rbx("dark", Vector3(0.050, 0.012, 1.46), Vector3(x - 0.330, 2.35 + i * 0.084, -3.13), 0.004, Vector3(0, 0, 0.70))
	for q: Array in [[-0.03, 1.20, 1.90, 3.44], [-1.25, -2.02, 1.90, 2.30]]: door(-1.0, XR, q[0], q[1], q[2], q[3])
	pan("body", _x(-1.0, XR + 0.012), rrect(-1.99, 2.32, -1.28, 3.40, 0.03), [rrect(-1.94, 2.38, -1.33, 3.34, 0.02)], 0.014); for i in 20: rbx("body", Vector3(0.022, 0.010, 0.61), Vector3(x - 0.006, 2.40 + i * 0.0485, -1.635), 0.003, Vector3(0, 0, 0.6)); bx("black", Vector3(0.003, 0.014, 0.61), Vector3(x - 0.002, 2.424 + i * 0.0485, -1.635))
	seam(-1.0, XR + 0.002, Vector2(1.22, 3.45), Vector2(-2.0, 3.45)); bar("body", Vector3(x - 0.01, 1.90, -4.0), Vector3(x - 0.01, 1.90, 1.22), 0.03, 0.10)
	# передняя площадка и лестница на бак
	rbx("dark", Vector3(0.64, 0.05, 0.80), Vector3(x - 0.32, 2.02, 0.82), 0.015); rbx("dark", Vector3(0.80, 0.05, 0.42), Vector3(x + 0.30, 2.02, 1.46), 0.015); for z: float in [0.50, 1.14]: bar("dark", Vector3(x + 0.05, 1.86, z), Vector3(x - 0.60, 1.96, z), 0.05, 0.09)
	hoop(Vector3(x - 0.62, 2.04, 0.45), Vector3(x - 0.62, 2.04, 1.18), 1.08, 0.022, true, "dark"); tb("dark", bend([Vector3(x - 0.60, 2.04, 1.20), Vector3(x - 0.60, 3.12, 1.20), Vector3(x + 0.10, 3.12, 1.62), Vector3(x + 0.10, 2.04, 1.62)], 0.10), 0.022, 10)
	for i in 4: rbx("dark", Vector3(0.40, 0.035, 0.16), Vector3(x + 0.42, 2.40 + i * 0.32, 1.33), 0.008)
	for c: float in [0.20, 0.64]: tb("dark", bend([Vector3(x + c, 2.05, 1.42), Vector3(x + c, 3.62, 1.36), Vector3(x + c, 4.55, 1.22), Vector3(x + c, 4.55, 0.86), Vector3(x + c, 3.64, 0.86)], 0.10), 0.020, 10)
	tb("dark", bend([Vector3(x - 0.60, 3.00, 1.20), Vector3(x - 0.66, 3.40, 1.30), Vector3(x - 0.66, 3.50, 1.36)], 0.06), 0.014, 8); mir(Vector3(x - 0.66, 3.44, 1.38), Vector3(CX, FL + 1.24, 0.70), 0.26, 0.40, 0.06, Vector3(-0.04, -0.18, -1))
	rbx("body", Vector3(0.86, 0.26, 0.30), Vector3(x + 0.43, 1.98, 1.32), 0.02); lamp(Vector3(x + 0.20, 2.36, 1.52), Vector3(0, -0.25, 1.0), 0.085); lamp(Vector3(1.10, 2.10, 1.90), Vector3(0, -0.25, 1.0), 0.085)
## Колодец между кабиной и баками: распределитель, трубы, рукава к стреле
func _well() -> void:
	rbx("body", Vector3(0.62, 0.30, 0.90), Vector3(0.02, 2.40, -1.42), 0.03); for i in 7: rbx("body", Vector3(0.60, 0.16, 0.10), Vector3(0.02, 2.62, -1.78 + i * 0.125), 0.015); for sd: float in [-1.0, 1.0]: cyl("steel", Vector3(0.02 + sd * 0.30, 2.62, -1.78 + i * 0.125), Vector3(0.02 + sd * 0.40, 2.62, -1.78 + i * 0.125), 0.040, 12)
	for i in 8:
		var x := -0.42 + i * 0.12; tb("body", bend([Vector3(x * 0.6, 2.70, -1.10 - (i % 3) * 0.14), Vector3(x * 0.6, 2.86 + (i % 3) * 0.07, -1.00), Vector3(x, 2.80 + (i % 3) * 0.07, -0.30), Vector3(x, 3.02, 0.02)], 0.12), 0.032, 10)
		cyl("steel", Vector3(x, 2.98, 0.02), Vector3(x, 3.08, 0.02), 0.044, 6)
	turn("body", Vector3(0.54, 2.05, -0.55), Vector3(0.54, 3.05, -0.55), [Vector2(0.0, 0.0), Vector2(0.12, 0.0), Vector2(0.12, 0.42), Vector2(0.14, 0.43), Vector2(0.14, 0.48), Vector2(0.0, 0.50)], 24); turn("body", Vector3(0, 2.15, -0.45), Vector3(0, 3.15, -0.45), [Vector2(0.30, 0.0), Vector2(0.30, 0.18), Vector2(0.21, 0.22), Vector2(0.21, 0.62), Vector2(0.16, 0.66), Vector2(0.0, 0.67)], 30); bolts(Vector3(0, 2.33, -0.45), Vector3(0, 1, 0), 0.26, 12, 0.014, 0.02)      # мотор поворота
	for i in 5: tb("hose", bend([Vector3(-0.34 + i * 0.05, 2.30, -1.0), Vector3(-0.50, 2.28 + i * 0.06, -0.60), Vector3(-0.56 + i * 0.03, 2.30, 0.30)], 0.16), 0.017, 8)

# ================= рабочее оборудование =================
const BM_T := [1161, 4195, 2198, 4846, 3108, 5427, 3588, 5616, 4169, 5718, 4630, 5655, 5079, 5490, 5686, 5111, 7000, 4378, 7500, 4040]
const BM_B := [7500, 3424, 7000, 3531, 5281, 3969, 4599, 4125, 4017, 4201, 3499, 4151, 3006, 4011, 2198, 3721, 1757, 3572]
func _boom() -> void:
	var O := v2(BM_T); O.append_array(v2(BM_B)); O.append_array(v2([1180, 3290, 760, 3010, 470, 2960, 260, 3120, 250, 3330, 480, 3620, 800, 3930])); var H := 0.460
	pan("body", _x(1.0, H), _s(1.0, O), [], H * 2.0)
	var T := v2([480, 3625, 800, 3935]); T.append_array(v2(BM_T)); var B := v2(BM_B); B.append_array(v2([1180, 3290, 760, 3010])); strip("body", T, -H - 0.035, H + 0.035, -0.030); strip("body", B, -H - 0.035, H + 0.035, -0.030)      # полки коробчатой балки шире стенок
	for sd: float in [-1.0, 1.0]:
		for q: Array in [[5.690, 5.105, 5.290, 3.965], [2.60, 5.09, 2.95, 3.98]]: tb("body", [Vector3(sd * (H + 0.001), q[1], q[0]), Vector3(sd * (H + 0.001), q[3], q[2])], 0.007, 6, false)      # сварные швы стенок
		turn("body", Vector3(sd * (H - 0.02), BR.y, BR.z), Vector3(sd * 0.60, BR.y, BR.z), [Vector2(0.0, 0.0), Vector2(0.37, 0.0), Vector2(0.37, 0.045), Vector2(0.21, 0.065), Vector2(0.17, 0.09), Vector2(0.0, 0.09)], 40); cyl("steel", Vector3(sd * 0.45, BR.y, BR.z), Vector3(sd * 0.735, BR.y, BR.z), 0.085, 26); turn("body", Vector3(sd * 0.700, BR.y, BR.z), Vector3(sd * 0.745, BR.y, BR.z), [Vector2(0.0, 0.0), Vector2(0.135, 0.0), Vector2(0.135, 0.03), Vector2(0.0, 0.04)], 28); bolts(Vector3(sd * 0.735, BR.y, BR.z), Vector3(sd, 0, 0), 0.10, 4, 0.012, 0.012)
		# проушина рукояти: литая щека с бобышкой
		pan("body", _x(sd, H + 0.02), rpoly(Array(_s(sd, v2([7000, 4378, 7000, 3531, 7600, 3400, 8080, 3150, 8330, 3120, 8590, 3330, 8600, 3560, 8420, 3780, 8160, 3830]))), 0.09), [], 0.105); turn("body", Vector3(sd * 0.36, Q0.y, Q0.z), Vector3(sd * 0.56, Q0.y, Q0.z), [Vector2(0.0, 0.0), Vector2(0.27, 0.0), Vector2(0.27, 0.165), Vector2(0.24, 0.195), Vector2(0.0, 0.20)], 36); bolts(Vector3(sd * 0.558, Q0.y, Q0.z), Vector3(sd, 0, 0), 0.20, 8, 0.015, 0.016); cyl("steel", Vector3(sd * 0.555, Q0.y, Q0.z), Vector3(sd * 0.562, Q0.y, Q0.z), 0.13, 28)
		# кронштейн цилиндра рукояти
		pan("body", _x(sd, 0.235), rpoly(Array(_s(sd, v2([5420, 5250, 4780, 5890, 4330, 6230, 4130, 6285, 3950, 6200, 3850, 5950, 3560, 5700, 3180, 5420, 4170, 5600]))), 0.05), [], 0.050); turn("body", Vector3(sd * 0.17, SB.y, SB.z), Vector3(sd * 0.275, SB.y, SB.z), [Vector2(0.0, 0.0), Vector2(0.175, 0.0), Vector2(0.175, 0.09), Vector2(0.0, 0.105)], 30)
		lamp(Vector3(sd * 0.56, 5.36, 3.60), Vector3(sd * 0.12, -0.45, 1.0), 0.10); rbx("body", Vector3(0.10, 0.10, 0.16), Vector3(sd * 0.50, 5.36, 3.52), 0.015)
		# пятка
		turn("body", Vector3(sd * 0.40, P0.y, P0.z), Vector3(sd * 0.645, P0.y, P0.z), [Vector2(0.0, 0.0), Vector2(0.255, 0.0), Vector2(0.255, 0.245), Vector2(0.0, 0.245)], 34); pan("body", _x(sd, 0.60), _s(sd, v2([1700, 3700, 1700, 4340, 1161, 4080, 700, 3800, 440, 3440, 480, 3020, 760, 3040, 1180, 3320])), [], 0.16)
	rbx("body", Vector3(0.70, 0.30, 0.05), Vector3(0, 3.73, 7.50), 0.01, Vector3(0.5, 0, 0))
	# трубы вдоль спины стрелы с хомутами, рукава у пятки и к рукояти
	var S := v2([620, 4060, 1161, 4195, 2198, 4846, 3108, 5427, 3588, 5616, 4169, 5718, 4630, 5655, 5079, 5490, 5686, 5111, 6900, 4434]); var N := []
	for i in S.size(): var t: Vector2 = (S[mini(i + 1, S.size() - 1)] - S[maxi(i - 1, 0)]).normalized(); N.append(Vector2(-t.y, t.x) * Vector2(1, 1) * (1.0 if t.x >= 0.0 else -1.0))
	for sd: float in [-1.0, 1.0]:
		for i in 4:
			var x := sd * (0.285 + i * 0.052); var P := []; for j in S.size(): var p: Vector2 = S[j] + N[j] * (0.085 if j > 0 else 0.10); P.append(Vector3(x, p.y, p.x))
			tb("body", bend(P, 0.16), 0.0225 if i < 2 else 0.018, 10); cyl("steel", P[-1] - Vector3(0, -0.02, 0.05), P[-1] + Vector3(0, -0.02, 0.05), 0.032, 6)
		for j: int in [2, 3, 5, 6, 7, 8]: var p: Vector2 = S[j] + N[j] * 0.085; var a := atan2(N[j].x, N[j].y); rbx("body", Vector3(0.24, 0.060, 0.055), Vector3(sd * 0.363, p.y, p.x), 0.012, Vector3(a, 0, 0)); rbx("body", Vector3(0.20, 0.07, 0.03), Vector3(sd * 0.363, p.y - N[j].y * 0.05, p.x - N[j].x * 0.05), 0.006, Vector3(a, 0, 0))
func _arm() -> void:
	var O := v2([5830, 1030, 5960, 1190, 8236, 3739, 8834, 3700, 9340, 3860, 9621, 3930, 9790, 3945, 9915, 3850, 9925, 3690, 9997, 3490, 9980, 3270, 9880, 3090, 9775, 3000, 9600, 2990, 8937, 2774, 6803, 1303, 6400, 1029, 6120, 790, 5930, 765, 5810, 860]); var H := 0.330
	pan("body", _x(1.0, H), rpoly(Array(_s(1.0, O)), 0.03), [], H * 2.0); strip("body", v2([6050, 1290, 8130, 3620]), -H - 0.03, H + 0.03, -0.028); strip("body", v2([9500, 2960, 8937, 2774, 6803, 1303, 6480, 1085]), -H - 0.03, H + 0.03, -0.028)
	turn("body", Vector3(-0.355, Q0.y, Q0.z), Vector3(0.355, Q0.y, Q0.z), [Vector2(0.0, 0.0), Vector2(0.325, 0.0), Vector2(0.325, 0.71), Vector2(0.0, 0.71)], 40); turn("body", Vector3(-0.30, T0.y, T0.z), Vector3(0.30, T0.y, T0.z), [Vector2(0.0, 0.0), Vector2(0.175, 0.0), Vector2(0.175, 0.60), Vector2(0.0, 0.60)], 34); turn("body", Vector3(-0.37, LA.y, LA.z), Vector3(0.37, LA.y, LA.z), [Vector2(0.0, 0.0), Vector2(0.15, 0.0), Vector2(0.15, 0.74), Vector2(0.0, 0.74)], 30)
	for sd: float in [-1.0, 1.0]:
		for q: Array in [[8.65, 3.66, 8.42, 2.45], [6.95, 2.30, 6.86, 1.36], [9.35, 3.80, 9.50, 3.00]]: tb("body", [Vector3(sd * (H + 0.001), q[1], q[0]), Vector3(sd * (H + 0.001), q[3], q[2])], 0.007, 6, false)
		# вилка штока цилиндра рукояти и проушины цилиндров ковша
		pan("body", _x(sd, 0.250), rpoly(Array(_s(sd, v2([9300, 3780, 9560, 4000, 9760, 4045, 9930, 3960, 9990, 3760, 9930, 3520, 9500, 3450]))), 0.08), [], 0.055); turn("body", Vector3(sd * 0.19, SR.y, SR.z), Vector3(sd * 0.300, SR.y, SR.z), [Vector2(0.0, 0.0), Vector2(0.19, 0.0), Vector2(0.19, 0.095), Vector2(0.0, 0.11)], 28)
		for c: float in [0.055, 0.325]: pan("body", _x(sd, c + 0.022), rpoly(Array(_s(sd, v2([9880, 3420, 9950, 3150, 9850, 2980, 9680, 2960, 9540, 3060, 9480, 3280]))), 0.06), [], 0.044)
		cyl("steel", Vector3(sd * 0.03, KB.y, KB.z), Vector3(sd * 0.37, KB.y, KB.z), 0.060, 20); cyl("steel", Vector3(sd * 0.36, LA.y, LA.z), Vector3(sd * 0.52, LA.y, LA.z), 0.070, 22); cyl("steel", Vector3(sd * 0.30, T0.y, T0.z), Vector3(sd * 0.51, T0.y, T0.z), 0.090, 24)
		tb("body", bend([Vector3(sd * 0.36, 3.60, 9.12), Vector3(sd * 0.36, 3.20, 9.50), Vector3(sd * 0.30, 2.98, 9.62)], 0.12), 0.022, 10); tb("hose", bend([Vector3(sd * 0.30, 2.98, 9.62), Vector3(sd * 0.26, 2.80, 9.66), Vector3(sd * 0.21, 2.93, 9.50)], 0.08), 0.022, 10)
		tb("body", bend([Vector3(sd * 0.19, 3.00, 9.46), Vector3(sd * 0.19, 2.90, 9.55), Vector3(sd * 0.19, 1.65, 7.86), Vector3(sd * 0.19, 1.74, 7.78)], 0.06), 0.018, 10)      # труба к штоковой полости
	rbx("body", Vector3(0.50, 0.03, 0.62), Vector3(0, 3.90, 9.05), 0.01, Vector3(-0.28, 0, 0))
## Рычаг (пара литых щёк с распоркой) и тяга ковша
func _rocker() -> void:
	for sd: float in [-1.0, 1.0]:
		pan("body", _x(sd, 0.470), rpoly(Array(_s(sd, v2([6430, 1460, 6570, 1380, 6580, 1240, 6420, 1040, 6230, 610, 6030, 280, 5980, 90, 5850, 5, 5720, 60, 5700, 210, 5960, 540, 6170, 960, 6290, 1350]))), 0.07), [], 0.085); for p: Vector3 in [LA, LJ]: turn("body", p + Vector3(sd * 0.375, 0, 0), p + Vector3(sd * 0.505, 0, 0), [Vector2(0.0, 0.0), Vector2(0.150, 0.0), Vector2(0.150, 0.11), Vector2(0.13, 0.13), Vector2(0.0, 0.13)], 28); cyl("steel", p + Vector3(sd * 0.50, 0, 0), p + Vector3(sd * 0.512, 0, 0), 0.075, 20)
	cyl("steel", LJ - Vector3(0.50, 0, 0), LJ + Vector3(0.50, 0, 0), 0.075, 24); cyl("body", Vector3(-0.39, 0.72, 6.20), Vector3(0.39, 0.72, 6.20), 0.085, 22)
func _tie() -> void:
	for sd: float in [-1.0, 1.0]: pan("body", _x(sd, 0.365), rpoly(Array(_s(sd, v2([5850, 320, 5990, 220, 5970, 60, 5850, -5, 5720, 60, 5160, 640, 5010, 672, 4870, 760, 4860, 930, 5000, 1010, 5170, 960, 5400, 765, 5720, 545]))), 0.07), [], 0.075); for p: Vector3 in [LJ, LK]: cyl("body", p + Vector3(sd * 0.285, 0, 0), p + Vector3(sd * 0.372, 0, 0), 0.155, 28)
	rbx("body", Vector3(0.62, 0.20, 0.40), Vector3(0, 0.52, 5.42), 0.05, Vector3(-0.69, 0, 0)); cyl("steel", LK - Vector3(0.37, 0, 0), LK + Vector3(0.37, 0, 0), 0.080, 24)
const BK := [5396, 3086, 5114, 2918, 4973, 2848, 4880, 2777, 4779, 2697, 4685, 2596, 4611, 2482, 4557, 2368, 4510, 2234, 4477, 2099, 4457, 1979, 4457, 1911, 4477, 1737, 4537, 1536, 4591, 1415, 4671, 1294, 4792, 1200, 4953, 1146, 5170, 1090, 5360, 940]
## Ковш SP 6,7 м³: 2,53 м по кромке, пять зубьев, накладки на пятке и боковинах
func _bucket() -> void:
	var S := v2(BK); var W := 1.235; var side := v2([5850, 3330, 5985, 3160, 5905, 2550, 5970, 1850, 5950, 1210, 5410, 900])
	var R := S.duplicate(); R.reverse(); strip("buck", [Vector2(5.68, 3.25)] + S, -W, W, 0.045); var P := side.duplicate(); P.append_array(R)
	for sd: float in [-1.0, 1.0]:
		pan("buck", _x(sd, W), _s(sd, P), [], 0.050); strip("pol", v2([5985, 3160, 5905, 2550, 5970, 1850, 5950, 1210]) if sd > 0.0 else v2([5985, 3160, 5905, 2550, 5970, 1850, 5950, 1210]), sd * W - 0.05, sd * W + 0.05, 0.045)
		for q: Array in [[6010, 3150, 5930, 2540, 5760, 2600, 5740, 3010], [5925, 2480, 5990, 1880, 5770, 1960, 5745, 2350]]: pan("edge", _x(sd, W + 0.040), rpoly(Array(_s(sd, v2(q))), 0.05), [], 0.036)      # боковые защитные накладки
		for z: float in [5.45, 5.52]: tb("buck", [Vector3(sd * (W + 0.002), 3.05, z), Vector3(sd * (W + 0.002), 1.15, z + 0.12)], 0.008, 6, false)
		pan("buck", _x(sd, W + 0.022), rpoly(Array(_s(sd, v2([5396, 3040, 5000, 2830, 4640, 2460, 4500, 1980, 4720, 2000, 4860, 2420, 5180, 2640, 5400, 2700]))), 0.05), [], 0.024)
		for y: float in [0.440, 0.0]:      # щёки подвеса
			if y == 0.0 and sd < 0.0: continue
			pan("buck", _x(sd, 0.485) if y > 0.0 else _x(1.0, 0.045), rpoly(Array(_s(sd if y > 0.0 else 1.0, v2([4900, 1190, 4850, 860, 4930, 700, 5080, 672, 5420, 775, 5760, 800, 5940, 765, 6100, 810, 6155, 950, 6120, 1100, 5970, 1230, 5700, 1500, 5000, 1420] if y > 0.0 else [4900, 1190, 5400, 1000, 5900, 1230, 5700, 1500, 5000, 1420]))), 0.05), [], 0.09)
		for p: Vector3 in [T0, LK]: turn("buck", p + Vector3(sd * 0.385, 0, 0), p + Vector3(sd * 0.525, 0, 0), [Vector2(0.0, 0.0), Vector2(0.185, 0.0), Vector2(0.185, 0.12), Vector2(0.16, 0.14), Vector2(0.0, 0.14)], 30); cyl("steel", p + Vector3(sd * 0.52, 0, 0), p + Vector3(sd * 0.535, 0, 0), 0.080, 22); bolts(p + Vector3(sd * 0.525, 0, 0), Vector3(sd, 0, 0), 0.12, 3, 0.012, 0.012)
	strip("buck", v2([5410, 905, 5700, 1130, 5950, 1215]), -W, W, 0.05); rbx("buck", Vector3(W * 2.0, 0.16, 0.12), Vector3(0, 1.21, 5.90), 0.03)
	# режущая кромка, адаптеры, коронки, межзубовые накладки, пяточные накладки
	var d := Vector2(0.870, 0.493); var B := Basis(Vector3.RIGHT, -atan2(d.y, d.x)); var o := Vector3(0, 3.235, 5.660); var X0 := F; F = X0 * Transform3D(B, o); rbx("edge", Vector3(W * 2.0 + 0.03, 0.085, 0.42), Vector3(0, -0.005, 0.12), 0.02)
	for i in 5:
		var x := -1.10 + i * 0.55; rbx("edge", Vector3(0.20, 0.19, 0.40), Vector3(x, 0, 0.26), 0.03); loft("pol", [_rc(x, 0.105, 0.100, 0.40), _rc(x, 0.115, 0.105, 0.46), _rc(x, 0.090, 0.062, 0.64), _rc(x, 0.075, 0.020, 0.775)]); for sd: float in [-1.0, 1.0]: cyl("steel", Vector3(x + sd * 0.10, 0, 0.42), Vector3(x + sd * 0.122, 0, 0.42), 0.026, 12)
		if i < 4: rbx("edge", Vector3(0.32, 0.13, 0.20), Vector3(x + 0.275, 0, 0.29), 0.04)
	F = X0
	for i in 8: var q: Vector2 = S[1 + i]; var n: Vector2 = (S[2 + i] - S[i]).normalized(); for x: float in [-0.95, -0.32, 0.32, 0.95]: rbx("edge", Vector3(0.16, 0.030, 0.13), Vector3(x, q.y, q.x) + Vector3(0, n.x, -n.y) * -0.004 - Vector3(0, 0, 0.0), 0.008, Vector3(-atan2(n.y, n.x), 0, 0))
	for x: float in [-0.72, 0.72]: turn("steel", Vector3(x - 0.02, 1.60, 4.42), Vector3(x + 0.02, 1.60, 4.42), [Vector2(0.03, 0.0), Vector2(0.075, 0.0), Vector2(0.075, 0.04), Vector2(0.03, 0.04), Vector2(0.03, 0.0)], 20)
static func _rc(x: float, w: float, h: float, z: float) -> PackedVector3Array: return PackedVector3Array([Vector3(x - w, -h, z), Vector3(x + w, -h, z), Vector3(x + w, h, z), Vector3(x - w, h, z)])

# ================= кабина =================
const CX := 1.300
const FL := 2.360
const CI := 0.745      # внутренняя (правая) стенка
const CO := 1.860      # наружная (левая)
const CZ := 0.040      # задняя стенка
const RF := 4.080
func _cab() -> void:
	rbx("body", Vector3(1.13, 0.52, 1.88), Vector3(1.31, 2.10, 0.92), 0.03); for q: Array in [[1.70, 2.25], [1.09, 2.29], [0.45, 2.25]]: cyl("black", Vector3(CO + 0.012, q[1], q[0]), Vector3(CO + 0.018, q[1], q[0]), 0.026, 14)
	# борта кабины: чёрная рама, жёлтый низ, окна двери и заднее
	var side := v2([1800, 2380, 1812, 2740, 1690, 3560, 1610, 3960, 1500, 4060, 260, 4060, 60, 3900, 40, 2380])
	var low := v2([1812, 2380, 1812, 2740, 1660, 2740, 1430, 2560, 1360, 2420, 820, 2620, 250, 2960, 240, 4040, 180, 4020, 40, 3820, 40, 2380])
	var hl := [[rpoly([Vector2(1.655, 3.20), Vector2(1.560, 3.82), Vector2(1.490, 3.865), Vector2(0.880, 3.865), Vector2(0.860, 3.84), Vector2(0.860, 3.20)], 0.05), rpoly([Vector2(1.610, 3.05), Vector2(0.920, 3.05), Vector2(0.905, 2.77), Vector2(1.450, 2.56), Vector2(1.625, 2.76)], 0.05), rpoly([Vector2(0.700, 3.21), Vector2(0.700, 3.85), Vector2(0.345, 3.85), Vector2(0.310, 3.38)], 0.05)], [rpoly([Vector2(1.660, 2.86), Vector2(1.560, 3.83), Vector2(1.480, 3.88), Vector2(0.360, 3.88), Vector2(0.300, 3.82), Vector2(0.300, 2.86)], 0.06)]]
	for i in 2:
		var sd := 1.0 if i == 0 else -1.0; var X := _x(1.0, CO) if i == 0 else sheet(Vector3(CI, 0, 0), Vector3.BACK, Vector3.UP); var hs: Array = []
		for h: PackedVector2Array in hl[i]: var g := PackedVector2Array(); for p in h: g.append(Vector2(-sd * p.x, p.y))
		for h: PackedVector2Array in hl[i]: hs.append(ccw(PackedVector2Array(Array(h).map(func(p: Vector2) -> Vector2: return Vector2(-sd * p.x, p.y)))))
		pan("dark", X, _s(sd, side), hs, 0.045, "liner"); for h: PackedVector2Array in hs: pane(X, h)
		if i == 0: pan("body", X.translated_local(Vector3(0, 0, 0.010)), _s(sd, low), [], 0.008)
	# дверь: щель, петли, ручка, стекло сдвижное
	var DR := []; for p: Vector2 in rpoly(v2([1735, 2470, 1705, 3000, 1590, 3940, 1500, 3990, 800, 3990, 790, 2470]), 0.05): DR.append(Vector3(CO + 0.012, p.y, p.x))
	DR.append(DR[0]); tb("black", DR, 0.007, 6, false); for y: float in [2.62, 3.12, 3.80]: cyl("black", Vector3(CO + 0.026, y - 0.06, 0.785), Vector3(CO + 0.026, y + 0.06, 0.785), 0.018, 12)
	rbx("black", Vector3(0.03, 0.09, 0.16), Vector3(CO + 0.020, 3.12, 1.63), 0.012); tb("black", [Vector3(CO - 0.012, 3.86, 1.23), Vector3(CO - 0.012, 3.20, 1.29)], 0.009, 6); tb("dark", bend([Vector3(CO + 0.015, 2.62, 0.74), Vector3(CO + 0.075, 2.62, 0.74), Vector3(CO + 0.075, 3.60, 0.74), Vector3(CO + 0.015, 3.60, 0.74)], 0.05), 0.015, 10)
	for i in 7: bx("black", Vector3(0.006, 0.016, 0.20), Vector3(CO + 0.016, 2.66 + i * 0.030, 0.60), Vector3(-0.12, 0, 0))      # жалюзи отопителя
	# лоб: ветровое стекло и нижнее, жёлтая полоса под ним
	var a := Vector3(CI, 2.70, 1.800); var b := Vector3(CI, 3.985, 1.610); var v := (b - a).normalized(); var X := sheet(a + Vector3(0, 0, 0.012), Vector3.RIGHT, v); var W := CO - CI; var L := a.distance_to(b); var h1 := rrect(0.07, 0.30, W - 0.07, L - 0.07, 0.06); var h2 := rrect(0.07, 0.03, W - 0.07, 0.24, 0.04)
	pan("dark", X, PackedVector2Array([Vector2(0, -0.02), Vector2(W, -0.02), Vector2(W, L), Vector2(0, L)]), [h1, h2], 0.045, "liner"); pane(X, h1); pane(X, h2); pan("body", sheet(Vector3(CI, 0, 1.812), Vector3.RIGHT, Vector3.UP), rrect(0, 2.38, W, 2.70, 0.02), [], 0.05)
	# дворник — Wipers
	pan("dark", sheet(Vector3(CO, 0, CZ), Vector3.LEFT, Vector3.UP), rrect(0, 2.38, W, RF - 0.03, 0.02), [rrect(0.10, 3.06, W - 0.10, 3.82, 0.07)], 0.045, "liner"); pane(sheet(Vector3(CO, 0, CZ), Vector3.LEFT, Vector3.UP), rrect(0.10, 3.06, W - 0.10, 3.82, 0.07))
	# крыша с козырьком, фары, маяк, антенна
	rbx("dark", Vector3(W + 0.02, 0.09, 1.50), Vector3(1.3025, RF - 0.015, 0.80), 0.035); rbx("dark", Vector3(W + 0.02, 0.045, 0.40), Vector3(1.3025, RF + 0.010, 1.68), 0.018); for x: float in [CI + 0.03, CO - 0.03]: pan("dark", sheet(Vector3(x + 0.01, 0, 0), Vector3(0, 0, -1), Vector3.UP), PackedVector2Array([Vector2(-1.86, 4.07), Vector2(-1.55, 4.07), Vector2(-1.60, 3.84), Vector2(-1.68, 3.84)]), [], 0.02)
	for x: float in [0.90, 1.16, 1.44, 1.70]: lamp(Vector3(x, RF + 0.11, 1.62), Vector3(0, -0.28, 1.0), 0.075)
	turn("black", Vector3(1.66, RF + 0.03, 0.30), Vector3(1.66, RF + 1.03, 0.30), [Vector2(0.075, 0.0), Vector2(0.075, 0.035), Vector2(0.0, 0.035)], 20); turn("amber", Vector3(1.66, RF + 0.065, 0.30), Vector3(1.66, RF + 1.065, 0.30), [Vector2(0.065, 0.0), Vector2(0.065, 0.11), Vector2(0.048, 0.15), Vector2(0.0, 0.16)], 22); tb("black", [Vector3(0.86, RF + 0.02, 0.22), Vector3(0.80, RF + 0.95, 0.02)], 0.005, 6)
## Кабина внутри: по фото PC1250-7 — серые пульты, джойстики в гофре, красный рычаг блокировки, монитор справа, рычаги и педали хода
func _cabin() -> void:
	rbx("mat", Vector3(1.03, 0.03, 1.66), Vector3(CX, FL + 0.010, 0.90), 0.008); for i in 22: bx("mat", Vector3(0.52, 0.010, 0.012), Vector3(CX, FL + 0.030, 1.10 + i * 0.027))
	pan("liner2", sheet(Vector3(0, RF - 0.075, 0), Vector3.FORWARD, Vector3.RIGHT), rrect(-1.56, CI + 0.05, -0.09, CO - 0.05, 0.04), [], 0.02)
	seat(Vector3(CX, FL + 0.02, 0.60), 0.0, false)
	for sd: float in [-1.0, 1.0]:
		tb("cloth", bend([Vector3(CX + sd * 0.29, FL + 0.70, 0.42), Vector3(CX + sd * 0.30, FL + 0.66, 0.80)], 0.03), 0.045, 12); tb("black", [Vector3(CX + sd * 0.27, FL + 0.52, 0.42), Vector3(CX + sd * 0.29, FL + 0.70, 0.42)], 0.016, 8)      # подлокотники
		var L := 0.62 if sd > 0.0 else 0.80; rbx("grey", Vector3(0.185, 0.21, L), Vector3(CX + sd * 0.40, FL + 0.44, 1.02 - L * 0.5), 0.045); rbx("liner", Vector3(0.14, 0.34, L * 0.75), Vector3(CX + sd * 0.40, FL + 0.18, 0.92 - L * 0.5), 0.02)      # пульт на стойке
		var j := Vector3(CX + sd * 0.385, FL + 0.535, 0.93); turn("rubber", j, j + Vector3.UP, [Vector2(0.075, 0.0), Vector2(0.078, 0.012), Vector2(0.062, 0.024), Vector2(0.068, 0.038), Vector2(0.052, 0.050), Vector2(0.058, 0.064), Vector2(0.043, 0.076), Vector2(0.048, 0.090), Vector2(0.034, 0.102), Vector2(0.038, 0.116), Vector2(0.020, 0.130), Vector2(0.0, 0.132)], 22); stick(j + Vector3(0, 0.085, 0), Vector3(0.12, 0, -sd * 0.06), 0.16)
	# левый пульт: круглый нос с рычагом блокировки, у двери поручень-скоба
	turn("grey", Vector3(CX + 0.32, FL + 0.43, 1.04), Vector3(CX + 0.48, FL + 0.43, 1.04), [Vector2(0.0, 0.0), Vector2(0.095, 0.0), Vector2(0.105, 0.02), Vector2(0.105, 0.14), Vector2(0.09, 0.16), Vector2(0.0, 0.16)], 26); turn("red", Vector3(CX + 0.48, FL + 0.44, 1.05), Vector3(CX + 0.52, FL + 0.44, 1.05), [Vector2(0.0, 0.0), Vector2(0.050, 0.0), Vector2(0.050, 0.03), Vector2(0.0, 0.035)], 20); rbx("white", Vector3(0.022, 0.13, 0.055), Vector3(CX + 0.500, FL + 0.37, 1.07), 0.010); tb("red", [Vector3(CX + 0.505, FL + 0.32, 1.08), Vector3(CX + 0.510, FL + 0.17, 1.09)], 0.011, 8)
	tb("grey", bend([Vector3(CO - 0.09, FL + 0.10, 0.80), Vector3(CO - 0.09, FL + 0.18, 0.98), Vector3(CO - 0.09, FL + 0.55, 1.02), Vector3(CO - 0.09, FL + 0.92, 0.90), Vector3(CO - 0.09, FL + 0.94, 0.76)], 0.10), 0.017, 10)
	var TL := sheet(Vector3(CX + 0.40, FL + 0.548, 0.62), Vector3.LEFT, Vector3.BACK); rbx("black", Vector3(0.15, 0.010, 0.26), Vector3(CX + 0.40, FL + 0.546, 0.62), 0.004); for i in 3: for q in 2: bx("liner2", Vector3(0.035, 0.008, 0.022), Vector3(CX + 0.355 + i * 0.045, FL + 0.555, 0.56 + q * 0.035)); bx("screen", Vector3(0.09, 0.004, 0.030), Vector3(CX + 0.40, FL + 0.553, 0.70))      # радио
	switch_(TL, Vector2(0.05, -0.10), true)
	# правый пульт: замок, газ, клавиши
	var TR := sheet(Vector3(CX - 0.40, FL + 0.548, 0.52), Vector3.LEFT, Vector3.BACK); rbx("black", Vector3(0.15, 0.010, 0.44), Vector3(CX - 0.40, FL + 0.546, 0.50), 0.004); for i in 2: cyl("black", TR * Vector3(-0.04 + i * 0.08, 0.15, 0), TR * Vector3(-0.04 + i * 0.08, 0.15, 0.028), 0.024, 20); bx("white", Vector3(0.004, 0.003, 0.020), TR * Vector3(-0.04 + i * 0.08, 0.162, 0.029))
	for i in 8: rbx("liner2", Vector3(0.028, 0.010, 0.022), TR * Vector3(-0.045 + (i % 4) * 0.030, 0.04 - int(i / 4.0) * 0.045, 0.006), 0.003)
	# монитор на правой передней стойке, рядом дефлекторы
	var MX := sheet(Vector3(CI + 0.20, FL + 0.62, 1.42), Vector3(-0.80, 0, -0.60) * -1.0 if false else Vector3(-0.72, 0, 0.69), Vector3(0.12, 0.98, 0.12)); rbx("grey", Vector3(0.28, 0.42, 0.10), MX * Vector3(0, 0, -0.055), 0.03, MX.basis.get_euler()); rbx("grey", Vector3(0.20, 0.60, 0.16), Vector3(CI + 0.16, FL + 0.28, 1.50), 0.04)
	for i in 2: var p := MX * Vector3(-0.16, -0.10 + i * 0.12, 0.0); rbx("black", Vector3(0.05, 0.09, 0.03), p, 0.008, MX.basis.get_euler())
	pan("black", MX, rrect(-0.118, -0.020, 0.118, 0.172, 0.010), [], 0.004); display(MX.translated_local(Vector3(0.0, 0.076, 0.0052)), 0.212, 0.164, "monitor"); for i in 6: pan("black", MX.translated_local(Vector3(0, 0, 0.002)), rrect(-0.108 + i * 0.037, -0.062, -0.078 + i * 0.037, -0.036, 0.004), [], 0.007)      # монитор машины: шкалы, часы, топливо; под ним шесть клавиш
	# ход: два рычага с педалями
	for sd: float in [-1.0, 1.0]:
		var x := CX + sd * 0.085; tb("steel", bend([Vector3(x, FL + 0.10, 1.40), Vector3(x + sd * 0.01, FL + 0.42, 1.34), Vector3(x + sd * 0.05, FL + 0.78, 1.16)], 0.12), 0.012, 10); turn("black", Vector3(x + sd * 0.045, FL + 0.75, 1.175), Vector3(x + sd * 0.058, FL + 0.85, 1.125), [Vector2(0.0, 0.0), Vector2(0.018, 0.0), Vector2(0.022, 0.03), Vector2(0.022, 0.085), Vector2(0.012, 0.11), Vector2(0.0, 0.112)], 16)
		rbx("rubber", Vector3(0.115, 0.022, 0.24), Vector3(x, FL + 0.13, 1.36), 0.008, Vector3(-0.35, 0, 0)); for i in 8: bx("rubber", Vector3(0.10, 0.008, 0.010), Vector3(x, FL + 0.112 + i * 0.0096, 1.27 + i * 0.0264), Vector3(-0.35, 0, 0))
	rbx("rubber", Vector3(0.10, 0.02, 0.18), Vector3(CX + 0.27, FL + 0.10, 1.40), 0.008, Vector3(-0.35, 0, 0)); rbx("liner", Vector3(1.00, 0.30, 0.14), Vector3(CX, FL + 0.16, 1.68), 0.04)
	# сзади: полка, динамики, огнетушитель, молоток, козырёк от солнца
	rbx("liner", Vector3(1.00, 0.62, 0.17), Vector3(CX, FL + 0.32, 0.18), 0.04); rbx("liner2", Vector3(0.98, 0.03, 0.20), Vector3(CX, FL + 0.645, 0.19), 0.012); for sd: float in [-1.0, 1.0]: cyl("black", Vector3(CX + sd * 0.40, RF - 0.20, 0.10), Vector3(CX + sd * 0.40, RF - 0.21, 0.125), 0.065, 20)
	turn("red", Vector3(CX + 0.38, FL + 0.66, 0.22), Vector3(CX + 0.38, FL + 1.66, 0.22), [Vector2(0.0, 0.0), Vector2(0.05, 0.0), Vector2(0.055, 0.02), Vector2(0.055, 0.25), Vector2(0.03, 0.29), Vector2(0.018, 0.32), Vector2(0.0, 0.32)], 20)
	rbx("body", Vector3(0.09, 0.03, 0.03), Vector3(CI + 0.075, FL + 1.10, 0.20), 0.006); tb("red", [Vector3(CI + 0.075, FL + 1.10, 0.20), Vector3(CI + 0.075, FL + 0.94, 0.20)], 0.009, 8); pan("liner", sheet(Vector3(CI + 0.06, RF - 0.19, 1.575), Vector3.RIGHT, Vector3(0, 0.95, -0.25)), rrect(0.0, 0.0, 0.98, 0.11, 0.02), [], 0.008)
	rbx("white", Vector3(0.12, 0.02, 0.08), Vector3(CX, RF - 0.105, 0.60), 0.006); rbx("white", Vector3(0.004, 0.20, 0.10), Vector3(CI + 0.052, FL + 0.62, 0.16), 0.001)

# ================= надписи =================
func _signs() -> void:
	var A := "res://assets/models/pc1250n/"; var U := e.upper
	grt(U, Vector3(1.883, 3.18, -2.26), Vector3(0, 0, -1), 0.58); grt(U, Vector3(-1.935, 3.18, -2.42), Vector3(0, 0, 1), 0.50)      # знак владельца на дверях машинного отделения
	U.add_child(decal(A + "komatsu.png", Vector3(0.06, 2.79, -4.835), Vector3.LEFT, Vector3(0, 1.0, 0.063), 1.46))
	U.add_child(decal(A + "side.png", Vector3(XL + 0.004, 2.78, -0.765), Vector3(0, 0, -1), Vector3.UP, 0.96)); U.add_child(decal(A + "side.png", Vector3(-XR - 0.004, 2.78, -0.765), Vector3(0, 0, 1), Vector3.UP, 0.96))
	U.add_child(decal(A + "komatsu.png", Vector3(CO + 0.004, 3.945, 1.12), Vector3(0, 0, -1), Vector3.UP, 0.40, Color(6.0, 6.0, 2.2))); U.add_child(decal(A + "komatsu.png", Vector3(-XR - 0.022, 2.13, 0.60), Vector3(0, 0, 1), Vector3.UP, 0.62))
	var MX := sheet(Vector3(CI + 0.20, FL + 0.62, 1.42), Vector3(-0.72, 0, 0.69), Vector3(0.12, 0.98, 0.12)); U.add_child(decal(A + "monitor.png", MX.origin, MX.basis.x, MX.basis.y, 0.245))
	var hd := decal(A + "komatsu.png", Vector3(CX, FL + 1.12, 0.60 - 0.273), Vector3.LEFT * -1.0, Vector3(0, 1.0, -0.16), 0.16, Color(8.0, 8.0, 2.6)); hd.visibility_range_end = 60.0; U.add_child(hd)
	for sd: float in [1.0, -1.0]: var c := Vector3(sd * 0.461, 4.27, 6.32) - P0; var r := Vector3(0, 0.375, -0.927) if sd > 0.0 else Vector3(0, -0.375, 0.927); e.boom.add_child(decal(A + "komatsu.png", c, r, Vector3(0, 0.927, 0.375), 1.30))
