class_name Uaz
extends MachineKit
## УАЗ-39094 «Фермер»: пятиместная кабина, бортовая платформа с тентом, полный салон. Размеры — docs/measure/uaz_39094.md
## (заводской чертёж в четырёх видах, фотографии снаружи и салона). Все размеры — от оси передних колёс (в машине z +1,60).
const ZA := 1.60
const Z2 := -2.55
const WY := 0.372
const WX := 0.7225
const FL := 0.735                    # пол кабины
const ART := "res://assets/models/uazn/"
# столбцы кузова в плане от середины носа (0) до середины задней стенки (18): z, x
const KL := [[0.945, 0.0], [0.942, 0.20], [0.925, 0.40], [0.893, 0.58], [0.862, 0.68], [0.827, 0.755], [0.782, 0.808], [0.705, 0.862], [0.596, 0.903], [0.46, 0.938], [0.306, 0.955], [0.10, 0.960], [-0.40, 0.960], [-1.20, 0.960], [-1.40, 0.958], [-1.455, 0.940], [-1.480, 0.895], [-1.485, 0.83], [-1.485, 0.0]]      # наибольший обвод, y ≈ 1,0
const KB := [[0.775, 0.0], [0.768, 0.20], [0.740, 0.42], [0.700, 0.60], [0.672, 0.69], [0.640, 0.765], [0.605, 0.815], [0.562, 0.855], [0.50, 0.880], [0.42, 0.895], [0.29, 0.908], [0.10, 0.916], [-0.40, 0.918], [-1.20, 0.918], [-1.40, 0.916], [-1.45, 0.898], [-1.475, 0.855], [-1.480, 0.80], [-1.480, 0.0]]      # поясная линия
const KY := [1.365, 1.365, 1.360, 1.353, 1.349, 1.345, 1.341, 1.335, 1.333, 1.33, 1.33, 1.33, 1.33, 1.33, 1.33, 1.33, 1.33, 1.33, 1.33]
const KG := [[0.515, 0.0], [0.505, 0.20], [0.480, 0.40], [0.447, 0.55], [0.418, 0.625], [0.385, 0.685], [0.345, 0.73], [0.30, 0.765], [0.24, 0.79], [0.16, 0.815], [0.08, 0.835], [-0.05, 0.852], [-0.42, 0.865], [-1.20, 0.865], [-1.40, 0.862], [-1.448, 0.845], [-1.472, 0.80], [-1.477, 0.75], [-1.477, 0.0]]      # водосток, y 1,885
const DOOR := [Vector2(0.285, 1.872), Vector2(0.55, 1.34), Vector2(0.59, 1.18), Vector2(0.64, 0.90), Vector2(0.66, 0.75), Vector2(0.66, 0.525), Vector2(0.395, 0.525), Vector2(0.34, 0.70), Vector2(0.29, 0.745), Vector2(0.245, 0.757), Vector2(-0.325, 0.757), Vector2(-0.325, 1.872)]
const WIN := [Vector2(0.365, 1.41), Vector2(0.235, 1.812), Vector2(-0.25, 1.812), Vector2(-0.25, 1.385), Vector2(0.352, 1.385)]
const RDOOR := [Vector2(-0.445, 1.868), Vector2(-0.445, 0.56), Vector2(-1.35, 0.56), Vector2(-1.35, 1.868)]
const RWIN := [Vector2(-0.49, 1.800), Vector2(-1.285, 1.800), Vector2(-1.285, 1.372), Vector2(-0.49, 1.372)]
static var TL := PackedVector2Array(); static var TB := PackedVector2Array(); static var TG := PackedVector2Array(); static var TN := PackedVector2Array(); static var TY := PackedFloat32Array()
static var US: Array = []; static var VS: Array = []
var v: AuxVehicle
var B: Node3D
var su: Array = []; var sv: Array = []

func _node(nm: String, par: Node3D, pos: Vector3) -> Node3D:
	var n := Node3D.new(); n.name = nm; n.position = pos; par.add_child(n); v.parts[nm] = n; return n
func _flush(n: Node3D, nm: String) -> MeshInstance3D: var mi := k.build(n); mi.name = nm; k = Kit.new(); return mi

# ---------- поверхность кузова ----------
static func _tab() -> void:
	if TL.size() > 0: return
	var X: Array = [-1.0]; for i in 19: X.append(float(i))
	var out: Array = []
	for K: Array in [KL, KB, KG]:
		var A: Array = [K[1][0]]; var C: Array = [-K[1][1]]; for q: Array in K: A.append(q[0]); C.append(q[1])
		var T := PackedVector2Array(); for i in 577: T.append(Vector2(pchip(X, A, i / 32.0), pchip(X, C, i / 32.0)))
		out.append(T)
	var Y: Array = [KY[1]]; Y.append_array(KY); for i in 577: TY.append(pchip(X, Y, i / 32.0))
	TB = out[1]; TG = out[2]
	for i in 577:
		var t: Vector2 = out[0][mini(i + 6, 576)] - out[0][maxi(i - 6, 0)]; if i < 6: t.x = 0.0
		TN.append(Vector2(t.y, -t.x).normalized())
	TL = out[0]
	US = lin(-18.0, -13.0, 0.25) + lin(-13.0, -11.0, 0.5).slice(1) + lin(-11.0, 11.0, 0.25).slice(1) + lin(11.0, 13.0, 0.5).slice(1) + lin(13.0, 18.0, 0.25).slice(1)
	VS = [0.44, 0.52, 0.60, 0.68, 0.76, 0.86, 0.96, 1.06, 1.14, 1.20, 1.245, 1.275, 1.297, 1.315, 1.328, 1.34, 1.45, 1.60, 1.75, 1.90]
static func _w(q: float) -> float: return 0.0 if q < 1.10 or q > 1.60 else ((q - 1.10) / 0.24 if q < 1.34 else (1.60 - q) / 0.26)
## Точка кузова: p.x — столбец (плюс — левый борт), p.y — высота (1,34 — поясной излом)
static func hull(p: Vector2) -> Vector3:
	var a := clampf(absf(p.x), 0.0, 18.0) * 32.0; var i := mini(int(a), 575); var t := a - i; var b := TB[i].lerp(TB[i + 1], t); var c: Vector2; var q := p.y; var yb := lerpf(TY[i], TY[i + 1], t); var y := q + (yb - 1.34) * _w(q)
	if q <= 1.34:
		var h := 1.34 - q; var f := 1.0 - smoothstep(5.0, 8.5, absf(p.x)); var s := lerpf(pchip([0.0, 0.013, 0.043, 0.133, 0.38], [0.0, 0.25, 0.64, 0.81, 1.0], h), pchip([0.0, 0.02, 0.065, 0.135, 0.195, 0.265], [0.0, 0.44, 0.62, 0.79, 0.91, 1.0], h), f)
		c = b.lerp(TL[i].lerp(TL[i + 1], t), s) + TN[i].lerp(TN[i + 1], t) * lerpf(pchip([0.47, 0.50, 0.65, 0.80, 0.95], [-0.065, -0.055, -0.025, -0.010, 0.0], y), pchip([0.44, 0.60, 0.70, 0.78, 0.90, 1.05], [-0.06, -0.045, -0.02, 0.006, 0.010, 0.0], y), f)
	else: c = b.lerp(TG[i].lerp(TG[i + 1], t), (y - yb) / (1.885 - yb))
	return Vector3(c.y * signf(p.x), y, c.x)
static func _unv(y: float, u: float) -> float:
	var d := TY[mini(int(absf(u) * 32.0), 576)] - 1.34; var q := y
	for i in 5: q = y - d * _w(q)
	return q
## Столбец по координате: ax 2 — ищем z (борт), 0 — ищем |x| (перед), 1 — |x| задней стенки
static func _col(w: float, y: float, ax: int) -> Vector2:
	var u := 6.0; var q := y
	for r in 2:
		var lo := 0.0 if ax != 1 else 16.0; var hi := 16.0 if ax == 2 else (12.0 if ax == 0 else 18.0)
		for i in 15:
			var m := (lo + hi) * 0.5; var p := hull(Vector2(m, q)); var up := (p.z > w) if ax == 2 else ((p.x < w) if ax == 0 else (p.x > w))
			if up: lo = m
			else: hi = m
		u = (lo + hi) * 0.5; q = _unv(y, u)
	return Vector2(u, q)
static func side(sd: float, P: Array, r := 0.0, off := 0.0) -> PackedVector2Array:
	var Q := rpoly(P, r) if r > 0.0 else PackedVector2Array(P); if off != 0.0: Q = Geometry2D.offset_polygon(ccw(Q), off, Geometry2D.JOIN_MITER)[0]
	var R := PackedVector2Array(); for q in fine(Q, 0.07): var c := _col(q.x, q.y, 2); R.append(Vector2(c.x * sd, c.y))
	return R
static func face(P: Array, r := 0.0, ax := 0) -> PackedVector2Array:
	var Q := rpoly(P, r) if r > 0.0 else PackedVector2Array(P)
	var R := PackedVector2Array(); for q in fine(Q, 0.07): var c := _col(absf(q.x), q.y, ax); R.append(Vector2(c.x * (signf(q.x) if absf(q.x) > 1e-4 else 1.0 if ax == 1 else 0.0), c.y))
	return R
func body(m: String, P: PackedVector2Array, H: Array, th: float, back := "", off := 0.0) -> void: skin(m, hull, P, H, US, VS, th, back, off)
func gasket(P: PackedVector2Array, r: float, off := 0.0, m := "rubber") -> void: tb(m, on(hull, cut(P, US, VS), off), r, 8, false)
## Точка на борту (z, y) или на носу (x, y) с выносом off и нормаль
func at_side(sd: float, z: float, y: float, off := 0.0) -> Vector3: var c := _col(z, y, 2); return on(hull, PackedVector2Array([Vector2(c.x * sd, c.y)]), off, false)[0]
func at_face(x: float, y: float, off := 0.0) -> Vector3: var c := _col(absf(x), y, 0); return on(hull, PackedVector2Array([Vector2(c.x * signf(x), c.y)]), off, false)[0]

static func build(a: AuxVehicle) -> void:
	var t0 := Time.get_ticks_msec(); _tab(); var m := Uaz.new(); m.v = a; m.mats(Color(0.60, 0.635, 0.62), Color(0.040, 0.041, 0.044))
	m.M["bed"] = paint(Color(0.43, 0.49, 0.455)); m.M["tent"] = plain(Color(0.036, 0.042, 0.046), 0.58, 0.0, 0.35); m.M["silver"] = plain(Color(0.60, 0.61, 0.62), 0.34, 0.75); m.M["plast"] = plain(Color(0.034, 0.035, 0.038), 0.58, 0.0, 0.4); m.M["head"] = plain(Color(0.60, 0.585, 0.54), 0.85); m.M["trim"] = plain(Color(0.085, 0.088, 0.098), 0.62, 0.0, 0.4)
	m.M["zinc"] = plain(Color(0.62, 0.56, 0.36), 0.35, 0.85); m.M["cloth"] = plain(Color(0.040, 0.041, 0.046), 0.95, 0.0, 0.2); m.M["mat"] = plain(Color(0.036, 0.036, 0.038), 0.86); m.M["rope"] = plain(Color(0.52, 0.51, 0.48), 0.9); m.M["rlens"] = plain(Color(0.42, 0.02, 0.015), 0.16); m.M["olens"] = plain(Color(0.80, 0.27, 0.02), 0.18); m.M["wlens"] = plain(Color(0.80, 0.81, 0.80), 0.12)
	for q: Array in [["insert", 9.0, 0.95], ["carpet", 3.2, 1.0]]:
		var t := plain(Color.WHITE, q[2], 0.0, 0.2); t.albedo_texture = load(ART + str(q[0]) + ".png"); t.uv1_triplanar = true; t.uv1_scale = Vector3.ONE * float(q[1]); m.M[q[0]] = t
	m.B = m._node("body", a, Vector3(0, 0, ZA)); m._shell(); m._roof(); m._nose(); m._flush(m.B, "uaz_cab")
	for sd: float in [-1.0, 1.0]: m._door(sd)
	m._rear_door(); m._frame(); m._flush(m.B, "uaz_frame"); m._bed(); m._tent(); m._flush(m.B, "uaz_bed"); m._cabin(); m._flush(m.B, "uaz_cabin").visibility_range_end = 60.0; m._signs()
	m._wheel(); var w0 := m.k.build(null); m.k = Kit.new()
	for z: float in [0.0, Z2]:
		for x: float in [-1.0, 1.0]:
			var n := m._node("wheel_%s_%s" % [x, z], a, Vector3(x * WX, WY, z + ZA)); var mi: MeshInstance3D = w0.duplicate(); mi.name = "uaz_wheel"; n.add_child(mi); if x < 0.0: n.rotation.y = PI
			a.wheel_nodes.append([n, WY, false, n.rotation.y, 0.0, 2.55])
	w0.free(); a.wheelbase = 2.55
	a.seat_data = {"bus": false, "hip": Vector3(0.505, 1.045, ZA - 0.19), "wheel": Vector3(0.505, 1.43, ZA + 0.26), "wheel_up": Vector3(0, 0.583, 0.812), "wheel_r": 0.20, "floor": FL + 0.01, "pedal_z": ZA + 0.56}
	var eye := Marker3D.new(); eye.name = "Eye"; eye.position = Vector3(0.505, 1.655, -0.10); eye.rotation.y = PI; m.B.add_child(eye); print("УАЗ собран за ", Time.get_ticks_msec() - t0, " мс")

# ---------- кабина снаружи ----------
func _shell() -> void:
	var P: Array = []; for sd: float in [1.0, -1.0]:      # нижний край: перед, порог, арка колеса, задняя часть
		var E: Array = [Vector2(0.62, 0.475), Vector2(0.42, 0.47), Vector2(0.385, 0.58), Vector2(0.33, 0.67), Vector2(0.25, 0.712), Vector2(0.10, 0.722), Vector2(-0.12, 0.722), Vector2(-0.24, 0.710), Vector2(-0.32, 0.66), Vector2(-0.385, 0.57), Vector2(-0.42, 0.47), Vector2(-0.46, 0.50), Vector2(-1.30, 0.51)]
		var Q := PackedVector2Array(); for q in fine(PackedVector2Array(E), 0.07, false): Q.append(_col(q.x, q.y, 2))
		var half: Array = [Vector2(0.0, 0.56), Vector2(3.0, 0.555), Vector2(5.0, 0.53), Vector2(7.0, 0.49)] + Array(Q) + [Vector2(15.0, 0.51), Vector2(18.0, 0.51), Vector2(18.0, 1.885)]
		if sd > 0.0: P.append_array(half)
		else:
			half.reverse(); for q: Vector2 in half.slice(0, half.size() - 1): P.append(Vector2(-q.x, q.y))
	var H: Array = []; var W := face([Vector2(-0.725, 1.832), Vector2(-0.80, 1.47), Vector2(-0.765, 1.385), Vector2(-0.40, 1.402), Vector2(0, 1.410), Vector2(0.40, 1.402), Vector2(0.765, 1.385), Vector2(0.80, 1.47), Vector2(0.725, 1.832), Vector2(0.40, 1.852), Vector2(0, 1.860), Vector2(-0.40, 1.852)], 0.055); H.append(W)
	for sd: float in [-1.0, 1.0]:
		H.append(side(sd, DOOR, 0.022, 0.005)); var c := PackedVector2Array(); for i in 24: var q := Vector2(0.565 * sd, 1.01) + Vector2(cos(TAU * i / 24.0), sin(TAU * i / 24.0)) * 0.112; c.append(q)
		H.append(face(Array(c)))
		var O := face([Vector2(sd * 0.085, 1.53), Vector2(sd * 0.575, 1.53), Vector2(sd * 0.575, 1.78), Vector2(sd * 0.085, 1.78)], 0.10, 1); H.append(O); body("glass", O, [], 0.005, "", -0.014); gasket(O, 0.012)
	H.append(side(-1.0, RDOOR, 0.03, 0.005)); var G := side(1.0, RWIN, 0.06); H.append(G); body("glass", G, [], 0.005, "", -0.014); gasket(G, 0.013)
	tb("rubber", [at_side(1.0, -0.95, 1.374, -0.012), at_side(1.0, -0.95, 1.798, -0.012)], 0.009, 6)
	var gr := face([Vector2(-0.255, 0.955), Vector2(-0.30, 0.90), Vector2(-0.395, 0.70), Vector2(-0.38, 0.655), Vector2(0.38, 0.655), Vector2(0.395, 0.70), Vector2(0.30, 0.90), Vector2(0.255, 0.955)], 0.035); H.append(gr); gasket(gr, 0.010, 0.001, "plast")
	var fu := side(1.0, [Vector2(-0.955, 0.775), Vector2(-1.09, 0.775), Vector2(-1.09, 0.935), Vector2(-0.955, 0.935)], 0.045); H.append(fu)
	body("body", PackedVector2Array(P), H, 0.034, "body")
	body("glass", W, [], 0.006, "", -0.012); gasket(W, 0.015, 0.002)
	# лючок бензобака: чёрная чаша с пробкой
	body("plast", fu, [], 0.004, "", -0.030); gasket(fu, 0.004, 0.0, "plast"); var f0 := at_side(1.0, -1.022, 0.825, -0.030); turn("black", f0, f0 + Vector3.RIGHT, [Vector2(0.0, 0.0), Vector2(0.036, 0.0), Vector2(0.036, 0.020), Vector2(0.030, 0.026), Vector2(0.0, 0.026)], 20); rbx("black", Vector3(0.012, 0.012, 0.058), f0 + Vector3(0.028, 0, 0), 0.004)
	for z: float in [-0.445, -1.35]: tb("trim", [at_side(1.0, z, 0.53, -0.0015), at_side(1.0, z, 0.8, -0.0015), at_side(1.0, z, 1.05, -0.0015), at_side(1.0, z, 1.24, -0.0015), at_side(1.0, z, 1.29, -0.0015), at_side(1.0, z, 1.325, -0.0015), at_side(1.0, z, 1.36, -0.0015), at_side(1.0, z, 1.87, -0.0015)], 0.0032, 6)      # швы панели левого борта
	# водосток, оранжевые боковые огни
	var R: Array = []; var i := -18.0
	while i <= 18.01:
		var j := clampi(int(absf(i) * 32.0), 0, 576); var c := TG[j]; var t: Vector2 = TG[mini(j + 6, 576)] - TG[maxi(j - 6, 0)]; if j < 6: t.x = 0.0
		var n := Vector2(t.y, -t.x).normalized(); var sg := 1.0 if i >= 0.0 else -1.0; var ring := PackedVector3Array()
		for q: Vector2 in [Vector2(-0.012, 1.876), Vector2(0.020, 1.874), Vector2(0.025, 1.882), Vector2(0.024, 1.899), Vector2(0.018, 1.903), Vector2(0.012, 1.898), Vector2(-0.012, 1.902)]: var w := c + n * q.x; ring.append(Vector3(w.y * sg, q.y, w.x))
		R.append(ring); i += 0.25
	loft("body", R)
	for sd: float in [-1.0, 1.0]: var p := at_side(sd, -0.385, 1.815); turn("black", p, p + Vector3(sd, 0, 0), [Vector2(0.034, -0.004), Vector2(0.034, 0.008), Vector2(0.028, 0.010)], 20); turn("olens", p, p + Vector3(sd, 0, 0), [Vector2(0.028, 0.004), Vector2(0.027, 0.020), Vector2(0.018, 0.030), Vector2(0.0, 0.032)], 20)
	tb("rubber", [Vector3(-0.74, 0.50, -1.50), Vector3(0.74, 0.50, -1.50)], 0.012, 6)

static func dome(p: Vector2) -> Vector3:
	var a := clampf(absf(p.x), 0.0, 18.0) * 32.0; var i := mini(int(a), 575); var c := TG[i].lerp(TG[i + 1], a - i); var q := c.lerp(Vector2(clampf(c.x, -1.12, 0.15), 0.0), p.y)
	return Vector3(q.y * signf(p.x), 1.896 + pchip([0.0, 0.015, 0.05, 0.12, 0.23, 0.40, 0.55, 0.80, 1.0], [0.0, 0.018, 0.044, 0.068, 0.093, 0.125, 0.143, 0.156, 0.160], p.y), q.x)
func _roof() -> void:
	skin("body", dome, PackedVector2Array([Vector2(-18, 0), Vector2(18, 0), Vector2(18, 1), Vector2(-18, 1)]), [], US, [0.0, 0.012, 0.03, 0.05, 0.08, 0.12, 0.17, 0.23, 0.31, 0.40, 0.55, 0.75, 1.0], 0.028, "head")
	for u: float in [11.75, 12.60]:      # поперечные зиги крыши
		var P: Array = []; for sd: float in [1.0, -1.0]: for q: float in ([0.03, 0.08, 0.15, 0.25, 0.4, 0.6, 0.8, 0.98] if sd > 0.0 else [0.98, 0.8, 0.6, 0.4, 0.25, 0.15, 0.08, 0.03]): P.append(dome(Vector2(u * sd, q)) - Vector3(0, 0.006, 0))
		tb("body", P, 0.012, 10)

func _nose() -> void:
	for sd: float in [-1.0, 1.0]:
		# фара: чёрная чаша, хромированный ободок, рифлёный рассеиватель
		var c := Vector3(sd * 0.565, 1.01, 0.905); turn("plast", c, c + Vector3.BACK, [Vector2(0.10, -0.10), Vector2(0.116, -0.03), Vector2(0.120, 0.006), Vector2(0.116, 0.022), Vector2(0.106, 0.026), Vector2(0.098, 0.018)], 40)
		turn("chrome", c, c + Vector3.BACK, [Vector2(0.099, 0.0), Vector2(0.099, 0.024), Vector2(0.093, 0.031), Vector2(0.087, 0.029), Vector2(0.086, 0.018), Vector2(0.070, -0.02), Vector2(0.03, -0.045), Vector2(0.0, -0.05)], 40); turn("glass", c, c + Vector3.BACK, [Vector2(0.088, 0.024), Vector2(0.075, 0.036), Vector2(0.045, 0.044), Vector2(0.0, 0.047)], 36); cyl("lens", c + Vector3(0, 0, -0.045), c + Vector3(0, 0, -0.012), 0.020, 16)
		for i in 7: var x := -0.066 + i * 0.022; var h := sqrt(0.0074 - x * x); tb("glass", [c + Vector3(x, -h, 0.026), c + Vector3(x, 0, 0.040 - x * x * 2.0), c + Vector3(x, h, 0.026)], 0.0022, 6)
		# указатель поворота с габаритом
		var p := at_face(sd * 0.645, 0.795); var n := (at_face(sd * 0.645, 0.795, 0.1) - p).normalized().lerp(Vector3.BACK, 0.55).normalized(); turn("plast", p - n * 0.03, p + n, [Vector2(0.064, 0.0), Vector2(0.064, 0.036), Vector2(0.056, 0.043)], 28); turn("wlens", p, p + n, [Vector2(0.057, 0.010), Vector2(0.054, 0.026), Vector2(0.036, 0.036), Vector2(0.0, 0.040)], 28); cyl("olens", p + n * 0.030, p + n * 0.0405, 0.026, 20)
		# петли передней двери, ручка в чаше, зеркало на кронштейне
		for q: Array in [[0.600, 1.206, 0.062, 0.048], [0.645, 0.718, 0.055, 0.070]]:
			var h := at_side(sd, q[0], q[1], 0.004); var w := (at_side(sd, q[0] - 0.03, q[1], 0.004) - at_side(sd, q[0] + 0.03, q[1], 0.004)).normalized(); var B0 := Basis(w.cross(Vector3.UP).normalized() * sd, Vector3.UP, w * sd); rbx("plast", Vector3(0.020, q[3], q[2] * 1.55), h, 0.006, B0.orthonormalized().get_euler()); cyl("black", h + Vector3(sd * 0.010, -q[3] * 0.5, 0.0), h + Vector3(sd * 0.010, q[3] * 0.5, 0.0), 0.011, 12)
		_mirror(sd)
		# дворник: поводок от наружного угла к середине, щётка вдоль нижнего края стекла
		var a := at_face(sd * 0.52, 1.352, 0.012); var b := at_face(sd * 0.20, 1.420, 0.030); cyl("black", a - Vector3(0, 0.0, 0.03), a + Vector3(0, 0.012, 0.012), 0.013, 12); tb("black", [a, a.lerp(b, 0.35) + Vector3(0, 0.004, 0.012), b], 0.0055, 6); tb("black", [at_face(sd * 0.40, 1.424, 0.012), at_face(sd * 0.22, 1.431, 0.014), at_face(sd * 0.04, 1.432, 0.012)], 0.0065, 6); tb("black", [at_face(sd * 0.32, 1.428, 0.022), b, at_face(sd * 0.10, 1.432, 0.022)], 0.0045, 6)
		# буксирные проушины
		tb("dark", bend([Vector3(sd * 0.40, 0.575, 0.86), Vector3(sd * 0.40, 0.555, 1.045), Vector3(sd * 0.46, 0.555, 1.045), Vector3(sd * 0.46, 0.575, 0.86)], 0.025), 0.009, 8)
	# накладка под номер и знак
	var pl := face([Vector2(-0.228, 1.005), Vector2(0.228, 1.005), Vector2(0.228, 1.128), Vector2(-0.228, 1.128)], 0.03); body("body", pl, [], 0.004, "", 0.004); gasket(pl, 0.0022, 0.0005, "trim")
	var e := at_face(0.001, 1.255, 0.006); var en := (at_face(0.001, 1.255, 0.1) - at_face(0.001, 1.255)).normalized(); var E := sheet(e, Vector3.RIGHT, en.cross(Vector3.RIGHT)); var Rr: Array = []; for i in 25: Rr.append(E * (Vector3(cos(TAU * i / 24.0), sin(TAU * i / 24.0), 0) * 0.036))
	tb("chrome", Rr, 0.0036, 8, false)
	for sd: float in [-1.0, 1.0]: pan("chrome", E, PackedVector2Array([Vector2(sd * 0.004, -0.018), Vector2(sd * 0.030, 0.012), Vector2(sd * 0.102, 0.040), Vector2(sd * 0.030, 0.026), Vector2(sd * 0.004, 0.006)]), [], 0.004)
	# решётка: соты, за ней радиатор
	var s := 0.021
	for j in 9:
		for i in range(-11, 12):
			var x := (i + (0.5 if j % 2 == 1 else 0.0)) * s * sqrt(3.0); var y := 0.672 + j * s * 1.5; if absf(x) > 0.405 - maxf(0.0, y - 0.70) * 0.50 or y > 0.965: continue
			for t in 3: var a0 := deg_to_rad(30.0 + 60.0 * t); var a1 := a0 + PI / 3.0; bar("plast", Vector3(x + cos(a0) * s, y + sin(a0) * s, 0.905), Vector3(x + cos(a1) * s, y + sin(a1) * s, 0.905), 0.012, 0.0035)
	rbx("core", Vector3(0.62, 0.46, 0.05), Vector3(0, 0.84, 0.73), 0.008); for i in 22: bx("black", Vector3(0.60, 0.004, 0.006), Vector3(0, 0.64 + i * 0.019, 0.757))
	rbx("black", Vector3(0.95, 0.42, 0.012), Vector3(0, 0.82, 0.70), 0.004)
	rbx("black", Vector3(0.95, 0.008, 0.26), Vector3(0, 0.635, 0.815), 0.003)      # щиток под радиатором
	# бампер: чёрный пластик, загнут на борта
	var R: Array = []; var P: Array = [Vector2(-0.905, 0.735), Vector2(-0.902, 0.80), Vector2(-0.865, 0.875), Vector2(-0.78, 0.925), Vector2(-0.52, 0.972), Vector2(-0.22, 1.008), Vector2(0.0, 1.014)]; for q in range(5, -1, -1): P.append(Vector2(-P[q].x, P[q].y))
	P = Array(_smooth(P, 5))
	for q in P.size():
		var t: Vector2 = (P[mini(q + 1, P.size() - 1)] - P[maxi(q - 1, 0)]); t = t.normalized(); var n := Vector2(-t.y, t.x); var ring := PackedVector3Array()
		for w: Vector2 in [Vector2(-0.050, 0.528), Vector2(-0.012, 0.522), Vector2(-0.002, 0.532), Vector2(0.0, 0.560), Vector2(0.0, 0.606), Vector2(-0.008, 0.614), Vector2(-0.008, 0.626), Vector2(0.0, 0.634), Vector2(-0.001, 0.668), Vector2(-0.010, 0.686), Vector2(-0.030, 0.692), Vector2(-0.055, 0.690)]: var g: Vector2 = P[q] + n * w.x; ring.append(Vector3(g.x, w.y, g.y))
		R.append(ring)
	loft("plast", R); for sd: float in [-1.0, 1.0]: rbx("dark", Vector3(0.05, 0.10, 0.24), Vector3(sd * 0.41, 0.60, 0.85), 0.008)
static func _smooth(P: Array, q: int) -> PackedVector2Array:
	var n := P.size(); var T: Array = []; var X: Array = []; var Y: Array = []
	for i in n: T.append(float(i)); X.append(P[i].x); Y.append(P[i].y)
	var R := PackedVector2Array(); for i in (n - 1) * q + 1: var t := float(i) / q; R.append(Vector2(pchip(T, X, t), pchip(T, Y, t)))
	return R

func _mirror(sd: float) -> void:
	var p := at_side(sd, 0.40, 1.352, 0.012); rbx("plast", Vector3(0.05, 0.07, 0.085), p + Vector3(sd * 0.012, -0.010, 0), 0.012); tb("plast", bend([p + Vector3(sd * 0.03, 0.01, 0.01), p + Vector3(sd * 0.075, 0.09, 0.03), p + Vector3(sd * 0.17, 0.165, 0.04)], 0.04), 0.013, 10)
	var F0 := F; F = F0 * aim(Vector3(sd * 1.128, 1.545, 0.445), Vector3(0.505, 1.655, -0.10), Vector3(sd * 0.03, -0.05, -1)); var c := Vector3.ZERO; var R: Array = []
	for q: Array in [[-0.030, 1.0], [-0.022, 1.02], [0.0, 1.02], [0.022, 0.93], [0.040, 0.72], [0.046, 0.40]]:
		var ring := PackedVector3Array(); for w in rrect(-0.088 * q[1], -0.150 * q[1], 0.088 * q[1], 0.150 * q[1], 0.045 * q[1]): ring.append(c + Vector3(w.x, w.y, q[0]))
		R.append(ring)
	loft("plast", R); pan("mirror", sheet(c + Vector3(0, 0, -0.031), Vector3.LEFT, Vector3.UP), rrect(-0.076, -0.136, 0.076, 0.136, 0.036), [], 0.002); F = F0

func _handle(sd: float, z: float, y: float) -> void:      # ручка: утопленная чаша и рычаг
	var d := 1.0 if z > -0.5 else -1.0; body("plast", side(sd, [Vector2(z - 0.075, y - 0.040), Vector2(z + 0.075, y - 0.030), Vector2(z + 0.095, y), Vector2(z + 0.075, y + 0.030), Vector2(z - 0.075, y + 0.040)], 0.022), [], 0.008, "", 0.006); var p := at_side(sd, z, y, 0.020); rbx("black", Vector3(0.014, 0.026, 0.135), p + Vector3(0, 0, -0.030 * d), 0.006, Vector3(0, 0, 0)); cyl("black", p + Vector3(-sd * 0.02, 0, -0.085), p + Vector3(sd * 0.004, 0, -0.085), 0.018, 16)
	cyl("bright", p + Vector3(0, 0, -0.085), p + Vector3(sd * 0.006, 0, -0.085), 0.008, 12)

# ---------- двери ----------
func _door(sd: float) -> void:
	var h := Vector3(sd * 0.915, 0, 0.625); var n := _node("door_fl" if sd > 0.0 else "door_fr", B, h); F = Transform3D(Basis.IDENTITY, -h); var w := side(sd, WIN, 0.05)
	body("body", side(sd, DOOR, 0.022), [w], 0.034, "body"); body("glass", w, [], 0.005, "", -0.014); gasket(w, 0.013); tb("rubber", [at_side(sd, 0.10, 1.386, -0.010), at_side(sd, 0.10, 1.810, -0.010)], 0.011, 6); gasket(side(sd, DOOR, 0.022, -0.012), 0.009, -0.040); gasket(side(sd, DOOR, 0.022, 0.0026), 0.0035, -0.0055); _handle(sd, -0.195, 1.235); _flush(n, "uaz_door")
	body("trim", side(sd, [Vector2(0.53, 1.335), Vector2(0.575, 1.18), Vector2(0.62, 0.90), Vector2(0.63, 0.74), Vector2(0.63, 0.56), Vector2(0.42, 0.56), Vector2(0.37, 0.71), Vector2(0.30, 0.785), Vector2(0.24, 0.80), Vector2(-0.30, 0.80), Vector2(-0.30, 1.335)], 0.02), [], 0.004, "", -0.034)
	for q: Vector2 in [Vector2(0.50, 1.31), Vector2(0.25, 1.32), Vector2(0.0, 1.32), Vector2(-0.27, 1.31), Vector2(-0.28, 1.05), Vector2(-0.28, 0.83), Vector2(0.0, 0.82), Vector2(0.60, 0.80), Vector2(0.59, 1.02)]: var p := at_side(sd, q.x, q.y, -0.040); cyl("bright", p, p - Vector3(sd * 0.003, 0, 0), 0.006, 10)
	var i := Vector3(-sd, 0, 0); var c := at_side(sd, 0.10, 1.05, -0.040); turn("black", c, c + i, [Vector2(0.030, 0.0), Vector2(0.026, 0.012), Vector2(0.0, 0.014)], 20); bar("black", c + i * 0.022, c + i * 0.026 + Vector3(0, -0.105, 0.03), 0.016, 0.020); cyl("black", c + i * 0.030 + Vector3(0, -0.105, 0.03), c + i * 0.072 + Vector3(0, -0.105, 0.03), 0.011, 12)      # стеклоподъёмник
	var g := at_side(sd, 0.02, 1.27, -0.040); var g2 := at_side(sd, 0.24, 1.20, -0.040); tb("black", [g, g + i * 0.035 + Vector3(0, -0.004, 0.02), g.lerp(g2, 0.5) + i * 0.048, g2 + i * 0.035 + Vector3(0, 0.004, -0.02), g2], 0.010, 8); var l := at_side(sd, -0.19, 1.18, -0.040); cyl("black", l, l + i * 0.020, 0.020, 16); rbx("black", Vector3(0.012, 0.018, 0.085), l + i * 0.024 + Vector3(0, 0, 0.03), 0.005)
	F = Transform3D.IDENTITY; _flush(n, "uaz_door_in").visibility_range_end = 60.0
func _rear_door() -> void:
	var sd := -1.0; var h := Vector3(-0.955, 0, -0.45); var n := _node("door_rr", B, h); F = Transform3D(Basis.IDENTITY, -h); var w := side(sd, RWIN, 0.06)
	body("body", side(sd, RDOOR, 0.03), [w], 0.034, "body"); body("glass", w, [], 0.005, "", -0.014); gasket(w, 0.013); tb("rubber", [at_side(sd, -0.95, 1.374, -0.010), at_side(sd, -0.95, 1.798, -0.010)], 0.011, 6); gasket(side(sd, RDOOR, 0.03, -0.012), 0.009, -0.040); gasket(side(sd, RDOOR, 0.03, 0.0026), 0.0035, -0.0055); _handle(sd, -1.225, 1.235)
	for y: float in [1.70, 0.74]: var p := at_side(sd, -0.447, y, 0.005); rbx("plast", Vector3(0.020, 0.062, 0.070), p, 0.006); cyl("black", p + Vector3(-0.011, -0.031, 0), p + Vector3(-0.011, 0.031, 0), 0.011, 12)
	_flush(n, "uaz_door"); body("trim", side(sd, [Vector2(-0.48, 1.325), Vector2(-0.48, 0.60), Vector2(-1.32, 0.60), Vector2(-1.32, 1.325)], 0.02), [], 0.004, "", -0.034)
	for z: float in [-0.51, -0.78, -1.04, -1.29]: for y: float in [1.30, 0.63]: var p := at_side(sd, z, y, -0.040); cyl("bright", p, p + Vector3(0.003, 0, 0), 0.006, 10)
	var g := at_side(sd, -0.75, 1.24, -0.040); var g2 := at_side(sd, -1.0, 1.24, -0.040); tb("head", [g, g + Vector3(0.04, 0, -0.02), g2 + Vector3(0.04, 0, 0.02), g2], 0.011, 8); var l := at_side(sd, -1.23, 1.18, -0.040); cyl("black", l, l + Vector3(0.020, 0, 0), 0.020, 16); rbx("black", Vector3(0.012, 0.018, 0.085), l + Vector3(0.024, 0, 0.03), 0.005); F = Transform3D.IDENTITY; _flush(n, "uaz_door_in").visibility_range_end = 60.0

# ---------- рама и ходовая ----------
func _frame() -> void:
	for sd: float in [-1.0, 1.0]:
		rbx("dark", Vector3(0.055, 0.115, 4.55), Vector3(sd * 0.41, 0.585, -1.45), 0.005)
		for z: float in [0.0, Z2]:      # рессоры, стремянки, амортизаторы
			for i in 7:
				var L := 1.16 - i * 0.135; var P: Array = []; for q in 9: var t := (q / 4.0 - 1.0); P.append(Vector2(z + t * L * 0.5, 0.452 - i * 0.0085 + 0.075 * t * t * pow(L / 1.16, 2.0)))
				strip("dark", P, sd * 0.41 - 0.028, sd * 0.41 + 0.028, 0.007)
			for q: float in [-0.055, 0.055]: tb("steel", bend([Vector3(sd * 0.41 - 0.038, 0.30, z + q), Vector3(sd * 0.41 - 0.038, 0.465, z + q), Vector3(sd * 0.41 + 0.038, 0.465, z + q), Vector3(sd * 0.41 + 0.038, 0.30, z + q)], 0.012), 0.0065, 6)
			rbx("dark", Vector3(0.10, 0.012, 0.15), Vector3(sd * 0.41, 0.315, z), 0.003); cyl("dark", Vector3(sd * 0.50, 0.33, z - 0.05), Vector3(sd * 0.47, 0.47, z - 0.18), 0.030, 14); cyl("bright", Vector3(sd * 0.47, 0.47, z - 0.18), Vector3(sd * 0.455, 0.56, z - 0.26), 0.014, 10)
			for q: float in [-0.58, 0.58]: rbx("dark", Vector3(0.075, 0.085, 0.06), Vector3(sd * 0.41, 0.525, z + q), 0.012)
	for z: float in [0.72, -0.62, -1.62, -2.05, -3.05, -3.68]: rbx("dark", Vector3(0.78, 0.085, 0.07), Vector3(0, 0.585, z), 0.006)
	for z: float in [0.0, Z2]:      # мосты: чулок, картер главной передачи, фланец
		var x0 := -0.20 if z == 0.0 else 0.0; cyl("dark", Vector3(-0.60, WY, z), Vector3(0.60, WY, z), 0.042, 18); var s := SphereMesh.new(); s.radius = 0.5; s.height = 1.0; s.radial_segments = 28; s.rings = 16; add("dark", s.get_mesh_arrays(), Transform3D(Basis.IDENTITY.scaled(Vector3(0.25, 0.285, 0.27)), Vector3(x0, WY, z)))
		turn("dark", Vector3(x0 - 0.012, WY, z), Vector3(x0 + 0.012, WY, z), [Vector2(0.0, 0.0), Vector2(0.152, 0.0), Vector2(0.152, 0.024), Vector2(0.0, 0.024)], 28); bolts(Vector3(x0 + 0.012, WY, z), Vector3.RIGHT, 0.143, 10, 0.007, 0.008); var d := -1.0 if z == 0.0 else 1.0; cyl("dark", Vector3(x0, WY, z + d * 0.10), Vector3(x0, WY + 0.015, z + d * 0.24), 0.055, 16, 0.045)
		for sd: float in [-1.0, 1.0]: turn("dark", Vector3(sd * 0.55, WY, z), Vector3(sd * 0.66, WY, z), [Vector2(0.05, 0.0), Vector2(0.085, 0.03), Vector2(0.105, 0.06), Vector2(0.12, 0.075), Vector2(0.12, 0.11), Vector2(0.0, 0.11)], 24)
	tb("dark", [Vector3(-0.60, 0.36, -0.17), Vector3(0.60, 0.36, -0.17)], 0.015, 10)      # поперечная тяга
	rbx("dark", Vector3(0.34, 0.30, 0.72), Vector3(0, 0.55, -0.42), 0.05); rbx("dark", Vector3(0.40, 0.28, 0.30), Vector3(-0.10, 0.50, -0.98), 0.05); cyl("dark", Vector3(-0.20, 0.46, -0.84), Vector3(-0.20, WY + 0.015, -0.24), 0.026, 14); cyl("dark", Vector3(0.0, 0.50, -1.13), Vector3(0.0, WY + 0.015, Z2 + 0.24), 0.030, 14)
	for sd: float in [-1.0, 1.0]: rbx("black", Vector3(0.36, 0.17, 0.62), Vector3(sd * 0.70, 0.60, -1.02), 0.03)      # топливные баки под полом
	tb("steel", bend([Vector3(-0.30, 0.44, 0.10), Vector3(-0.33, 0.42, -0.62), Vector3(-0.33, 0.42, -1.35)], 0.05), 0.024, 10); cyl("steel", Vector3(-0.33, 0.42, -1.33), Vector3(-0.33, 0.43, -1.85), 0.075, 20); tb("steel", bend([Vector3(-0.33, 0.43, -1.85), Vector3(-0.33, 0.44, -2.10), Vector3(-0.60, 0.44, -2.14), Vector3(-0.90, 0.42, -2.14)], 0.06), 0.022, 10)      # глушитель
	# брызговики передних колёс, подножки порогов
	for sd: float in [-1.0, 1.0]: pan("rubber", sheet(Vector3(sd * 0.72, 0, -0.465), Vector3.LEFT, Vector3.UP), rrect(-0.15, 0.20, 0.15, 0.56, 0.02), [], 0.006); pan("dark", sheet(Vector3(0, 0, 0), Vector3(0, 0, -1), Vector3.UP).translated(Vector3(sd * 0.60, 0, 0)), PackedVector2Array([Vector2(-0.38, 0.50), Vector2(-0.30, 0.68), Vector2(-0.20, 0.73), Vector2(0.20, 0.73), Vector2(0.30, 0.68), Vector2(0.38, 0.50), Vector2(0.38, 0.80), Vector2(-0.38, 0.80)]), [], 0.004)
	rbx("black", Vector3(1.60, 0.012, 0.80), Vector3(0, 0.728, 0.0), 0.004)

# ---------- платформа ----------
const PF := -1.70
const PB := -3.755
func _board(X: Transform3D, x0: float, x1: float) -> void:      # борт с тремя зигами; местная z — наружу
	var F0 := F; F = F0 * X; var P: Array = [Vector2(0, 0.865), Vector2(0.0, 0.905)]
	for y: float in [0.925, 1.050, 1.175]: P.append_array([Vector2(0.0, y), Vector2(0.016, y + 0.012), Vector2(0.016, y + 0.066), Vector2(0.0, y + 0.078)])
	P.append_array([Vector2(0.0, 1.268), Vector2(0.012, 1.272), Vector2(0.012, 1.292), Vector2(-0.018, 1.292)]); strip("bed", P, x0, x1, 0.004); rbx("bed", Vector3(x1 - x0, 0.036, 0.024), Vector3((x0 + x1) * 0.5, 1.276, -0.004), 0.004); for x: float in [x0 + 0.012, x1 - 0.012]: rbx("bed", Vector3(0.024, 0.425, 0.034), Vector3(x, 1.078, 0.004), 0.004)
	F = F0
func _strap(X: Transform3D, x: float) -> void:      # стойка с петлёй внизу
	var F0 := F; F = F0 * X; rbx("bed", Vector3(0.046, 0.43, 0.012), Vector3(x, 1.055, 0.028), 0.003); for y: float in [0.90, 1.01, 1.13, 1.25]: cyl("steel", Vector3(x, y, 0.032), Vector3(x, y, 0.040), 0.009, 6)
	cyl("dark", Vector3(x - 0.035, 0.842, 0.022), Vector3(x + 0.035, 0.842, 0.022), 0.012, 12); F = F0
func _bed() -> void:
	var L := Transform3D(Basis(Vector3(0, 0, -1), Vector3.UP, Vector3.RIGHT), Vector3(0.967, 0, 0)); var R := Transform3D(Basis(Vector3(0, 0, 1), Vector3.UP, Vector3.LEFT), Vector3(-0.967, 0, 0)); var T := Transform3D(Basis(Vector3.LEFT, Vector3.UP, Vector3.FORWARD), Vector3(0, 0, PB + 0.020)); var H := Transform3D(Basis.IDENTITY, Vector3(0, 0, PF - 0.020))
	_board(L, -PF, -PB); _board(R, PB, PF); _board(T, -0.955, 0.955); _board(H, -0.955, 0.955)
	for z: float in [-1.96, -2.74, -3.52]: _strap(L, -z); _strap(R, z)
	for x: float in [-0.62, 0.0, 0.62]: _strap(T, x); _strap(H, x)
	rbx("bed", Vector3(1.92, 0.022, PF - PB - 0.03), Vector3(0, 0.868, (PF + PB) * 0.5), 0.004); for i in 11: bx("trim", Vector3(0.005, 0.002, PF - PB - 0.06), Vector3(-0.80 + i * 0.16, 0.8800, (PF + PB) * 0.5))
	for i in 6: rbx("bed", Vector3(1.86, 0.055, 0.05), Vector3(0, 0.830, PF - 0.10 - i * 0.37), 0.004)
	for sd: float in [-1.0, 1.0]: rbx("bed", Vector3(0.022, 0.05, PF - PB), Vector3(sd * 0.958, 0.838, (PF + PB) * 0.5), 0.004); rbx("dark", Vector3(0.06, 0.155, PF - PB - 0.08), Vector3(sd * 0.41, 0.722, (PF + PB) * 0.5), 0.005)
	for sd: float in [-1.0, 1.0]:
		var S := L if sd > 0.0 else R
		for i in 6: var z := -1.86 - i * 0.355; var p := S * Vector3(-z * sd, 1.08, 0.020); tb("galv", [p, p + Vector3(sd * 0.022, -0.012, 0), p + Vector3(sd * 0.026, -0.034, 0), p + Vector3(sd * 0.012, -0.044, 0)], 0.0045, 6)      # крючки
		var q := T * Vector3(sd * 0.86, 1.06, 0.020); cyl("trim", q, q + Vector3(0, 0, -0.006), 0.040, 24); cyl("rlens", q, q + Vector3(0, 0, -0.012), 0.034, 24)
		for z: float in [PB - 0.022]: var c := Vector3(sd * 0.945, 1.22, z); rbx("dark", Vector3(0.05, 0.030, 0.014), c, 0.004); tb("galv", [c + Vector3(-sd * 0.02, 0, -0.008), c + Vector3(sd * 0.05, 0.0, -0.01), c + Vector3(sd * 0.055, 0.0, 0.05)], 0.005, 6)      # запоры заднего борта
		# задний фонарь на трубчатом кронштейне, брызговики
		tb("dark", bend([Vector3(sd * 0.50, 0.77, PB + 0.10), Vector3(sd * 0.50, 0.70, PB - 0.018), Vector3(sd * 0.88, 0.70, PB - 0.018), Vector3(sd * 0.88, 0.80, PB - 0.018), Vector3(sd * 0.88, 0.82, PB + 0.10)], 0.03), 0.010, 8); var f := Vector3(sd * 0.70, 0.755, PB - 0.022); rbx("plast", Vector3(0.235, 0.088, 0.030), f, 0.008)
		for w: Array in [["olens", 0.072], ["rlens", 0.0], ["rlens", -0.072]]: rbx(w[0], Vector3(0.069, 0.074, 0.030), f + Vector3(sd * w[1], 0, -0.018), 0.008)
		pan("rubber", sheet(Vector3(sd * 0.74, 0, -3.05), Vector3.LEFT, Vector3.UP), rrect(-0.16, 0.20, 0.16, 0.56, 0.02), [], 0.006); pan("dark", sheet(Vector3(sd * 0.74, 0, -3.049), Vector3.LEFT, Vector3.UP), rrect(-0.165, 0.50, 0.165, 0.83, 0.01), [], 0.004); pan("rubber", sheet(Vector3(sd * 0.74, 0, -2.075), Vector3.LEFT, Vector3.UP), rrect(-0.16, 0.36, 0.16, 0.82, 0.02), [], 0.006); for i in 3: cyl("bright", Vector3(sd * 0.74 - 0.10 + i * 0.10, 0.53, -3.052), Vector3(sd * 0.74 - 0.10 + i * 0.10, 0.53, -3.060), 0.008, 8)
	# запаска под полом
	var F0 := F; F = Transform3D(Basis(Vector3.BACK, PI / 2.0), Vector3(0, 0.625, -3.30)); _wheel(); F = F0; tb("dark", [Vector3(0, 0.80, -3.30), Vector3(0, 0.55, -3.30)], 0.010, 8); rbx("dark", Vector3(0.30, 0.012, 0.05), Vector3(0, 0.55, -3.30), 0.004)

# ---------- тент ----------
const TX := [0.999, 0.988, 0.965, 0.940, 0.905, 0.845, 0.45, 0.0, -0.45, -0.845, -0.905, -0.940, -0.965, -0.988, -0.999]
const TV := [1.185, 1.50, 1.88, 2.11, 2.205, 2.250, 2.315, 2.350, 2.315, 2.250, 2.205, 2.11, 1.88, 1.50, 1.185]
const FOLD := [[-1.78, -0.42, -0.10, 0.026, 0.030], [-1.95, -0.30, 0.05, 0.020, 0.024], [-2.36, 0.34, -0.05, 0.030, 0.032], [-2.42, 0.10, 0.10, 0.018, 0.022], [-2.46, -0.26, 0.05, 0.026, 0.028], [-2.60, -0.55, 0.16, 0.020, 0.026], [-3.02, 0.46, -0.12, 0.026, 0.030], [-3.08, 0.16, 0.0, 0.022, 0.024], [-3.12, -0.20, -0.06, 0.028, 0.030], [-3.60, 0.38, 0.0, 0.026, 0.028], [-3.70, 0.12, 0.05, 0.016, 0.020]]      # складки: z у верха, наклон, изгиб, высота, ширина
static func cloth(p: Vector2) -> Vector3:
	var u := clampf(p.x, 0.0, 14.0); var i := mini(int(u), 13); var T: Array = [float(i), float(i + 1)]; var x := pchip(range(15), TX, u); var y := pchip(range(15), TV, u); var z := p.y; var s := 1.0 if u < 7.0 else -1.0; var d := 0.0; var e := minf(z - (PB - 0.004), (PF + 0.004) - z)
	if y < 2.24:
		var yn := (2.24 - y) / 1.055; var en := sin(PI * clampf(yn * 0.93 + 0.05, 0.0, 1.0)) * smoothstep(0.0, 0.10, e)
		for f: Array in FOLD:
			var q: float = z + (0.07 if s < 0.0 else 0.0) - (float(f[0]) + float(f[1]) * yn * (1.25 if s < 0.0 else 1.0) + float(f[2]) * yn * yn); var w: float = float(f[4]) * (0.7 + 1.4 * yn); q /= w; d += float(f[3]) * en * (exp(-q * q) - 0.45 * exp(-q * q * 0.22))
		d += 0.006 * sin(z * 9.0 + y * 5.0) * en
		x += s * d
	else: var c := (z - PF) / 0.685; y -= 0.022 * pow(sin(PI * c), 2.0) * smoothstep(0.0, 0.30, absf(absf(x) - 0.90)) - 0.004 * sin(z * 21.0 + x * 4.0) * smoothstep(0.0, 0.1, e)
	return Vector3(x, y, z)
func _tent() -> void:
	var us: Array = lin(0.0, 3.0, 0.2) + lin(3.0, 5.0, 0.25).slice(1) + lin(5.0, 9.0, 0.34).slice(1) + lin(9.0, 11.0, 0.25).slice(1) + lin(11.0, 14.0, 0.2).slice(1); skin("tent", cloth, PackedVector2Array([Vector2(0, PB - 0.004), Vector2(14, PB - 0.004), Vector2(14, PF + 0.004), Vector2(0, PF + 0.004)]), [], us, lin(PB - 0.004, PF + 0.004, 0.032), 0.003)
	var O := PackedVector2Array(); for i in 57: var q := cloth(Vector2(i * 0.25, PB)); O.append(Vector2(-q.x, q.y))
	var I := PackedVector2Array([Vector2(0.90, 1.185), Vector2(0.885, 1.50), Vector2(0.850, 1.98), Vector2(0.825, 2.06), Vector2(0.76, 2.105), Vector2(0.0, 2.185), Vector2(-0.76, 2.105), Vector2(-0.825, 2.06), Vector2(-0.850, 1.98), Vector2(-0.885, 1.50), Vector2(-0.90, 1.185)]); var Q := O.duplicate(); Q.append_array(I); pan("tent", sheet(Vector3(0, 0, PB - 0.002), Vector3.LEFT, Vector3.UP), Q, [], 0.004)
	var W := PackedVector2Array(); for q in O: W.append(Vector2(-q.x, q.y))
	pan("tent", sheet(Vector3(0, 0, PF + 0.002), Vector3.RIGHT, Vector3.UP), W, [], 0.004)
	for z: float in [PF - 0.03, -2.385, -3.07, PB + 0.03]:      # дуги каркаса
		var P: Array = []; for i in 15: P.append(Vector3(TX[i] * 0.965, TV[i] - 0.018 if i > 3 and i < 11 else TV[i] - (0.30 if i == 0 or i == 14 else 0.01), z))
		tb("dark", P, 0.012, 8)
	for x: float in [-0.80, 0.0, 0.80]: tb("dark", [Vector3(x, 2.235 if x != 0.0 else 2.322, PF - 0.03), Vector3(x, 2.235 if x != 0.0 else 2.322, PB + 0.03)], 0.010, 8)
	for sd: float in [-1.0, 1.0]:      # верёвка от люверсов к крючкам
		var P: Array = [Vector3(sd * 1.006, 1.212, PF + 0.01)]
		for i in 6: var z := -1.86 - i * 0.355; P.append(Vector3(sd * 1.012, 1.050, z)); if i < 5: P.append(Vector3(sd * 1.008, 1.216, z - 0.1775))
		P.append(Vector3(sd * 1.006, 1.212, PB - 0.01)); tb("rope", P, 0.0042, 6)
		for i in 7: var z := -1.86 + 0.1775 - i * 0.355; z = clampf(z, PB + 0.03, PF - 0.02); turn("galv", Vector3(sd * 0.998, 1.216, z), Vector3(sd * 1.006, 1.216, z), [Vector2(0.009, 0.0), Vector2(0.017, 0.002), Vector2(0.017, 0.005), Vector2(0.009, 0.008), Vector2(0.009, 0.0)], 14)

# ---------- колесо 225/75R16 ----------
static func disc(p: Vector2) -> Vector3:      # диск: угол, радиус → выштамповка
	return Vector3(pchip([0.045, 0.060, 0.085, 0.112, 0.135, 0.165, 0.190], [0.040, 0.041, 0.030, 0.026, 0.040, 0.036, 0.012], p.y), cos(p.x) * p.y, sin(p.x) * p.y)
func _wheel() -> void:
	turn("rubber", Vector3(-0.112, 0, 0), Vector3(0.112, 0, 0), [Vector2(0.205, 0.022), Vector2(0.222, 0.012), Vector2(0.262, 0.002), Vector2(0.292, 0.0), Vector2(0.322, 0.006), Vector2(0.346, 0.018), Vector2(0.358, 0.032), Vector2(0.363, 0.060), Vector2(0.364, 0.112), Vector2(0.363, 0.164), Vector2(0.358, 0.192), Vector2(0.346, 0.206), Vector2(0.322, 0.218), Vector2(0.292, 0.224), Vector2(0.262, 0.222), Vector2(0.222, 0.212), Vector2(0.205, 0.202)], 56)
	for i in 34:      # протектор: плечевые грунтозацепы и две средние дорожки
		for sd: float in [-1.0, 1.0]:
			var a0 := TAU * (i + (0.5 if sd > 0.0 else 0.0)) / 34.0; var R: Array = []
			for q: Array in [[0.060, WY - 0.0005, 0.0225], [0.088, WY - 0.003, 0.0225], [0.099, 0.360, 0.021], [0.1065, 0.343, 0.018]]:
				var r: float = q[1]; var h: float = float(q[2]) / r; var x: float = sd * float(q[0]); var c := a0 + (float(q[0]) - 0.06) * 1.6; var ri := r - (0.012 if r > 0.355 else 0.008); R.append(PackedVector3Array([Vector3(x, cos(c - h) * ri, sin(c - h) * ri), Vector3(x, cos(c - h * 0.88) * r, sin(c - h * 0.88) * r), Vector3(x, cos(c + h * 0.88) * r, sin(c + h * 0.88) * r), Vector3(x, cos(c + h) * ri, sin(c + h) * ri)]))
			loft("rubber", R); var b0 := a0 + 0.05; var Q: Array = []
			for r: float in [0.360, WY]:
				var o := PackedVector3Array()
				for d: Vector2 in [Vector2(0.006, -0.026), Vector2(0.036, -0.020), Vector2(0.050, 0.004), Vector2(0.046, 0.026), Vector2(0.016, 0.022), Vector2(0.004, 0.002)]: var an := b0 + d.y / r; o.append(Vector3(sd * d.x, cos(an) * r, sin(an) * r))
				Q.append(o)
			loft("rubber", Q)
	# обод с наружной и внутренней поверхностью, диск с десятью окнами
	turn("silver", Vector3(-0.092, 0, 0), Vector3(0.092, 0, 0), [Vector2(0.190, 0.004), Vector2(0.216, 0.0), Vector2(0.2175, 0.006), Vector2(0.205, 0.014), Vector2(0.203, 0.035), Vector2(0.180, 0.060), Vector2(0.180, 0.110), Vector2(0.202, 0.140), Vector2(0.204, 0.170), Vector2(0.2175, 0.178), Vector2(0.216, 0.184), Vector2(0.206, 0.182), Vector2(0.196, 0.168), Vector2(0.192, 0.138), Vector2(0.175, 0.112), Vector2(0.175, 0.060), Vector2(0.194, 0.034), Vector2(0.190, 0.004)], 48)
	var H: Array = []
	for i in 10:
		var c := PackedVector2Array(); var a0 := TAU * (i + 0.5) / 10.0; for q in 14: var t := TAU * q / 14.0; c.append(Vector2(a0 + cos(t) * 0.020 / 0.150, 0.150 + sin(t) * 0.0135))
		H.append(c)
	skin("silver", disc, PackedVector2Array([Vector2(0, 0.045), Vector2(TAU, 0.045), Vector2(TAU, 0.190), Vector2(0, 0.190)]), H, lin(0.0, TAU, TAU / 60.0), [0.045, 0.060, 0.072, 0.085, 0.098, 0.112, 0.124, 0.136, 0.150, 0.165, 0.178, 0.190], 0.006)
	for i in 5: var a0 := TAU * i / 5.0; var p := Vector3(0.027, cos(a0) * 0.0697, sin(a0) * 0.0697); cyl("bright", p, p + Vector3(0.022, 0, 0), 0.0135, 6); cyl("bright", p, p + Vector3(0.030, 0, 0), 0.007, 10)
	turn("silver", Vector3(0.030, 0, 0), Vector3(1, 0, 0), [Vector2(0.050, 0.0), Vector2(0.048, 0.030), Vector2(0.042, 0.044), Vector2(0.026, 0.050), Vector2(0.0, 0.051)], 32); turn("dark", Vector3(-0.10, 0, 0), Vector3(0.028, 0, 0), [Vector2(0.0, 0.0), Vector2(0.165, 0.0), Vector2(0.165, 0.050), Vector2(0.14, 0.066), Vector2(0.085, 0.080), Vector2(0.060, 0.128), Vector2(0.0, 0.128)], 32)

# ---------- салон ----------
static func hump(p: Vector2) -> Vector3:      # крышка моторного отсека с углублением: угол, z
	var c := cos(p.x); var s := sin(p.x); var z := p.y; var t := clampf((z - 0.03) / 0.152, 0.0, 1.0); var e := clampf((-0.50 - z) / 0.14, 0.0, 1.0); var q := pow(maxf(0.0, 1.0 - pow(t, 2.6)), 0.385) * pow(maxf(0.0, 1.0 - pow(e, 2.6)), 0.385); var x := 0.318 * (0.86 + 0.14 * q) * signf(c) * pow(absf(c), 0.36); var y := FL + (1.172 - FL) * q * pow(maxf(s, 0.0), 0.36)
	if s > 0.5: y -= 0.013 * smoothstep(0.0, 0.028, 0.165 - absf(x)) * smoothstep(0.0, 0.028, z + 0.42) * smoothstep(0.0, 0.028, -0.02 - z)
	return Vector3(x, y, z)
static func tunnel(p: Vector2) -> Vector3:      # короб пола перед крышкой
	var c := cos(p.x); var s := sin(p.x); return Vector3(0.262 * signf(c) * pow(absf(c), 0.40), FL + 0.232 * pow(maxf(s, 0.0), 0.40) + 0.05 * smoothstep(0.45, 0.80, p.y), p.y)
static func dash(p: Vector2) -> Vector3:      # металлическая панель: x, номер точки профиля
	var x := clampf(p.x, -0.86, 0.86); var c := _col(absf(x), 1.372, 0); var z0 := hull(c).z - 0.036; var T: Array = range(8); return Vector3(x, pchip(T, [1.373, 1.338, 1.324, 1.302, 1.272, 1.176, 1.160, 1.157], p.y), pchip(T, [z0, minf(0.545, z0 - 0.012), 0.502, 0.479, 0.470, 0.470, 0.475, 0.492], p.y))
func _chair(x: float, z: float) -> void:
	pad("cloth", Vector3(x, 1.005, z + 0.09), Vector3(0.50, 0.145, 0.53), Vector3(deg_to_rad(-6.0), 0, 0), 0); pad("insert", Vector3(x, 1.050, z + 0.08), Vector3(0.27, 0.068, 0.40), Vector3(deg_to_rad(-6.0), 0, 0), 0); pad("cloth", Vector3(x, 1.345, z - 0.215), Vector3(0.49, 0.66, 0.135), Vector3(deg_to_rad(-12.0), 0, 0), 0, 0.78); pad("cloth", Vector3(x, 1.655, z - 0.280), Vector3(0.345, 0.29, 0.105), Vector3(deg_to_rad(-9.0), 0, 0), 0, 0.82); pad("insert", Vector3(x, 1.315, z - 0.170), Vector3(0.25, 0.50, 0.078), Vector3(deg_to_rad(-12.0), 0, 0), 0, 0.86)
	rbx("black", Vector3(0.44, 0.17, 0.44), Vector3(x, FL + 0.095, z + 0.06), 0.02); for sd: float in [-1.0, 1.0]: tb("dark", [Vector3(x + sd * 0.17, 0.932, z - 0.18), Vector3(x + sd * 0.17, 0.932, z + 0.32)], 0.010, 6); turn("black", Vector3(x + sd * 0.245, 1.055, z - 0.175), Vector3(x + sd * 0.262, 1.055, z - 0.175), [Vector2(0.0, 0.0), Vector2(0.050, 0.0), Vector2(0.046, 0.017), Vector2(0.0, 0.017)], 20)
func _cabin() -> void:
	# пол, моторный щит, боковые обивки, задняя стенка
	pan("mat", sheet(Vector3(0, FL, 0), Vector3.BACK, Vector3.RIGHT), PackedVector2Array([Vector2(0.66, -0.84), Vector2(0.66, 0.84), Vector2(0.40, 0.885), Vector2(-1.43, 0.885), Vector2(-1.43, -0.885), Vector2(0.40, -0.885)]), [], 0.012)
	quad("mat", [Vector3(0.84, FL, 0.655), Vector3(0.57, 0.93, 0.872), Vector3(-0.57, 0.93, 0.872), Vector3(-0.84, FL, 0.655)]); quad("trim", [Vector3(0.57, 0.93, 0.872), Vector3(0.52, 1.30, 0.785), Vector3(-0.52, 1.30, 0.785), Vector3(-0.57, 0.93, 0.872)]); for i in 26: bx("black", Vector3(1.70, 0.003, 0.008), Vector3(0, FL + 0.0015, 0.64 - i * 0.022))
	var A: Array = []; for z: float in [-0.36, -0.60, -0.90, -1.20, -1.36]: A.append(_col(z, 0.75, 2))
	var O := PackedVector2Array(); for sd: float in [1.0, -1.0]:
		var a0: float = A[0].x if sd > 0.0 else 13.85; var top := 1.868
		if sd > 0.0: O.append(Vector2(a0, 0.75))
		O.append(Vector2(18.0, 0.75) if sd > 0.0 else Vector2(18.0, top))
		if sd < 0.0: O.append(Vector2(a0, top))
	var hh: Array = [side(1.0, RWIN, 0.06, 0.030)]
	for sd: float in [1.0, -1.0]: hh.append(face([Vector2(sd * 0.055, 1.50), Vector2(sd * 0.605, 1.50), Vector2(sd * 0.605, 1.81), Vector2(sd * 0.055, 1.81)], 0.12, 1))
	body("trim", O, [hh[0], hh[1]], 0.004, "", -0.0345); var O2 := PackedVector2Array([Vector2(-18.0, 0.75), Vector2(-14.0, 0.75), Vector2(-14.0, 1.868), Vector2(-18.0, 1.868)]); body("trim", O2, [hh[2]], 0.004, "", -0.0345)
	for x: float in [-0.75, -0.45, -0.15, 0.15, 0.45, 0.75]: for y: float in [1.845, 1.44]: cyl("bright", Vector3(x, y, -1.441), Vector3(x, y, -1.437), 0.007, 10)
	for z: float in [-0.42, -0.62, -0.85, -1.08, -1.30]: for y: float in [1.838, 1.315]: var p := at_side(1.0, z, y, -0.040); cyl("bright", p, p - Vector3(0.004, 0, 0), 0.006, 10)
	for sd: float in [-1.0, 1.0]: body("trim", side(sd, [Vector2(0.20, 1.835), Vector2(0.20, 1.878), Vector2(-0.44, 1.878), Vector2(-0.44, 1.835)]), [], 0.003, "", -0.037)
	# крышка мотора, короб, сиденья
	skin("carpet", hump, PackedVector2Array([Vector2(0, -0.639), Vector2(PI, -0.639), Vector2(PI, 0.181), Vector2(0, 0.181)]), [], lin(0.0, 0.62, 0.105) + lin(0.62, PI - 0.62, 0.085).slice(1) + lin(PI - 0.62, PI, 0.105).slice(1), [-0.639, -0.632, -0.62, -0.60, -0.57, -0.53, -0.48, -0.42, -0.406, -0.392, -0.36, -0.28, -0.20, -0.12, -0.062, -0.048, -0.034, -0.02, 0.03, 0.08, 0.12, 0.15, 0.17, 0.178, 0.181]); skin("carpet", tunnel, PackedVector2Array([Vector2(0, 0.08), Vector2(PI, 0.08), Vector2(PI, 0.84), Vector2(0, 0.84)]), [], lin(0.0, PI, PI / 28.0), lin(0.08, 0.84, 0.076))
	for x: float in [-0.605, 0.605]: _chair(x * 0.94, -0.09)
	for x: float in [-0.52, 0.0, 0.52]:      # задний ряд: три отдельных сиденья на трубчатой раме
		pad("cloth", Vector3(x, 1.030, -0.965), Vector3(0.475, 0.125, 0.47), Vector3(deg_to_rad(-4.0), 0, 0), 0); pad("insert", Vector3(x, 1.068, -1.00), Vector3(0.26, 0.060, 0.33), Vector3(deg_to_rad(-4.0), 0, 0), 0); pad("cloth", Vector3(x, 1.360, -1.245), Vector3(0.47, 0.68, 0.105), Vector3(deg_to_rad(-9.0), 0, 0), 0, 0.76); pad("insert", Vector3(x, 1.320, -1.206), Vector3(0.25, 0.50, 0.060), Vector3(deg_to_rad(-9.0), 0, 0), 0, 0.85)
		rbx("black", Vector3(0.026, 0.085, 0.034), Vector3(x + 0.225, 1.105, -1.075), 0.006, Vector3(0.5, 0, 0)); rbx("red", Vector3(0.020, 0.018, 0.012), Vector3(x + 0.225, 1.145, -1.045), 0.003, Vector3(0.5, 0, 0))
	for z: float in [-0.76, -1.16]: tb("black", [Vector3(-0.77, 0.952, z), Vector3(0.77, 0.952, z)], 0.015, 10)
	for x: float in [-0.60, 0.0, 0.60]: for z: float in [-0.80, -1.16]: tb("black", [Vector3(x, 0.952, z), Vector3(x, FL + 0.006, z)], 0.013, 8); rbx("black", Vector3(0.07, 0.006, 0.07), Vector3(x, FL + 0.004, z), 0.002)
	rbx("black", Vector3(0.36, 0.16, 0.22), Vector3(0.27, FL + 0.085, -0.98), 0.02); for i in 7: bx("trim", Vector3(0.24, 0.006, 0.004), Vector3(0.27, FL + 0.04 + i * 0.014, -0.869)); tb("rubber", [Vector3(0.10, 0.80, -0.98), Vector3(0.0, 0.79, -0.86), Vector3(-0.06, 0.78, -0.66)], 0.018, 8)      # отопитель салона
	for q: Array in [[0.862, -0.395, -0.30], [-0.862, -0.395, -0.30], [0.840, -1.30, -1.16], [-0.840, -1.30, -1.16]]:      # ремни безопасности
		var s := signf(q[0]); var x: float = q[0]; rbx("black", Vector3(0.030, 0.050, 0.055), Vector3(x - s * 0.012, 1.60, q[1]), 0.008); quad("black", [Vector3(x - s * 0.022, 0.86, float(q[1]) - 0.022), Vector3(x - s * 0.022, 0.86, float(q[1]) + 0.022), Vector3(x - s * 0.030, 1.59, float(q[1]) + 0.022), Vector3(x - s * 0.030, 1.59, float(q[1]) - 0.022)]); rbx("black", Vector3(0.05, 0.13, 0.09), Vector3(x - s * 0.02, 0.84, q[1]), 0.012)
	for sd: float in [-1.0, 1.0]: rbx("black", Vector3(0.028, 0.13, 0.040), Vector3(sd * 0.335, 1.06, -0.235), 0.007, Vector3(0.35, 0, 0)); rbx("red", Vector3(0.022, 0.022, 0.014), Vector3(sd * 0.335, 1.123, -0.210), 0.004, Vector3(0.35, 0, 0))
	_dash(); _controls()
	# козырьки, зеркало, плафон, поручень пассажира
	for sd: float in [-1.0, 1.0]: rbx("head", Vector3(0.40, 0.014, 0.135), Vector3(sd * 0.40, 1.925, 0.345), 0.006, Vector3(deg_to_rad(47.0), 0, 0)); tb("bright", [Vector3(sd * 0.60, 1.862, 0.425), Vector3(sd * 0.18, 1.862, 0.425)], 0.004, 6)
	cyl("black", Vector3(0, 1.862, 0.47), Vector3(0, 1.80, 0.435), 0.006, 8); mir(Vector3(0, 1.778, 0.425), Vector3(0.505, 1.655, -0.10), 0.215, 0.062, 0.024)
	rbx("wlens", Vector3(0.17, 0.018, 0.075), Vector3(0, 2.012, -0.36), 0.008); var a := at_side(-1.0, 0.44, 1.50, -0.04); var b := at_side(-1.0, 0.34, 1.72, -0.04); tb("black", [a, a + Vector3(0.05, 0.01, 0), b + Vector3(0.05, -0.01, 0), b], 0.011, 8)
func _dash() -> void:
	skin("body", dash, PackedVector2Array([Vector2(-0.835, 0), Vector2(0.835, 0), Vector2(0.835, 7), Vector2(-0.835, 7)]), [], lin(-0.835, 0.835, 0.08), [0.0, 0.5, 0.9, 1.0, 1.2, 1.5, 1.8, 2.1, 2.4, 2.7, 3.0, 3.4, 4.0, 5.0, 5.4, 5.8, 6.2, 7.0], 0.003, "black")
	var X := sheet(Vector3(0, 0, 0.4695), Vector3.LEFT, Vector3.UP)      # лицо панели: вправо по листу — к пассажиру
	pan("plast", X, rpoly([Vector2(-0.083, 1.168), Vector2(0.083, 1.168), Vector2(0.074, 1.292), Vector2(-0.074, 1.292)], 0.020), [], 0.010); var g := rpoly([Vector2(-0.088, 1.163), Vector2(0.088, 1.163), Vector2(0.078, 1.297), Vector2(-0.078, 1.297)], 0.024); var gp: Array = []; for p in g: gp.append(X * Vector3(p.x, p.y, 0.002))
	gp.append(gp[0]); tb("plast", gp, 0.0055, 8, false)
	pan("black", X, rrect(-0.372, 1.192, -0.118, 1.258, 0.006), [], 0.004); pan("plast", X.translated_local(Vector3(0, 0, 0.004)), rrect(-0.366, 1.198, -0.186, 1.250, 0.004), [], 0.010); cyl("trim", X * Vector3(-0.342, 1.224, 0.003), X * Vector3(-0.342, 1.224, 0.018), 0.017, 24); pan("screen", X.translated_local(Vector3(0, 0, 0.005)), rrect(-0.316, 1.222, -0.196, 1.244, 0.003), [], 0.002); for i in 6: rbx("trim", Vector3(0.015, 0.007, 0.004), X * Vector3(-0.306 + i * 0.020, 1.208, 0.006), 0.001)
	for x: float in [-0.166, -0.140]: rbx("trim", Vector3(0.017, 0.042, 0.010), X * Vector3(x, 1.224, 0.006), 0.005); cyl("green", X * Vector3(x, 1.234, 0.010), X * Vector3(x, 1.234, 0.0125), 0.003, 10)
	rbx("black", Vector3(0.034, 0.030, 0.010), X * Vector3(-0.350, 1.282, 0.003), 0.003); pan("red", X.translated_local(Vector3(0, 0, 0.010)), PackedVector2Array([Vector2(-0.357, 1.276), Vector2(-0.343, 1.276), Vector2(-0.350, 1.288)]), [], 0.002)
	turn("black", X * Vector3(0.145, 1.214, 0.0), X * Vector3(0.145, 1.214, 1.0), [Vector2(0.021, 0.0), Vector2(0.021, 0.006), Vector2(0.015, 0.008), Vector2(0.013, 0.002), Vector2(0.0, 0.002)], 22)      # розетка 12 В
	pan("body", X.translated_local(Vector3(0, 0, 0.005)), rrect(0.500, 1.170, 0.800, 1.288, 0.008), [], 0.005); tb("trim", [X * Vector3(0.500, 1.170, 0.001), X * Vector3(0.800, 1.170, 0.001), X * Vector3(0.800, 1.288, 0.001), X * Vector3(0.500, 1.288, 0.001), X * Vector3(0.500, 1.170, 0.001)], 0.0022, 6); pan("body", X.translated_local(Vector3(0, 0, 0.008)), rrect(0.515, 1.185, 0.785, 1.228, 0.010), [], 0.004); cyl("black", X * Vector3(0.650, 1.262, 0.004), X * Vector3(0.650, 1.262, 0.024), 0.013, 18)      # вещевой ящик
	pan("black", X.translated_local(Vector3(0, 0, -0.004)), rpoly([Vector2(-0.128, 1.156), Vector2(-0.112, 1.106), Vector2(0.112, 1.106), Vector2(0.128, 1.156)], 0.006), [], 0.02); rbx("plast", Vector3(0.060, 0.050, 0.03), Vector3(0.335, 1.124, 0.478), 0.004); cyl("black", Vector3(0.335, 1.124, 0.462), Vector3(0.335, 1.124, 0.444), 0.016, 20); rbx("trim", Vector3(0.006, 0.034, 0.010), Vector3(0.335, 1.124, 0.441), 0.002, Vector3(0, 0, 0.6))
	for sd: float in [-1.0, 1.0]:      # щели обдува стекла и рукава под панелью
		var p := dash(Vector2(sd * 0.46, 0.75)); rbx("black", Vector3(0.24, 0.004, 0.018), p + Vector3(0, 0.001, 0), 0.0015, Vector3(0.20, 0, 0)); var P: Array = []
		for i in 40: var t := i / 39.0; P.append(Vector3(sd * lerpf(0.13, 0.60, t), 1.095 - 0.025 * sin(PI * t) + 0.05 * t, 0.56 + 0.03 * t) + Vector3(0, 0.0, 0.004 if i % 2 == 0 else 0.0))
		tb("black", P, 0.034, 14); tb("rubber", bend([Vector3(sd * 0.05, 1.03, 0.60), Vector3(sd * 0.17, 1.02, 0.50), Vector3(sd * 0.235, 0.99, 0.36)], 0.06), 0.031, 14); turn("bright", Vector3(sd * 0.105, 1.026, 0.555), Vector3(sd * 0.120, 1.024, 0.543), [Vector2(0.034, 0.0), Vector2(0.034, 0.012), Vector2(0.031, 0.012)], 20)
	turn("black", Vector3(0, 1.055, 0.66), Vector3(0, 1.055, 0.53), [Vector2(0.0, 0.0), Vector2(0.085, 0.0), Vector2(0.085, 0.07), Vector2(0.060, 0.09), Vector2(0.030, 0.095), Vector2(0.030, 0.125), Vector2(0.0, 0.128)], 28); rbx("black", Vector3(0.26, 0.18, 0.12), Vector3(0, 1.06, 0.70), 0.02)
func _controls() -> void:
	# руль: обод, ступица, две широкие спицы; колонка, переключатели, замок
	var c := Vector3(0.505, 1.43, 0.26); var n := Vector3(0, 0.812, -0.583); var t := Vector3(0, 0.583, 0.812); var E := Basis(Vector3.LEFT, t, n); var W := Transform3D(E, c); var P: Array = []
	for i in 49: P.append(W * Vector3(cos(TAU * i / 48.0) * 0.198, sin(TAU * i / 48.0) * 0.198, 0))
	tb("plast", P, 0.0145, 12, false); var F0 := F; F = F0 * W; pad("plast", Vector3(0, -0.005, -0.028), Vector3(0.215, 0.155, 0.052), Vector3.ZERO, 0, 0.72)
	for sd: float in [-1.0, 1.0]: loft("plast", [_oval(Vector3(sd * 0.075, -0.012, -0.030), 0.040, 0.016), _oval(Vector3(sd * 0.130, -0.018, -0.020), 0.032, 0.012), _oval(Vector3(sd * 0.190, -0.020, -0.002), 0.030, 0.010)])
	F = F0; cyl("black", c - n * 0.05, c - n * 0.20, 0.036, 20, 0.044); cyl("black", c - n * 0.20, Vector3(0.505, FL + 0.03, 0.758), 0.030, 18); turn("black", Vector3(0.505, FL, 0.758), Vector3(0.505, FL + 0.2, 0.758), [Vector2(0.105, 0.0), Vector2(0.105, 0.010), Vector2(0.06, 0.018), Vector2(0.045, 0.05), Vector2(0.0, 0.05)], 24)
	var s0 := c - n * 0.075; for sd: float in [-1.0, 1.0]: tb("black", [s0, s0 + Vector3(sd * 0.09, 0.012, 0.0), s0 + Vector3(sd * 0.165, 0.030, -0.01)], 0.007, 8); cyl("black", s0 + Vector3(sd * 0.145, 0.026, -0.008), s0 + Vector3(sd * 0.185, 0.035, -0.013), 0.010, 12)
	rbx("black", Vector3(0.06, 0.05, 0.05), c - n * 0.17 + Vector3(-0.05, 0, 0), 0.012); cyl("bright", c - n * 0.17 + Vector3(-0.08, 0, 0), c - n * 0.17 + Vector3(-0.092, 0.0, 0), 0.012, 16)
	# педали: сцепление, тормоз, газ
	for q: Array in [[0.625, 0.905, 0.590, 0.062, 0.072], [0.425, 0.905, 0.590, 0.062, 0.072], [0.330, 0.850, 0.655, 0.050, 0.110]]: var p := Vector3(q[0], q[1], q[2]); rbx("rubber", Vector3(q[3], q[4], 0.014), p, 0.005, Vector3(deg_to_rad(38.0), 0, 0)); tb("dark", bend([p + Vector3(0, 0, 0.008), p + Vector3(0, -0.03, 0.10), p + Vector3(0, -0.12, 0.155)], 0.03), 0.009, 8); for i in 4: bx("black", Vector3(float(q[3]) * 0.8, 0.003, 0.003), p + Basis(Vector3.RIGHT, deg_to_rad(38.0)) * Vector3(0, -float(q[4]) * 0.33 + i * float(q[4]) * 0.22, -0.008))
	# рычаг КПП, ручной тормоз, два рычага раздаточной коробки
	turn("rubber", Vector3(0.165, 0.955, 0.265), Vector3(0.165, 1.05, 0.265), [Vector2(0.045, 0.0), Vector2(0.042, 0.012), Vector2(0.022, 0.022), Vector2(0.010, 0.040)], 18); tb("zinc", [Vector3(0.165, 0.95, 0.265), Vector3(0.180, 1.04, 0.275), Vector3(0.225, 1.155, 0.262)], 0.0075, 10); turn("black", Vector3(0.222, 1.140, 0.263), Vector3(0.246, 1.235, 0.252), [Vector2(0.0, 0.0), Vector2(0.013, 0.0), Vector2(0.018, 0.022), Vector2(0.030, 0.045), Vector2(0.032, 0.064), Vector2(0.025, 0.080), Vector2(0.0, 0.085)], 22)
	tb("black", [Vector3(0.290, 0.84, 0.40), Vector3(0.290, 1.00, 0.375), Vector3(0.290, 1.09, 0.360)], 0.012, 10); cyl("black", Vector3(0.290, 1.07, 0.363), Vector3(0.290, 1.115, 0.356), 0.016, 14); for x: float in [0.272, 0.308]: tb("zinc", [Vector3(x, 0.83, 0.415), Vector3(x, 1.0, 0.390)], 0.005, 6)
	for q: Array in [[-0.150, 0.225, -0.085, 1.165, 0.345], [-0.175, 0.240, -0.115, 1.195, 0.375]]: var a := Vector3(q[0], 0.95, q[1]); var b := Vector3(q[2], q[3], q[4]); tb("zinc", [a, a.lerp(b, 0.6) + Vector3(-0.012, 0.01, 0.0), b], 0.0065, 8); var s := SphereMesh.new(); s.radius = 0.0185; s.height = 0.037; s.radial_segments = 18; s.rings = 10; add("plast", s.get_mesh_arrays(), Transform3D(Basis.IDENTITY, b))
static func _oval(c: Vector3, h: float, d: float) -> PackedVector3Array:
	var R := PackedVector3Array(); for i in 14: var a := TAU * i / 14.0; R.append(c + Vector3(0, cos(a) * h, sin(a) * d))
	return R

func _signs() -> void:
	for sd: float in [-1.0, 1.0]:      # знак владельца на передних дверях, по выпуклости двери
		var n: Node3D = v.parts["door_fl" if sd > 0.0 else "door_fr"]; var c := Vector3(sd * 0.955, 0.97, 1.65)
		grt_fit(n, c - B.position - n.position, Vector3(0, 0, -sd), 0.38, ([-0.0047, -0.0024, -0.0024, 0.0024, 0.0047, 0.0047, -0.0019, 0.0006, 0.0008] if sd > 0.0 else [-0.0024, -0.0024, -0.0047, 0.0047, 0.0047, 0.0024, 0.0008, 0.0006, -0.0019]))
	B.add_child(decal(ART + "gos1.png", Vector3(0, 0.606, 1.018), Vector3.RIGHT, Vector3.UP, 0.52)); B.add_child(decal(ART + "gos1.png", Vector3(0.0, 0.735, PB - 0.002), Vector3.LEFT, Vector3.UP, 0.52)); F = Transform3D.IDENTITY; rbx("dark", Vector3(0.55, 0.13, 0.010), Vector3(0, 0.735, PB + 0.003), 0.004)
	for x: float in [-0.20, 0.20]: rbx("dark", Vector3(0.035, 0.17, 0.008), Vector3(x, 0.79, PB + 0.012), 0.003)
	_flush(B, "uaz_plate")
	var d := decal(ART + "dash.png", Vector3(0, 1.230, 0.4695), Vector3.LEFT, Vector3.UP, 0.146); var q := decal(ART + "keys.png", Vector3(0, 1.131, 0.4735), Vector3.LEFT, Vector3.UP, 0.205); var z := decal(ART + "znak.png", Vector3(0.505, 1.43, 0.26) + Vector3(0, 0.812, -0.583) * -0.0045 + Vector3(0, 0.583, 0.812) * 0.012, Vector3.LEFT, Vector3(0, 0.583, 0.812), 0.055)
	for e in [d, q]: var m: StandardMaterial3D = e.material_override; if m != null: m.emission_enabled = true; m.emission_texture = m.albedo_texture; m.emission_energy_multiplier = 0.35
	for e in [d, q, z]: e.visibility_range_end = 30.0; B.add_child(e)
