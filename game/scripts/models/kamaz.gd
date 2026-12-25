class_name Kamaz
extends MachineKit
## КАМАЗ-43118 с фургоном НефАЗ-4208 (вахта): наружная модель, кабина водителя, пассажирский салон. Размеры — docs/measure/kamaz_43118.md
## (заводские чертежи НефАЗ-4208, руководство КАМАЗ-43118, фото машин с шести сторон).
## Подвижное: колёса с поворотом передних, двери кабины, две двери фургона.
const ART := "res://assets/models/kamazn/"
const ZF := 2.90                     # мосты
const Z1 := -0.79
const Z2 := -2.11
const WX := 1.025
const WY := 0.605
const WR := 0.627
const ZB := 2.26                     # задняя стенка кабины
const FL := 1.36                     # пол кабины
const VF := 1.693                    # фургон: перед и зад
const VB := -4.02
const VY := 1.42                     # пол салона
const EYE := Vector3(0.628, 2.50, 3.10)
const DOOR := [Vector2(3.778, 2.735), Vector2(3.990, 2.137), Vector2(3.986, 1.70), Vector2(3.976, 1.285), Vector2(3.560, 1.282), Vector2(3.48, 1.378), Vector2(3.38, 1.468), Vector2(3.25, 1.558), Vector2(3.10, 1.618), Vector2(2.954, 1.640), Vector2(2.956, 2.20), Vector2(2.976, 2.735)]
const WIN := [Vector2(3.050, 2.187), Vector2(3.050, 2.676), Vector2(3.684, 2.676), Vector2(3.872, 2.187)]
const RWIN := [Vector2(2.372, 2.200), Vector2(2.392, 2.652), Vector2(2.692, 2.652), Vector2(2.672, 2.200)]
const WR_Z := [[0.433, -0.617], [-0.637, -1.687], [-1.717, -2.767]]                                   # окна правого борта: перед, зад
const WL_Z := [[1.395, 0.345], [0.325, -0.725], [-0.745, -1.795], [-1.815, -2.865], [-2.885, -3.780]]      # левого
var v: AuxVehicle
var B: Node3D
var US: Array
var VS := [1.262, 1.30, 1.34, 1.42, 1.50, 1.56, 1.63, 1.72, 1.82, 1.90, 1.95, 1.985, 2.015, 2.045, 2.07, 2.095, 2.12, 2.15, 2.20, 2.30, 2.44, 2.60, 2.79]
var UB: Array
var VV := [0.86, 1.32, 2.48, 3.17, 3.185, 3.20, 3.215, 3.23, 3.25, 3.27, 3.55, 3.90, 4.355]

func _node(nm: String, par: Node3D, pos: Vector3) -> Node3D:
	var n := Node3D.new(); n.name = nm; n.position = pos; par.add_child(n); v.parts[nm] = n; return n
func _flush(n: Node3D, nm: String) -> MeshInstance3D: var mi := k.build(n); mi.name = nm; k = Kit.new(); return mi

# ---------- поверхности ----------
## Кабина: p.x — столбец от середины лица (0) через угол (6…9), борт (9…16) к середине задней стенки (20), плюс — левый борт; p.y — высота
static func zs(y: float) -> float: return 4.003 - maxf(y - 2.137, 0.0) * 0.3547 - maxf(2.137 - y, 0.0) * 0.0186
static func hull(p: Vector2) -> Vector3:
	var y := p.y; var u := absf(p.x); var s := 1.0 if p.x >= 0.0 else -1.0; var w := pchip([1.25, 1.63, 2.05, 2.14, 2.74, 2.80], [1.150, 1.146, 1.112, 1.102, 1.071, 1.068], y)
	if u >= 17.0: return Vector3(s * (w - 0.06) * (20.0 - u) / 3.0, y, ZB)
	if u >= 16.0: var b := (u - 16.0) * PI * 0.5; return Vector3(s * (w - 0.06 + cos(b) * 0.06), y, ZB + 0.06 - sin(b) * 0.06)
	var z0 := zs(y)
	if u >= 9.0: return Vector3(s * w, y, lerpf(z0, ZB + 0.06, (u - 9.0) / 7.0))
	var zc := pchip([1.25, 1.35, 1.60, 1.80, 1.96, 2.03, 2.09, 2.15, 2.24, 2.50, 2.80], [4.195, 4.212, 4.228, 4.224, 4.200, 4.165, 4.100, 4.056, 4.028, 3.942, 3.840], y); var bow := minf(0.05, (zc - z0) * 0.42); var zf := zc - bow; var cx := clampf((zf - z0) * 0.9, 0.05, 0.15)
	if u >= 6.0: var a := (u - 6.0) / 3.0 * PI * 0.5; return Vector3(s * (w - cx + cx * sin(a)), y, z0 + (zf - z0) * cos(a))
	var t := u / 6.0; return Vector3(s * (w - cx) * t, y, zc - bow * t * t)
## Бампер: 0 — середина, 6…9 — угол до шва со ступенями
static func bmp(p: Vector2) -> Vector3:
	var y := p.y; var u := absf(p.x); var s := 1.0 if p.x >= 0.0 else -1.0; var zc := pchip([0.69, 0.75, 0.95, 1.10, 1.195, 1.225], [4.205, 4.240, 4.257, 4.247, 4.236, 4.205], y); var w := pchip([0.69, 0.78, 1.18, 1.225], [1.222, 1.235, 1.235, 1.222], y); var zf := zc - 0.055; var cx := 0.20; var z0 := 3.980
	if u >= 6.0: var a := (u - 6.0) / 3.0 * PI * 0.5; return Vector3(s * (w - cx + cx * pow(sin(a), 0.9)), y, z0 + (zf - z0) * pow(maxf(cos(a), 0.0), 0.9))
	var t := u / 6.0; return Vector3(s * (w - cx) * t, y, zc - 0.055 * t * t)
## Столбец по |x| (лицо) или по z (борт)
static func _cx(f: Callable, x: float, y: float, lo := 0.0, hi := 9.0, inv := false) -> float:
	for i in 16:
		var m := (lo + hi) * 0.5
		if (absf((f.call(Vector2(m, y)) as Vector3).x) < x) != inv: lo = m
		else: hi = m
	return (lo + hi) * 0.5
static func _cz(f: Callable, z: float, y: float, hi := 17.0) -> float:
	var lo := 0.0
	for i in 16:
		var m := (lo + hi) * 0.5
		if (f.call(Vector2(m, y)) as Vector3).z > z: lo = m
		else: hi = m
	return (lo + hi) * 0.5
static func side(sd: float, P: Array, r := 0.0, off := 0.0) -> PackedVector2Array:
	var Q := rpoly(P, r) if r > 0.0 else PackedVector2Array(P); if off != 0.0: Q = Geometry2D.offset_polygon(ccw(Q), off, Geometry2D.JOIN_MITER)[0]
	var R := PackedVector2Array(); for q in fine(Q, 0.08): R.append(Vector2(_cz(hull, q.x, q.y) * sd, q.y))
	return R
static func face(P: Array, r := 0.0, f := Callable(), back := false) -> PackedVector2Array:
	var Q := rpoly(P, r) if r > 0.0 else PackedVector2Array(P); var g := f if f.is_valid() else hull
	var R := PackedVector2Array(); for q in fine(Q, 0.08): R.append(Vector2((_cx(g, absf(q.x), q.y, 17.0, 20.0, true) if back else _cx(g, absf(q.x), q.y)) * (1.0 if q.x >= 0.0 else -1.0), q.y))
	return R
func body(m: String, P: PackedVector2Array, H: Array, th: float, back := "", off := 0.0) -> void: skin(m, hull, P, H, US, VS, th, back, off)
func gasket(P: PackedVector2Array, r: float, off := 0.0, m := "rubber") -> void: tb(m, on(hull, cut(P, US, VS), off), r, 8, false)
func at_side(sd: float, z: float, y: float, off := 0.0) -> Vector3: return on(hull, PackedVector2Array([Vector2(_cz(hull, z, y) * sd, y)]), off, false)[0]
func at_face(x: float, y: float, off := 0.0) -> Vector3: return on(hull, PackedVector2Array([Vector2(_cx(hull, absf(x), y) * (1.0 if x >= 0.0 else -1.0), y)]), off, false)[0]
## Крыша кабины: от водостока к середине
static func dome(p: Vector2) -> Vector3:
	var h := hull(Vector2(p.x, 2.79)); var c := Vector2(h.x, h.z); var n := (c - Vector2(0.0, clampf(c.y, 2.6, 3.4))).normalized(); c += n * 0.012; var q := c.lerp(Vector2(0.0, clampf(c.y, 2.55, 3.36)), p.y)
	return Vector3(q.x, 2.768 + pchip([0.0, 0.006, 0.022, 0.06, 0.13, 0.26, 0.50, 1.0], [0.0, 0.028, 0.080, 0.140, 0.186, 0.216, 0.235, 0.245], p.y), q.y)
## Борт и крыша фургона: p.x — вдоль борта, p.y — высота (до 3,17), выше — путь по скруглению и крыше
static func vx(y: float) -> float: return 1.275 if y <= 2.48 else 1.275 - (y - 2.48) * 0.1812
static func _vsec(q: float) -> Vector2:
	if q <= 3.17: return Vector2(vx(q), q)
	if q <= 3.27: var a := (q - 3.17) / 0.10 * PI * 0.5; return Vector2(1.085 + 0.065 * cos(a), 3.17 + 0.060 * sin(a))
	var x := 4.355 - q; return Vector2(x, 3.230 + 0.046 * (1.0 - x * x / 1.177))
static func vanl(p: Vector2) -> Vector3: var c := _vsec(p.y); return Vector3(c.x, c.y, -p.x)
static func vanr(p: Vector2) -> Vector3: var c := _vsec(p.y); return Vector3(-c.x, c.y, p.x)
static func _s(sd: float, P: Array, r := 0.0, off := 0.0) -> PackedVector2Array:      # (z, y) → оси листа борта
	var Q := rpoly(P, r) if r > 0.0 else PackedVector2Array(P); if off != 0.0: Q = Geometry2D.offset_polygon(ccw(Q), off, Geometry2D.JOIN_MITER)[0]
	var R := PackedVector2Array(); for q in Q: R.append(Vector2(-sd * q.x, q.y))
	return R
static func _x(sd: float, x: float) -> Transform3D: return sheet(Vector3(sd * x, 0, 0), Vector3(0, 0, -sd), Vector3.UP)
func van(sd: float, m: String, P: PackedVector2Array, H: Array, th: float, back := "", off := 0.0) -> void: skin(m, vanl if sd > 0.0 else vanr, P, H, [-4.1, -2.7, -1.35, 0.0, 1.35, 2.7, 4.1], VV, th, back, off)
func vgas(sd: float, P: PackedVector2Array, r: float, off := 0.0, m := "rubber") -> void: tb(m, on(vanl if sd > 0.0 else vanr, cut(P, [0.0], VV), off), r, 8, false)
static func _rect(z0: float, y0: float, z1: float, y1: float) -> Array: return [Vector2(z0, y0), Vector2(z1, y0), Vector2(z1, y1), Vector2(z0, y1)]
## Крыло: s вдоль арки 0…6, t поперёк: 0 — у кабины, 1 — ребро, 2 — кромка проёма, 2,5 — отбортовка
const AA := [[2.600, 2.95, 3.10, 3.25, 3.38, 3.48, 3.555], [1.640, 1.640, 1.618, 1.558, 1.468, 1.378, 1.262]]
const AM := [[2.568, 2.95, 3.08, 3.22, 3.32, 3.39, 3.43], [1.507, 1.507, 1.490, 1.430, 1.362, 1.302, 1.262]]
const AL := [[2.568, 2.98, 3.08, 3.18, 3.25, 3.30, 3.335], [1.357, 1.357, 1.350, 1.325, 1.300, 1.280, 1.262]]
static func _ln(Q: Array, s: float) -> Vector2: var T := [0.0, 1.0, 2.0, 3.0, 4.0, 5.0, 6.0]; return Vector2(pchip(T, Q[0], s), pchip(T, Q[1], s))
static func _arch(s: float, t: float) -> Vector3:
	if t <= 1.0: var a := _ln(AA, s).lerp(_ln(AM, s), t); return Vector3(pchip([0.0, 0.25, 0.65, 1.0], [1.140, 1.196, 1.230, 1.238], t), a.y + 0.022 * sin(PI * t), a.x)
	if t <= 2.0: var a := _ln(AM, s).lerp(_ln(AL, s), t - 1.0); return Vector3(1.238, a.y, a.x)
	var c := _ln(AL, s); return Vector3(1.238 - (t - 2.0) * 0.14, c.y - 0.004, c.x)
static func archl(p: Vector2) -> Vector3: return _arch(p.x, p.y)
static func archr(p: Vector2) -> Vector3: return _arch(-p.x, p.y) * Vector3(-1, 1, 1)

static func build(a: AuxVehicle) -> void:
	var t0 := Time.get_ticks_msec(); var m := Kamaz.new(); m.v = a; m.mats(Color(0.86, 0.865, 0.86), Color(0.034, 0.035, 0.038))
	m.US = lin(-20.0, -17.0, 1.5) + lin(-17.0, -16.0, 0.25).slice(1) + lin(-16.0, -9.0, 1.4).slice(1) + lin(-9.0, -6.0, 0.375).slice(1) + lin(-6.0, 6.0, 0.6).slice(1) + lin(6.0, 9.0, 0.375).slice(1) + lin(9.0, 16.0, 1.4).slice(1) + lin(16.0, 17.0, 0.25).slice(1) + lin(17.0, 20.0, 1.5).slice(1)
	m.UB = lin(-9.0, -6.0, 0.3) + lin(-6.0, 6.0, 0.6).slice(1) + lin(6.0, 9.0, 0.3).slice(1)
	m.M["blue"] = paint(Color(0.030, 0.215, 0.62)); m.M["plast"] = plain(Color(0.030, 0.031, 0.034), 0.58, 0.0, 0.4); m.M["head"] = plain(Color(0.36, 0.365, 0.37), 0.92, 0.0, 0.2); m.M["trim"] = plain(Color(0.075, 0.078, 0.086), 0.62, 0.0, 0.4); m.M["dash"] = plain(Color(0.090, 0.094, 0.102), 0.66, 0.0, 0.4)
	m.M["mat"] = plain(Color(0.050, 0.051, 0.054), 0.82); m.M["cloth"] = plain(Color(0.040, 0.041, 0.045), 0.95, 0.0, 0.2); m.M["bunk"] = plain(Color(0.022, 0.022, 0.024), 0.55, 0.0, 0.4); m.M["vline"] = plain(Color(0.60, 0.60, 0.58), 0.55, 0.0, 0.35); m.M["lino"] = plain(Color(0.145, 0.150, 0.155), 0.62)
	m.M["vseat"] = plain(Color(0.030, 0.052, 0.120), 0.93, 0.0, 0.2); m.M["vback"] = plain(Color(0.10, 0.105, 0.115), 0.55); m.M["curt"] = plain(Color(0.36, 0.44, 0.55), 0.95, 0.0, 0.2); m.M["rail"] = plain(Color(0.72, 0.50, 0.04), 0.45); m.M["alu"] = plain(Color(0.60, 0.61, 0.62), 0.36, 0.85)
	m.M["rlens"] = plain(Color(0.42, 0.02, 0.015), 0.16); m.M["olens"] = plain(Color(0.80, 0.27, 0.02), 0.18); m.M["wlens"] = plain(Color(0.80, 0.81, 0.80), 0.12); (m.M["curt"] as StandardMaterial3D).cull_mode = BaseMaterial3D.CULL_DISABLED
	var ins := plain(Color.WHITE, 0.95, 0.0, 0.2); ins.albedo_texture = load("res://assets/models/uazn/insert.png"); ins.uv1_triplanar = true; ins.uv1_scale = Vector3.ONE * 9.0; m.M["insert"] = ins
	m.B = m._node("body", a, Vector3.ZERO)
	m._shell(); m._roof(); m._front(); m._bumper(); m._fender(); m._behind(); m._flush(m.B, "kamaz_cab")
	for sd: float in [-1.0, 1.0]: m._door(sd)
	m._frame(); m._under(); m._flush(m.B, "kamaz_frame"); m._van(); m._flush(m.B, "kamaz_van")
	m._vdoor("door", 1.483, 0.723, 0.880, [1.375, 0.862]); m._vdoor("door_rear", -3.067, -3.817, 1.402, [-3.190, -3.700])
	m._salon(); m._flush(m.B, "kamaz_salon").visibility_range_end = 60.0; m._cabin(); m._dash(); m._controls(); m._flush(m.B, "kamaz_cabin").visibility_range_end = 60.0; m._signs()
	m._wheel(); var w0 := m.k.build(null); m.k = Kit.new()
	for z: float in [ZF, Z1, Z2]:
		for x: float in [-1.0, 1.0]:
			var n := m._node("wheel_%s_%s" % [x, z], a, Vector3(x * WX, WY, z)); var mi: MeshInstance3D = w0.duplicate(); mi.name = "kamaz_wheel"; n.add_child(mi); if x < 0.0: n.rotation.y = PI
			a.wheel_nodes.append([n, WY, false, n.rotation.y, 0.0, 4.35])
	var sp: MeshInstance3D = w0.duplicate(); sp.name = "kamaz_spare"; sp.position = Vector3(0, 1.86, -4.295); sp.rotation = Vector3(0, PI * 0.5, 0); m.B.add_child(sp)
	w0.free(); a.wheelbase = 4.35
	a.seat_data = {"bus": true, "hip": Vector3(EYE.x, 1.895, 3.05), "wheel": HUB, "wheel_up": Vector3(0, -AX.z, AX.y), "wheel_r": 0.235, "floor": FL + 0.02, "pedal_z": 3.72}
	var eye := Marker3D.new(); eye.name = "Eye"; eye.position = EYE; eye.rotation.y = PI; m.B.add_child(eye); print("КАМАЗ собран за ", Time.get_ticks_msec() - t0, " мс")

# ---------- кабина снаружи ----------
func _shell() -> void:
	var P := PackedVector2Array(); for sd: float in [1.0, -1.0]:
		var h: Array = [Vector2(0, 1.262), Vector2(9.0, 1.262)]
		for q: Vector2 in [Vector2(3.55, 1.262), Vector2(3.46, 1.362), Vector2(3.36, 1.452), Vector2(3.24, 1.540), Vector2(3.09, 1.600), Vector2(2.94, 1.617), Vector2(2.458, 1.617), Vector2(2.322, 1.977)]: h.append(Vector2(_cz(hull, q.x, q.y), q.y))
		h.append_array([Vector2(16.0, 1.985), Vector2(20.0, 1.985), Vector2(20.0, 2.79)])
		if sd > 0.0: P.append_array(PackedVector2Array(h))
		else:
			h.reverse(); for q: Vector2 in h.slice(0, h.size() - 1): P.append(Vector2(-q.x, q.y))
	var H: Array = []; var W := face([Vector2(-0.985, 2.722), Vector2(-1.022, 2.190), Vector2(-0.985, 2.158), Vector2(-0.50, 2.148), Vector2(0, 2.145), Vector2(0.50, 2.148), Vector2(0.985, 2.158), Vector2(1.022, 2.190), Vector2(0.985, 2.722), Vector2(0.50, 2.742), Vector2(0, 2.747), Vector2(-0.50, 2.742)], 0.045); H.append(W)
	for sd: float in [-1.0, 1.0]:
		H.append(side(sd, DOOR, 0.020, 0.005)); var o := face([Vector2(sd * 0.27, 2.36), Vector2(sd * 0.71, 2.36), Vector2(sd * 0.71, 2.65), Vector2(sd * 0.27, 2.65)], 0.07, Callable(), true); H.append(o); body("glass", o, [], 0.005, "", -0.012); gasket(o, 0.012)
	for q: Array in SLOT: H.append(face([Vector2(-q[0], q[1]), Vector2(q[0], q[1]), Vector2(q[0], q[2]), Vector2(-q[0], q[2])], 0.012))
	body("body", P, H, 0.030, "head"); body("glass", W, [], 0.006, "", -0.010); gasket(W, 0.017, 0.002)
	# нижняя скошенная часть спальника, проём под полом
	var y0 := 1.617; quad("body", [Vector3(-1.146, 1.985, ZB + 0.03), Vector3(1.146, 1.985, ZB + 0.03), Vector3(1.146, y0, 2.458), Vector3(-1.146, y0, 2.458)]); rbx("dark", Vector3(2.24, 0.03, 1.50), Vector3(0, y0 - 0.01, 3.20), 0.008)
	for sd: float in [-1.0, 1.0]:
		# панель спальника: шов, заглушка окна, лючок инструмента с петлями
		tb("trim", on(hull, PackedVector2Array([Vector2(_cz(hull, 2.775, 2.75) * sd, 2.75), Vector2(_cz(hull, 2.745, 2.30) * sd, 2.30), Vector2(_cz(hull, 2.735, 1.62) * sd, 1.62)]), -0.001, false), 0.0035, 6); var r := side(sd, RWIN, 0.045); gasket(r, 0.007, 0.001, "body"); gasket(side(sd, RWIN, 0.03, -0.022), 0.005, 0.0005, "body")
		tb("trim", on(hull, PackedVector2Array([Vector2(_cz(hull, 2.735, 2.02) * sd, 2.02), Vector2(_cz(hull, 2.30, 2.02) * sd, 2.02)]), -0.001, false), 0.0032, 6)
		for z: float in [2.40, 2.62]: var p := at_side(sd, z, 2.012, 0.004); rbx("body", Vector3(0.010, 0.028, 0.055), p, 0.003); cyl("body", p + Vector3(sd * 0.004, 0.006, -0.030), p + Vector3(sd * 0.004, 0.006, 0.030), 0.006, 10)
		cyl("steel", at_side(sd, 2.62, 1.66, 0.0), at_side(sd, 2.62, 1.66, 0.006), 0.009, 12)
const SLOT := [[0.655, 1.512, 1.586], [0.655, 1.374, 1.448]]
func _roof() -> void:
	skin("body", dome, PackedVector2Array([Vector2(-20, 0), Vector2(20, 0), Vector2(20, 1), Vector2(-20, 1)]), [], US, [0.0, 0.006, 0.014, 0.022, 0.035, 0.06, 0.09, 0.13, 0.19, 0.26, 0.38, 0.50, 0.75, 1.0], 0.026, "head")
	var R: Array = []; for q in cut(PackedVector2Array([Vector2(-20, 0.0), Vector2(20, 0.0)]), US, [2.0]): R.append(dome(q) - Vector3(0, 0.004, 0))
	R = R.slice(0, int(R.size() * 0.5) + 1); tb("trim", R, 0.007, 8, false)
	# люк, три фонаря «автопоезд», антенна, рёбра крыши
	rbx("body", Vector3(0.60, 0.030, 0.58), Vector3(0, 3.020, 3.21), 0.012, Vector3(0.02, 0, 0)); rbx("body", Vector3(0.52, 0.026, 0.50), Vector3(0, 3.042, 3.21), 0.012, Vector3(0.02, 0, 0)); tb("rubber", bend([Vector3(-0.305, 3.008, 3.50), Vector3(0.305, 3.008, 3.50), Vector3(0.305, 3.018, 2.92), Vector3(-0.305, 3.018, 2.92), Vector3(-0.305, 3.008, 3.50)], 0.03), 0.006, 6)
	for x: float in [-0.24, 0.0, 0.24]: turn("black", Vector3(x, 2.968, 3.615), Vector3(x, 3.018, 3.622), [Vector2(0.058, 0.0), Vector2(0.056, 0.018), Vector2(0.048, 0.022)], 20); turn("olens", Vector3(x, 2.985, 3.617), Vector3(x, 3.035, 3.624), [Vector2(0.047, 0.0), Vector2(0.043, 0.022), Vector2(0.026, 0.040), Vector2(0.0, 0.045)], 20)
	for x: float in [-0.62, 0.62]: tb("body", [Vector3(x, 2.975, 2.40), Vector3(x, 2.982, 2.9), Vector3(x, 2.962, 3.40)], 0.013, 10)
	tb("black", [Vector3(-0.90, 2.90, 3.45), Vector3(-0.90, 3.75, 3.25)], 0.0026, 5); cyl("black", Vector3(-0.90, 2.88, 3.455), Vector3(-0.90, 2.96, 3.436), 0.009, 8)

func _front() -> void:
	# шов подъёмной панели, решётка: сетка за прорезями, рамка, знак
	var S := PackedVector2Array(); for i in 33: var x := lerpf(-1.02, 1.02, i / 32.0); S.append(Vector2(_cx(hull, absf(x), 2.048) * (1.0 if x >= 0.0 else -1.0), 2.048 - 0.012 * pow(absf(x), 4.0)))
	tb("trim", on(hull, S, -0.002, false), 0.0048, 8)
	for q: Array in SLOT:
		var R := face([Vector2(-q[0] - 0.02, q[1] - 0.02), Vector2(q[0] + 0.02, q[1] - 0.02), Vector2(q[0] + 0.02, q[2] + 0.02), Vector2(-q[0] - 0.02, q[2] + 0.02)], 0.01); body("black", R, [], 0.004, "", -0.034); gasket(face([Vector2(-q[0], q[1]), Vector2(q[0], q[1]), Vector2(q[0], q[2]), Vector2(-q[0], q[2])], 0.012), 0.005, 0.001, "body")
		for i in 56: var x := lerpf(-q[0] + 0.012, q[0] - 0.012, i / 55.0); var a := at_face(x, q[1] + 0.002, -0.026); var b := at_face(x, q[2] - 0.002, -0.026); bar("core", a, b, 0.0035, 0.006)
		for j in 4:
			var y: float = lerpf(q[1], q[2], (j + 0.5) / 4.0); var L: Array = []; for i in 13: var x := lerpf(-q[0], q[0], i / 12.0); L.append(at_face(x, y, -0.024))
			tb("core", L, 0.0022, 5, false)
		for x: float in [-0.225, 0.225]: rbx("body", Vector3(0.016, q[2] - q[1], 0.02), at_face(x, (q[1] + q[2]) * 0.5, -0.012), 0.004)
	gasket(face([Vector2(-0.72, 1.336), Vector2(0.72, 1.336), Vector2(0.72, 1.624), Vector2(-0.72, 1.624)], 0.03), 0.010, -0.002, "body")
	var e := at_face(0.001, 1.480, 0.010); rbx("body", Vector3(0.095, 0.155, 0.020), e, 0.010); rbx("chrome", Vector3(0.078, 0.122, 0.012), e + Vector3(0, 0, 0.010), 0.006); rbx("black", Vector3(0.058, 0.102, 0.004), e + Vector3(0, 0, 0.016), 0.003)
	for sd: float in [-1.0, 1.0]:
		# угловой обтекатель с фонарём
		var P := PackedVector2Array(); for q: Vector2 in [Vector2(0.845, 1.276), Vector2(0.875, 1.660)]: P.append(Vector2(_cx(hull, q.x, q.y) * sd, q.y))
		P = PackedVector2Array([P[0], P[0].lerp(P[1], 0.5), P[1], Vector2(7.5 * sd, 1.660), Vector2(8.92 * sd, 1.655), Vector2(8.92 * sd, 1.45), Vector2(8.92 * sd, 1.276), Vector2(7.5 * sd, 1.276)]); body("body", P, [], 0.030, "", 0.030)
		var F1 := PackedVector2Array([Vector2(6.10 * sd, 1.375), Vector2(7.35 * sd, 1.375), Vector2(7.35 * sd, 1.600), Vector2(6.35 * sd, 1.600)]); body("black", F1, [], 0.006, "", 0.033); gasket(F1, 0.006, 0.032, "body"); body("olens", PackedVector2Array([Vector2(6.35 * sd, 1.40), Vector2(7.15 * sd, 1.40), Vector2(7.15 * sd, 1.575), Vector2(6.50 * sd, 1.575)]), [], 0.004, "", 0.038)
		# поручень на передней панели
		tb("black", bend([at_face(sd * 0.93, 1.98, 0.0), at_face(sd * 0.93, 1.98, 0.045), at_face(sd * 0.93, 1.80, 0.045), at_face(sd * 0.93, 1.80, 0.0)], 0.03), 0.009, 8)
	# три щётки
	for i in 3:
		var x: float = [-0.62, 0.02, 0.62][i]; var a := at_face(x + 0.30, 2.088, 0.012); var b := at_face(x - 0.02, 2.225, 0.030); cyl("black", a - Vector3(0, 0.012, 0.015), a + Vector3(0, 0.014, 0.016), 0.015, 12); tb("black", [a + Vector3(0, 0.010, 0.012), a.lerp(b, 0.4) + Vector3(0, 0.0, 0.020), b], 0.0060, 6)
		var L: Array = []; for j in 5: L.append(at_face(x + 0.25 - j * 0.135, 2.185 + j * 0.020, 0.010))
		tb("black", L, 0.0060, 6); tb("black", [at_face(x + 0.12, 2.205, 0.022), b, at_face(x - 0.16, 2.247, 0.022)], 0.0045, 6)
	# чёрная щель между панелью и бампером
	rbx("black", Vector3(1.60, 0.14, 0.03), Vector3(0, 1.235, 4.115), 0.006); for y: float in [1.232, 1.252]: rbx("plast", Vector3(1.24, 0.010, 0.05), Vector3(0, y, 4.150), 0.003)
	# зеркало переднего обзора справа вверху
	tb("black", bend([Vector3(-0.90, 2.74, 3.80), Vector3(-0.92, 2.80, 4.02), Vector3(-0.90, 2.72, 4.24)], 0.08), 0.010, 8); mir(Vector3(-0.90, 2.64, 4.26), EYE, 0.27, 0.17, 0.05, Vector3(0.10, -1.0, -0.12))

func _bumper() -> void:
	var P := PackedVector2Array([Vector2(-9, 0.697), Vector2(-7.5, 0.705), Vector2(-6, 0.735), Vector2(-3, 0.750), Vector2(0, 0.752), Vector2(3, 0.750), Vector2(6, 0.735), Vector2(7.5, 0.705), Vector2(9, 0.697), Vector2(9, 1.225), Vector2(-9, 1.225)]); var H: Array = []
	var O := face([Vector2(-0.475, 1.118), Vector2(-0.415, 0.985), Vector2(0.415, 0.985), Vector2(0.475, 1.118)], 0.022, bmp); H.append(O); var V := [0.69, 0.70, 0.715, 0.75, 0.85, 0.95, 1.10, 1.18, 1.195, 1.21, 1.225]
	skin("black", bmp, O, [], UB, V, 0.004, "", -0.050); for j in 5: var y := 1.000 + j * 0.026; rbx("core", Vector3(0.90, 0.006, 0.02), Vector3(0, y, 4.205), 0.002)
	for sd: float in [-1.0, 1.0]:
		var L := face([Vector2(sd * 0.705, 1.140), Vector2(sd * 1.120, 1.140), Vector2(sd * 1.120, 0.965), Vector2(sd * 0.725, 0.985)], 0.028, bmp); H.append(L); tb("trim", on(bmp, cut(L, UB, V), -0.001), 0.005, 8, false); skin("glass", bmp, L, [], UB, V, 0.003, "", -0.006); skin("chrome", bmp, L, [], UB, V, 0.004, "", -0.062)
		for q: Array in [[0.795, 0.052], [0.920, 0.056]]:      # дальний и ближний свет
			var c := bmp(Vector2(_cx(bmp, q[0], 1.055) * sd, 1.055)) - Vector3(0, 0, 0.018); turn("black", c - Vector3(0, 0, 0.045), c, [Vector2(q[1] + 0.006, 0.0), Vector2(q[1] + 0.006, 0.040), Vector2(q[1], 0.044), Vector2(q[1] - 0.004, 0.030)], 28); turn("chrome", c - Vector3(0, 0, 0.045), c, [Vector2(q[1] - 0.003, 0.040), Vector2(q[1] * 0.70, 0.012), Vector2(0.018, 0.004), Vector2(0.0, 0.004)], 28); turn("lens", c - Vector3(0, 0, 0.04), c, [Vector2(0.024, 0.0), Vector2(0.022, 0.012), Vector2(0.012, 0.020), Vector2(0.0, 0.022)], 18)
		var t := bmp(Vector2(_cx(bmp, 1.030, 1.055) * sd, 1.055)) - Vector3(sd * 0.010, 0, 0.022); rbx("olens", Vector3(0.050, 0.100, 0.020), t, 0.006, Vector3(0, sd * 0.45, 0))
		# нижний карман, петля-подножка, буксирная вилка
		var K := face([Vector2(sd * 0.72, 0.880), Vector2(sd * 0.95, 0.880), Vector2(sd * 0.95, 0.800), Vector2(sd * 0.72, 0.800)], 0.015, bmp); tb("body", on(bmp, cut(K, UB, V), 0.001), 0.006, 8, false)
		tb("black", bend([Vector3(sd * 0.56, 0.78, 4.13), Vector3(sd * 0.56, 0.575, 4.13), Vector3(sd * 0.76, 0.575, 4.13), Vector3(sd * 0.76, 0.78, 4.13)], 0.05), 0.011, 8); rbx("dark", Vector3(0.09, 0.09, 0.14), Vector3(sd * 0.40, 1.045, 4.20), 0.015); cyl("steel", Vector3(sd * 0.40, 0.985, 4.245), Vector3(sd * 0.40, 1.110, 4.245), 0.016, 12)
	skin("body", bmp, P, H, UB, V, 0.012, "black"); var N := face([Vector2(-0.30, 0.955), Vector2(-0.30, 0.820), Vector2(0.30, 0.820), Vector2(0.30, 0.955)], 0.012, bmp); tb("body", on(bmp, cut(N, UB, V), 0.0), 0.005, 8, false)

func _fender() -> void:
	for sd: float in [-1.0, 1.0]:
		var f := archl if sd > 0.0 else archr; skin("body", f, PackedVector2Array([Vector2(0, 0), Vector2(6.0 * sd, 0), Vector2(6.0 * sd, 2.5), Vector2(0, 2.5)]), [], lin(0.0, 6.0, 0.33) if sd > 0.0 else lin(-6.0, 0.0, 0.33), [0.0, 0.12, 0.25, 0.42, 0.65, 0.85, 1.0, 1.5, 2.0, 2.12, 2.5], 0.008, "black")
		pan("body", sheet(Vector3(0, 0, 2.570), Vector3.LEFT, Vector3.UP), PackedVector2Array([Vector2(-sd * 1.236, 1.357), Vector2(-sd * 1.236, 1.505), Vector2(-sd * 1.195, 1.590), Vector2(-sd * 1.05, 1.630), Vector2(-sd * 1.05, 1.357)]), [], 0.008); rbx("olens", Vector3(0.014, 0.066, 0.150), Vector3(sd * 1.242, 1.432, 2.885), 0.005); rbx("body", Vector3(0.010, 0.080, 0.310), Vector3(sd * 1.239, 1.432, 2.812), 0.004)
		# ступени: ниша с двумя рифлёными площадками
		var X := _x(sd, 1.236); var N: Array = [Vector2(3.978, 1.262), Vector2(3.978, 0.697), Vector2(3.555, 0.667), Vector2(3.532, 0.80), Vector2(3.480, 1.00), Vector2(3.415, 1.155), Vector2(3.335, 1.262)]; var h: Array = [Vector2(3.948, 1.235), Vector2(3.948, 0.722), Vector2(3.605, 0.705), Vector2(3.580, 0.86), Vector2(3.530, 1.06), Vector2(3.468, 1.200), Vector2(3.445, 1.235)]
		var hp := _s(sd, h, 0.03); pan("body", X, _s(sd, N), [hp], 0.012); var bk := 1.075; pan("body", _x(sd, bk), _s(sd, h, 0.03, 0.02), [], 0.006)
		for i in hp.size():
			var a := hp[i]; var b := hp[(i + 1) % hp.size()]; var za := -sd * a.x; var zb := -sd * b.x
			quad("body", [Vector3(sd * 1.226, a.y, za), Vector3(sd * 1.226, b.y, zb), Vector3(sd * bk, b.y, zb), Vector3(sd * bk, a.y, za)] if sd < 0.0 else [Vector3(sd * bk, a.y, za), Vector3(sd * bk, b.y, zb), Vector3(sd * 1.226, b.y, zb), Vector3(sd * 1.226, a.y, za)])
		for q: Array in [[1.108, 3.610, 3.920], [0.752, 3.625, 3.925]]:
			rbx("plast", Vector3(0.165, 0.034, q[2] - q[1]), Vector3(sd * 1.155, q[0], (q[1] + q[2]) * 0.5), 0.008); for i in 7: for j in 4: rbx("plast", Vector3(0.030, 0.010, 0.028), Vector3(sd * (1.095 + j * 0.040), q[0] + 0.020, q[1] + 0.022 + i * (q[2] - q[1] - 0.044) / 6.0), 0.003, Vector3(0, 0.78, 0))
		tb("black", bend([Vector3(sd * 1.15, 0.70, 3.62), Vector3(sd * 1.15, 0.47, 3.62), Vector3(sd * 1.15, 0.47, 3.86), Vector3(sd * 1.15, 0.70, 3.86)], 0.05), 0.012, 8)
		# чёрный подкрылок и задний щиток с брызговиком
		var A: Array = []; for i in 15: var t := deg_to_rad(8.0 + i * 11.2); A.append(Vector2(ZF + cos(t) * 0.735, WY + sin(t) * 0.725))
		strip("plast", A, sd * 0.80, sd * 1.170, 0.010); var G: Array = [Vector2(2.572, 1.385), Vector2(2.480, 1.330), Vector2(2.370, 1.215), Vector2(2.275, 1.070), Vector2(2.205, 0.900)]; strip("plast", G, sd * 0.80, sd * 1.236, 0.012); pan("rubber", sheet(Vector3(0, 0, 2.195), Vector3.LEFT, Vector3.UP), rrect(minf(-sd * 0.80, -sd * 1.236), 0.42, maxf(-sd * 0.80, -sd * 1.236), 0.93, 0.02), [], 0.010)

## За кабиной слева: воздухозаборник и воздушный фильтр; крепления кабины
func _behind() -> void:
	rbx("plast", Vector3(0.36, 1.02, 0.17), Vector3(0.80, 2.345, 2.155), 0.030); rbx("plast", Vector3(0.40, 0.17, 0.21), Vector3(0.80, 2.905, 2.150), 0.045); for i in 6: rbx("black", Vector3(0.34, 0.008, 0.012), Vector3(0.80, 2.850 + i * 0.020, 2.040), 0.002)
	tb("rubber", bend([Vector3(0.80, 1.86, 2.13), Vector3(0.80, 1.70, 2.10), Vector3(0.80, 1.58, 2.10)], 0.05), 0.085, 18); turn("dark", Vector3(0.52, 1.527, 2.100), Vector3(1.14, 1.527, 2.100), [Vector2(0.0, 0.0), Vector2(0.145, 0.0), Vector2(0.172, 0.020), Vector2(0.176, 0.040), Vector2(0.176, 0.47), Vector2(0.186, 0.475), Vector2(0.186, 0.505), Vector2(0.176, 0.510), Vector2(0.172, 0.600), Vector2(0.150, 0.620), Vector2(0.105, 0.612), Vector2(0.095, 0.600), Vector2(0.0, 0.600)], 36)
	for x: float in [0.66, 0.92]: turn("steel", Vector3(x, 1.527, 2.100), Vector3(x + 0.025, 1.527, 2.100), [Vector2(0.177, 0.0), Vector2(0.180, 0.002), Vector2(0.180, 0.023), Vector2(0.177, 0.025)], 36)
	tb("steel", bend([Vector3(0.52, 1.527, 2.10), Vector3(0.30, 1.50, 2.12), Vector3(0.18, 1.42, 2.55)], 0.10), 0.055, 14); rbx("dark", Vector3(1.10, 0.09, 0.09), Vector3(0, 1.32, 2.10), 0.012); for sd: float in [-1.0, 1.0]: rbx("dark", Vector3(0.08, 0.42, 0.10), Vector3(sd * 0.41, 1.36, 2.10), 0.012); rbx("rubber", Vector3(0.10, 0.10, 0.10), Vector3(sd * 0.41, 1.590, 2.36), 0.02)
	for i in 5: tb("hose", bend([Vector3(-0.30 - i * 0.05, 1.25, 1.85), Vector3(-0.30 - i * 0.05, 1.55 + i * 0.02, 1.95), Vector3(-0.26 - i * 0.05, 1.62, 2.40)], 0.12), 0.012, 8)

func _door(sd: float) -> void:
	var h := Vector3(sd * 1.120, 0, 3.985); var n := _node("door_fl" if sd > 0.0 else "door_fr", B, h); F = Transform3D(Basis.IDENTITY, -h); var w := side(sd, WIN, 0.035)
	body("body", side(sd, DOOR, 0.020), [w], 0.030, "body"); body("glass", w, [], 0.005, "", -0.013); gasket(w, 0.012); tb("rubber", [at_side(sd, 3.558, 2.190, -0.010), at_side(sd, 3.558, 2.674, -0.010)], 0.011, 6); gasket(side(sd, DOOR, 0.020, -0.012), 0.009, -0.036); gasket(side(sd, DOOR, 0.020, 0.0026), 0.0035, -0.0055)
	gasket(side(sd, [Vector2(3.005, 2.140), Vector2(3.018, 2.708), Vector2(3.725, 2.708), Vector2(3.932, 2.140)], 0.04), 0.0055, -0.0005, "body"); var L := PackedVector2Array(); for i in 9: var z := lerpf(2.965, 3.965, i / 8.0); L.append(Vector2(_cz(hull, z, 1.677) * sd, 1.677))
	tb("body", on(hull, L, -0.001, false), 0.0045, 8); body("blue", side(sd, [Vector2(2.962, 1.684), Vector2(3.978, 1.684), Vector2(3.981, 1.930), Vector2(2.961, 1.930)]), [], 0.001, "", 0.0022)
	# ручка в чаше, шильдик, зеркала на раме двери
	var g := side(sd, [Vector2(2.985, 1.857), Vector2(3.010, 1.888), Vector2(3.120, 1.900), Vector2(3.165, 1.857), Vector2(3.120, 1.814), Vector2(3.010, 1.826)], 0.02); body("blue", g, [], 0.005, "", 0.004); var p := at_side(sd, 3.055, 1.857, 0.022); rbx("chrome", Vector3(0.016, 0.026, 0.130), p, 0.007); cyl("chrome", p + Vector3(-sd * 0.02, 0, -0.055), p + Vector3(sd * 0.006, 0, -0.055), 0.017, 16)
	rbx("plast", Vector3(0.010, 0.046, 0.225), at_side(sd, 3.665, 1.980, 0.004), 0.004)
	var q0 := at_side(sd, 3.62, 2.712, 0.0); var X1 := sd * 1.345; tb("black", bend([q0, q0 + Vector3(sd * 0.12, 0.012, 0.10), Vector3(X1, 2.722, 3.90), Vector3(X1, 2.70, 3.985), Vector3(X1, 2.12, 3.985), Vector3(sd * 1.25, 2.03, 3.95), at_side(sd, 3.86, 2.000, 0.02)], 0.05), 0.0115, 10); rbx("plast", Vector3(0.05, 0.085, 0.12), at_side(sd, 3.850, 2.005, 0.020), 0.015); rbx("plast", Vector3(0.03, 0.030, 0.10), q0, 0.008)
	mir(Vector3(X1, 2.305, 3.955), EYE, 0.205, 0.385, 0.075, Vector3(sd * 0.03, -0.05, -1)); mir(Vector3(X1, 2.605, 3.955), EYE, 0.205, 0.180, 0.075, Vector3(sd * 0.10, -0.22, -1))
	_flush(n, "kamaz_door")
	# обивка: серый пластик, подлокотник, ручка, стеклоподъёмник
	body("trim", side(sd, [Vector2(3.945, 2.105), Vector2(3.950, 1.70), Vector2(3.940, 1.320), Vector2(3.600, 1.320), Vector2(3.50, 1.420), Vector2(3.40, 1.510), Vector2(3.26, 1.600), Vector2(3.10, 1.660), Vector2(2.985, 1.680), Vector2(2.990, 2.105)], 0.02), [], 0.010, "", -0.030)
	var i1 := Vector3(-sd, 0, 0); var a0 := at_side(sd, 3.42, 1.985, -0.060); rbx("trim", Vector3(0.055, 0.050, 0.40), a0, 0.016); rbx("black", Vector3(0.020, 0.050, 0.110), at_side(sd, 3.10, 1.900, -0.044), 0.006); rbx("bright", Vector3(0.012, 0.018, 0.075), at_side(sd, 3.10, 1.900, -0.058), 0.004)
	var c := at_side(sd, 3.42, 1.820, -0.042); turn("black", c, c + i1, [Vector2(0.030, 0.0), Vector2(0.026, 0.012), Vector2(0.0, 0.014)], 20); bar("black", c + i1 * 0.020, c + i1 * 0.026 + Vector3(0, -0.10, 0.04), 0.016, 0.018); cyl("black", c + i1 * 0.028 + Vector3(0, -0.10, 0.04), c + i1 * 0.066 + Vector3(0, -0.10, 0.04), 0.012, 12)
	tb("body", [at_side(sd, 3.02, 2.125, -0.036), at_side(sd, 3.92, 2.125, -0.036)], 0.012, 10); rbx("trim", Vector3(0.05, 0.13, 0.42), at_side(sd, 3.70, 1.475, -0.055), 0.015)
	F = Transform3D.IDENTITY; _flush(n, "kamaz_door_in").visibility_range_end = 60.0

# ---------- рама и ходовая ----------
func _frame() -> void:
	for sd: float in [-1.0, 1.0]:
		rbx("dark", Vector3(0.010, 0.270, 7.95), Vector3(sd * 0.428, 1.035, 0.10), 0.004); for y: float in [0.906, 1.164]: rbx("dark", Vector3(0.080, 0.010, 7.95), Vector3(sd * 0.392, y, 0.10), 0.003)
		for i in 23: for y: float in [0.96, 1.11]: cyl("dark", Vector3(sd * 0.432, y, 3.85 - i * 0.345), Vector3(sd * 0.444, y, 3.85 - i * 0.345), 0.013, 6)
		rbx("dark", Vector3(0.075, 0.150, 5.55), Vector3(sd * 0.395, 1.245, -1.16), 0.008)      # надрамник фургона
	for z: float in [3.95, 2.35, 1.30, 0.10, -1.45, -2.70, -3.80]: rbx("dark", Vector3(0.80, 0.19, 0.09), Vector3(0, 1.03, z), 0.01)
	for z: float in [1.45, 0.55, -0.35, -1.45, -2.55, -3.55]: rbx("dark", Vector3(2.40, 0.075, 0.07), Vector3(0, 1.275, z), 0.008)
	_axle(ZF, true); _axle(Z1); _axle(Z2)
	for sd: float in [-1.0, 1.0]:      # передние рессоры, амортизаторы
		for i in 8:
			var l := 0.72 - i * 0.07; var P: Array = []
			for q in 9: var t := q / 4.0 - 1.0; P.append(Vector3(sd * 0.41, 0.765 - i * 0.014 + 0.070 * t * t * (l / 0.72) * (l / 0.72), ZF + t * l))
			for q in 8: bar("dark", P[q], P[q + 1], 0.075, 0.013)
		for dz: float in [-0.09, 0.09]: tb("steel", bend([Vector3(sd * 0.365, 0.58, ZF + dz), Vector3(sd * 0.365, 0.80, ZF + dz), Vector3(sd * 0.455, 0.80, ZF + dz), Vector3(sd * 0.455, 0.58, ZF + dz)], 0.03), 0.010, 8)
		for q: float in [0.74, -0.76]: rbx("dark", Vector3(0.10, 0.16, 0.11), Vector3(sd * 0.41, 0.87, ZF + q), 0.02)
		cyl("dark", Vector3(sd * 0.55, 0.60, ZF - 0.14), Vector3(sd * 0.53, 0.88, ZF - 0.30), 0.034, 14); cyl("dark", Vector3(sd * 0.53, 0.84, ZF - 0.28), Vector3(sd * 0.52, 1.06, ZF - 0.40), 0.044, 14)
	var zb := (Z1 + Z2) * 0.5; cyl("dark", Vector3(-0.70, 0.76, zb), Vector3(0.70, 0.76, zb), 0.062, 20)
	for sd: float in [-1.0, 1.0]:
		for i in 9: rbx("dark", Vector3(0.090, 0.018, 1.40 - i * 0.12), Vector3(sd * 0.58, 0.845 + i * 0.0185, zb), 0.004)
		rbx("dark", Vector3(0.20, 0.14, 0.24), Vector3(sd * 0.58, 0.775, zb), 0.03); turn("dark", Vector3(sd * 0.66, 0.76, zb), Vector3(sd * 0.73, 0.76, zb), [Vector2(0.11, 0.0), Vector2(0.11, 0.04), Vector2(0.09, 0.07), Vector2(0.0, 0.07)], 22); rbx("dark", Vector3(0.10, 0.26, 0.34), Vector3(sd * 0.48, 0.90, zb), 0.03)
		for s: float in [-1.0, 1.0]: tb("dark", [Vector3(sd * 0.42, 0.66, zb + s * 0.10), Vector3(sd * 0.42, 0.44, zb + s * 0.58)], 0.030, 12); rbx("dark", Vector3(0.11, 0.055, 0.14), Vector3(sd * 0.58, 0.815, zb + s * 0.66), 0.015)
	for s: float in [-1.0, 1.0]: tb("dark", [Vector3(0, 0.98, zb + s * 0.06), Vector3(0, 0.82, zb + s * 0.58)], 0.032, 12)
	# задний буфер, фаркоп, держатель запасного колеса из гнутых труб
	rbx("dark", Vector3(1.06, 0.16, 0.08), Vector3(0, 1.03, -3.92), 0.012); rbx("steel", Vector3(0.16, 0.16, 0.05), Vector3(0, 1.03, -3.985), 0.02); tb("steel", bend([Vector3(-0.04, 1.03, -4.00), Vector3(-0.04, 1.03, -4.14), Vector3(0.04, 1.03, -4.14), Vector3(0.04, 1.03, -4.00)], 0.04), 0.018, 10)
	for sd: float in [-1.0, 1.0]: tb("body", bend([Vector3(sd * 0.165, 1.21, -3.95), Vector3(sd * 0.165, 1.21, -4.20), Vector3(sd * 0.165, 1.40, -4.535), Vector3(sd * 0.165, 1.98, -4.535)], 0.14), 0.024, 12)
	rbx("body", Vector3(0.38, 0.20, 0.030), Vector3(0, 1.88, -4.520), 0.008); turn("steel", Vector3(0, 1.86, -4.535), Vector3(0, 1.86, -4.565), [Vector2(0.040, 0.0), Vector2(0.040, 0.012), Vector2(0.020, 0.014), Vector2(0.020, 0.030), Vector2(0.0, 0.030)], 6); for y: float in [1.45, 1.70]: rbx("body", Vector3(0.33, 0.035, 0.020), Vector3(0, y, -4.533 if y > 1.5 else -4.510), 0.005)

func _axle(z: float, front := false) -> void:
	turn("dark", Vector3(-0.82, WY, z), Vector3(0.82, WY, z), [Vector2(0.0, 0.0), Vector2(0.15, 0.0), Vector2(0.15, 0.05), Vector2(0.085, 0.08), Vector2(0.080, 0.52), Vector2(0.10, 0.60), Vector2(0.185, 0.70), Vector2(0.205, 0.82), Vector2(0.185, 0.94), Vector2(0.10, 1.04), Vector2(0.080, 1.12), Vector2(0.085, 1.56), Vector2(0.15, 1.59), Vector2(0.15, 1.64), Vector2(0.0, 1.64)], 24)
	var s := -1.0 if front else 1.0; turn("dark", Vector3(0, WY + 0.02, z + s * 0.12), Vector3(0, WY + 0.02, z + s * 0.44), [Vector2(0.17, 0.0), Vector2(0.155, 0.10), Vector2(0.10, 0.18), Vector2(0.085, 0.28), Vector2(0.06, 0.32), Vector2(0.0, 0.32)], 20); turn("dark", Vector3(0, WY, z - s * 0.16), Vector3(0, WY, z - s * 0.24), [Vector2(0.19, 0.0), Vector2(0.17, 0.04), Vector2(0.10, 0.075), Vector2(0.0, 0.08)], 20)
	for sd: float in [-1.0, 1.0]:
		turn("dark", Vector3(sd * 0.70, WY, z), Vector3(sd * 0.82, WY, z), [Vector2(0.21, 0.0), Vector2(0.21, 0.10), Vector2(0.19, 0.12), Vector2(0.0, 0.12)], 28)
		if front: var b := SphereMesh.new(); b.radius = 0.155; b.height = 0.31; b.radial_segments = 24; b.rings = 12; add("dark", b.get_mesh_arrays(), Transform3D(Basis.IDENTITY, Vector3(sd * 0.66, WY, z)))
	if front: tb("steel", [Vector3(-0.62, WY - 0.03, z - 0.24), Vector3(0.62, WY - 0.03, z - 0.24)], 0.026, 12); tb("steel", [Vector3(0.62, WY + 0.10, z + 0.16), Vector3(0.48, 0.86, z + 0.66)], 0.022, 10)

func _under() -> void:
	# двигатель, КПП, раздаточная коробка, карданные валы
	rbx("dark", Vector3(0.70, 0.52, 1.15), Vector3(0, 1.28, 3.20), 0.08); rbx("dark", Vector3(0.44, 0.20, 0.90), Vector3(0, 0.93, 3.20), 0.05); turn("dark", Vector3(0, 1.16, 2.62), Vector3(0, 1.10, 1.45), [Vector2(0.0, 0.0), Vector2(0.27, 0.0), Vector2(0.26, 0.24), Vector2(0.18, 0.34), Vector2(0.18, 0.86), Vector2(0.09, 0.92), Vector2(0.09, 1.10), Vector2(0.0, 1.10)], 20); rbx("core", Vector3(0.78, 0.62, 0.07), Vector3(0, 1.36, 3.93), 0.01)
	rbx("dark", Vector3(0.44, 0.50, 0.36), Vector3(0, 0.86, 0.72), 0.06)
	for q: Array in [[Vector3(0, 0.80, 0.90), Vector3(0, WY + 0.03, ZF - 0.46)], [Vector3(0, 1.08, 1.42), Vector3(0, 1.02, 0.90)], [Vector3(0, 0.78, 0.54), Vector3(0, WY + 0.03, Z1 + 0.46)], [Vector3(0, WY + 0.05, Z1 - 0.18), Vector3(0, WY + 0.03, Z2 + 0.46)]]:
		tb("dark", q, 0.042, 14); for e: Vector3 in q: cyl("dark", e - Vector3(0, 0, 0.03), e + Vector3(0, 0, 0.03), 0.075, 16)
	# слева: ящик АКБ, бак на хомутах, ресиверы; справа: второй бак, глушитель, ресиверы
	rbx("plast", Vector3(0.60, 0.40, 0.62), Vector3(0.86, 0.955, 1.62), 0.05); rbx("plast", Vector3(0.62, 0.03, 0.64), Vector3(0.86, 1.150, 1.62), 0.012); for z: float in [1.42, 1.82]: rbx("steel", Vector3(0.012, 0.07, 0.030), Vector3(1.166, 1.10, z), 0.004)
	for q: Array in [[1.0, 0.90, 0.80], [-1.0, 0.300, 0.62]]:
		var sd: float = q[0]; var zc: float = q[1]; var l: float = q[2]; rbx("dark", Vector3(0.62, 0.52, l), Vector3(sd * 0.86, 0.895, zc), 0.09)
		for s: float in [-0.30, 0.30]: tb("steel", bend([Vector3(sd * 0.50, 1.160, zc + s * l), Vector3(sd * 1.176, 1.160, zc + s * l), Vector3(sd * 1.176, 0.630, zc + s * l), Vector3(sd * 0.50, 0.630, zc + s * l)], 0.09), 0.013, 6)
		turn("dark", Vector3(sd * 1.02, 1.14, zc), Vector3(sd * 1.07, 1.23, zc), [Vector2(0.062, 0.0), Vector2(0.062, 0.06), Vector2(0.072, 0.065), Vector2(0.072, 0.09), Vector2(0.0, 0.10)], 20)
	for y: float in [1.03, 0.80]:
		for sd: float in [-1.0, 1.0]: turn("dark", Vector3(sd * 0.48, y, 0.29 if sd > 0.0 else -0.13), Vector3(sd * 1.14, y, 0.29 if sd > 0.0 else -0.13), [Vector2(0.0, 0.0), Vector2(0.06, 0.01), Vector2(0.105, 0.05), Vector2(0.105, 0.60), Vector2(0.06, 0.645), Vector2(0.0, 0.655)], 22)
	turn("steel", Vector3(-0.62, 0.80, 1.05), Vector3(-0.62, 0.80, 2.02), [Vector2(0.0, 0.0), Vector2(0.06, 0.0), Vector2(0.150, 0.04), Vector2(0.150, 0.93), Vector2(0.06, 0.97), Vector2(0.0, 0.97)], 22); tb("steel", bend([Vector3(-0.30, 1.05, 2.70), Vector3(-0.42, 0.86, 2.40), Vector3(-0.62, 0.80, 2.15), Vector3(-0.62, 0.80, 2.0)], 0.12), 0.045, 12); tb("steel", bend([Vector3(-0.62, 0.80, 1.06), Vector3(-0.62, 0.78, 0.86), Vector3(-1.02, 0.66, 0.80)], 0.10), 0.042, 12)
	# крылья тележки: брызговики спереди, между колёсами и сзади
	for sd: float in [-1.0, 1.0]:
		for q: Array in [[-0.055, 1.24, 0.50], [-1.450, 1.24, 0.92], [-2.865, 1.24, 0.40]]: pan("rubber", sheet(Vector3(0, 0, q[0]), Vector3.LEFT, Vector3.UP), rrect(minf(-sd * 0.80, -sd * 1.24), q[2], maxf(-sd * 0.80, -sd * 1.24), q[1], 0.02), [], 0.010)

# ---------- фургон ----------
static func _sec(c := 1.0, y0 := 1.32) -> Array:      # поперечник (x, y) от правого низа через крышу к левому
	var R: Array = []; for q: float in [y0, 2.48, 3.17, 3.185, 3.20, 3.215, 3.23, 3.25, 3.27, 3.55, 3.90, 4.355]: var a := _vsec(q); R.append(Vector2(-a.x, a.y))
	for i in range(R.size() - 2, -1, -1): R.append(Vector2(-R[i].x, R[i].y))
	var o: Array = []; for q: Vector2 in R: o.append(Vector2(q.x - signf(q.x) * c * smoothstep(0.0, 0.3, absf(q.x)), q.y - c * smoothstep(3.0, 3.2, q.y) + c * (1.0 - smoothstep(1.32, 1.5, q.y)) * 0.3))
	return o
func _van() -> void:
	for sd: float in [1.0, -1.0]:
		var H: Array = []; var W: Array = WL_Z if sd > 0.0 else WR_Z
		var P: Array = [Vector2(-3.88, 1.32), Vector2(-3.88, 4.355), Vector2(1.545, 4.355), Vector2(1.545, 1.32)] if sd > 0.0 else [Vector2(-3.88, 1.32), Vector2(-3.88, 4.355), Vector2(1.545, 4.355), Vector2(1.545, 0.874), Vector2(0.660, 0.874), Vector2(0.405, 1.150), Vector2(0.380, 1.32)]
		if sd < 0.0: H.append(_s(sd, _rect(1.483, 0.880, 0.723, 3.027), 0.02, 0.005)); H.append(_s(sd, _rect(-3.067, 1.402, -3.817, 3.027), 0.02, 0.005))
		for i in W.size():
			var w := _s(sd, _rect(W[i][0] - 0.012, 2.232, W[i][1] + 0.012, 3.018), 0.085); H.append(w); van(sd, "glass", w, [], 0.005, "", -0.018); vgas(sd, w, 0.015)
			if i == 0 or i == W.size() - 1:      # сдвижные форточки
				var f: Callable = vanl if sd > 0.0 else vanr; var z0: float = W[i][0] - 0.02; var z1: float = W[i][1] + 0.02; tb("plast", [f.call(Vector2(-sd * z0, 2.760)) - Vector3(sd * 0.012, 0, 0), f.call(Vector2(-sd * z1, 2.760)) - Vector3(sd * 0.012, 0, 0)], 0.012, 8); tb("plast", [f.call(Vector2(-sd * (z0 + z1) * 0.5, 2.765)) - Vector3(sd * 0.012, 0, 0), f.call(Vector2(-sd * (z0 + z1) * 0.5, 3.005)) - Vector3(sd * 0.012, 0, 0)], 0.012, 8)
		van(sd, "body", _s(sd, P), H, 0.050, "vline")
		# рейки, карниз, синяя полоса, чёрные швы торцевых рам
		for q: Array in ([[1.545, 1.488], [0.718, -3.062], [-3.822, -3.88]] if sd < 0.0 else [[1.545, -3.88]]):
			for y: float in [1.365, 2.190]: rbx("body", Vector3(0.016, 0.050 if y < 2.0 else 0.030, q[0] - q[1]), Vector3(sd * 1.278, y, (q[0] + q[1]) * 0.5), 0.005)
			van(sd, "blue", _s(sd, _rect(q[0], 1.450, q[1], 2.060)), [], 0.001, "", 0.0022)
		rbx("body", Vector3(0.026, 0.050, 5.42), Vector3(sd * (vx(3.063) + 0.008), 3.063, -1.168), 0.008, Vector3(0, 0, sd * 0.18)); tb("black", [Vector3(sd * 1.279, 1.323, 1.60), Vector3(sd * 1.279, 1.323, -3.95)], 0.007, 8)
		for z: float in [1.10, -0.35, -1.45, -2.60]: rbx("olens", Vector3(0.018, 0.045, 0.095), Vector3(sd * 1.262, 1.280, z), 0.005) if not (sd < 0.0 and z > 0.5) else null
	# торцевые рамы и стенки
	for e: Array in [[1.545, 1.0], [-3.88, -1.0]]:
		var zz: float = e[0]; var d: float = e[1]; var R: Array = []
		for q: Array in [[0.0, 0.0], [0.080, 0.0], [0.118, 0.008], [0.138, 0.028], [0.146, 0.060]]:
			var r := PackedVector3Array(); for p: Vector2 in _sec(q[1]): r.append(Vector3(p.x, p.y, zz + d * float(q[0])))
			R.append(r)
		loft("body", R, false); var S: Array = []; for p: Vector2 in _sec(-0.001): S.append(Vector3(p.x, p.y, zz + d * 0.001))
		tb("trim", S, 0.0065, 6); var X := sheet(Vector3(0, 0, zz + d * 0.146), Vector3.RIGHT if d > 0.0 else Vector3.LEFT, Vector3.UP); var w: PackedVector2Array
		if d > 0.0: w = rrect(0.52, 2.32, 1.00, 2.98, 0.09)
		else: w = rpoly([Vector2(-0.53, 2.28), Vector2(0.53, 2.28), Vector2(0.53, 3.035), Vector2(-0.53, 3.035)], 0.09)
		var Q := PackedVector2Array(); for p: Vector2 in _sec(0.058): Q.append(Vector2(p.x * d, p.y))
		pan("body", X, Q, [w], 0.050, "vline"); pane(X, w, -0.016, "glass", 0.016); var bd := rpoly([Vector2(-1.03, 1.50), Vector2(1.03, 1.50), Vector2(0.97, 3.115), Vector2(-0.97, 3.115)], 0.12); var bp: Array = []; for p in bd: bp.append(X * Vector3(p.x, p.y, 0.0))
		bp.append(bp[0]); tb("body", bp, 0.010, 10, false)
		for sd: float in [-1.0, 1.0]: rbx("wlens" if d > 0.0 else "rlens", Vector3(0.10, 0.045, 0.030), Vector3(sd * 0.98, 3.155, zz + d * 0.150), 0.010)
	pan("body", _x(-1.0, 1.275), _s(-1.0, [Vector2(1.545, 0.874), Vector2(1.660, 0.874), Vector2(1.683, 0.93), Vector2(1.683, 1.32), Vector2(1.545, 1.32)]), [], 0.02); pan("body", sheet(Vector3(0, 0, 1.683), Vector3.RIGHT, Vector3.UP), rrect(-1.275, 0.874, -0.74, 1.34, 0.01), [], 0.02)
	# крыша: два люка и два грибка вентиляции
	for z: float in [-3.14, 0.82]: rbx("body", Vector3(0.98, 0.05, 0.74), Vector3(0, 3.282, z), 0.018); rbx("body", Vector3(0.90, 0.036, 0.66), Vector3(0, 3.318, z), 0.016)
	for z: float in [-2.47, 0.13]: turn("body", Vector3(0, 3.262, z), Vector3(0, 3.44, z), [Vector2(0.120, 0.0), Vector2(0.115, 0.050), Vector2(0.115, 0.075), Vector2(0.175, 0.080), Vector2(0.185, 0.100), Vector2(0.170, 0.140), Vector2(0.120, 0.160), Vector2(0.0, 0.166)], 28)
	# задние щитки с фонарями и люком
	for sd: float in [-1.0, 1.0]:
		pan("body", _x(sd, 1.272), _s(sd, [Vector2(-4.020, 0.945), Vector2(-4.000, 0.930), Vector2(-2.990, 0.930), Vector2(-2.780, 1.275), Vector2(-4.020, 1.275)]), [], 0.70); pan("body", _x(sd, 1.275), _s(sd, _rect(-3.86, 1.022, -3.06, 1.212), 0.03), [], 0.004); tb("trim", _loop3(_x(sd, 1.2725), _s(sd, _rect(-3.865, 1.017, -3.055, 1.217), 0.03)), 0.003, 6); rbx("plast", Vector3(0.012, 0.024, 0.09), Vector3(sd * 1.280, 1.055, -3.46), 0.004)
		rbx("plast", Vector3(0.44, 0.135, 0.030), Vector3(sd * 0.925, 1.095, -4.028), 0.008); var x0 := 0.725; for q: Array in [["olens", 0.10], ["rlens", 0.10], ["rlens", 0.10], ["wlens", 0.08]]: rbx(q[0], Vector3(float(q[1]) - 0.004, 0.110, 0.022), Vector3(sd * (x0 + float(q[1]) * 0.5), 1.095, -4.043), 0.005); x0 += q[1]
		rbx("black", Vector3(0.05, 0.05, 0.05), Vector3(sd * 0.68, 1.45, -4.045), 0.012)
	# кронштейны запасного колеса на стенке, отопитель на передней стенке, розетки
	for sd: float in [-1.0, 1.0]: for y: float in [2.02, 1.70]: rbx("body", Vector3(0.15, 0.13, 0.05), Vector3(sd * 0.735, y, -4.045), 0.02)
	rbx("body", Vector3(0.40, 0.55, 0.16), Vector3(-0.62, 2.55, 1.765), 0.04); for i in 7: rbx("trim", Vector3(0.30, 0.012, 0.010), Vector3(-0.62, 2.38 + i * 0.035, 1.848), 0.003)
	rbx("plast", Vector3(0.18, 0.24, 0.10), Vector3(1.05, 1.62, 1.745), 0.02); tb("hose", bend([Vector3(1.05, 1.50, 1.75), Vector3(1.05, 1.36, 1.76), Vector3(0.80, 1.25, 1.80)], 0.06), 0.012, 8)
static func _loop3(X: Transform3D, P: PackedVector2Array) -> Array:
	var R := []; for p in P: R.append(X * Vector3(p.x, p.y, 0))
	R.append(R[0]); return R
func _vdoor(nm: String, z0: float, z1: float, yb: float, wz: Array) -> void:
	var sd := -1.0; var h := Vector3(-1.262, 0, z0 - 0.01); var n := _node(nm, B, h); F = Transform3D(Basis.IDENTITY, -h); var w := _s(sd, _rect(wz[0], 2.232, wz[1], 2.985), 0.075); var P := _s(sd, _rect(z0, yb, z1, 3.027), 0.02)
	van(sd, "body", P, [w], 0.045, "vline"); van(sd, "glass", w, [], 0.005, "", -0.016); vgas(sd, w, 0.014); vgas(sd, _s(sd, _rect(z0, yb, z1, 3.027), 0.02, 0.0026), 0.0038, -0.006); vgas(sd, _s(sd, _rect(z0, yb, z1, 3.027), 0.02, -0.014), 0.010, -0.050)
	rbx("body", Vector3(0.016, 0.030, z0 - z1 - 0.01), Vector3(-1.278, 2.190, (z0 + z1) * 0.5), 0.005); van(sd, "blue", _s(sd, _rect(z0 - 0.003, 1.450, z1 + 0.003, 2.060)), [], 0.001, "", 0.0022)
	if yb < 1.3: rbx("body", Vector3(0.016, 0.050, z0 - z1 - 0.01), Vector3(-1.278, 1.365, (z0 + z1) * 0.5), 0.005)
	for y: float in ([2.44, 1.56, 1.02] if yb < 1.3 else [2.44, 1.56]): rbx("steel", Vector3(0.018, 0.085, 0.045), Vector3(-1.280, y, z0 - 0.016), 0.005); cyl("steel", Vector3(-1.288, y - 0.045, z0 - 0.002), Vector3(-1.288, y + 0.045, z0 - 0.002), 0.009, 10)
	rbx("plast", Vector3(0.020, 0.075, 0.075), Vector3(-1.283, 1.800, z1 + 0.055), 0.012); cyl("bright", Vector3(-1.285, 1.800, z1 + 0.055), Vector3(-1.305, 1.800, z1 + 0.055), 0.012, 14); rbx("bright", Vector3(0.012, 0.022, 0.120), Vector3(-1.308, 1.800, z1 + 0.100), 0.005)
	tb("rail", bend([Vector3(-1.225, 2.05, z1 + 0.10), Vector3(-1.16, 2.05, z1 + 0.10), Vector3(-1.16, 1.60, z1 + 0.10), Vector3(-1.225, 1.60, z1 + 0.10)], 0.05), 0.012, 10); rbx("black", Vector3(0.030, 0.05, 0.10), Vector3(-1.215, 1.80, z1 + 0.07), 0.008)
	F = Transform3D.IDENTITY; _flush(n, "kamaz_vdoor")

# ---------- пассажирский салон ----------
func _salon() -> void:
	pan("lino", sheet(Vector3(0, VY, 0), Vector3.BACK, Vector3.RIGHT), PackedVector2Array([Vector2(1.64, -0.72), Vector2(1.64, 1.23), Vector2(-3.97, 1.23), Vector2(-3.97, -1.23), Vector2(0.69, -1.23), Vector2(0.69, -0.72)]), [], 0.10)
	# тамбур: две ступени, стенки, поручни
	for q: Array in [[0.915, -1.230, -0.72], [1.165, -1.000, -0.72]]: rbx("lino", Vector3(q[2] - q[1], 0.03, 0.80), Vector3((q[1] + q[2]) * 0.5, q[0], 1.10), 0.004); rbx("rail", Vector3(0.012, 0.034, 0.79), Vector3(q[1] + 0.004, q[0], 1.10), 0.003); rbx("trim", Vector3(0.015, 0.25, 0.80), Vector3(-1.000 if q[0] < 1.0 else -0.735, q[0] + 0.125, 1.10), 0.003)
	for z: float in [0.695, 1.515]: pan("trim", sheet(Vector3(0, 0, z), Vector3.LEFT if z > 1.0 else Vector3.RIGHT, Vector3.UP), PackedVector2Array([Vector2(1.235, 0.90), Vector2(1.235, VY), Vector2(0.72, VY), Vector2(0.72, 0.90)] if z > 1.0 else [Vector2(-1.235, 0.90), Vector2(-1.235, VY), Vector2(-0.72, VY), Vector2(-0.72, 0.90)]), [], 0.008)
	for z: float in [0.66, 1.56]: tb("rail", [Vector3(-0.735, VY, z), Vector3(-0.735, 3.20, z)], 0.016, 12)
	tb("rail", bend([Vector3(-0.735, 2.25, 0.66), Vector3(-0.735, 2.25, 0.60), Vector3(-1.20, 2.25, 0.60)], 0.04), 0.014, 10); pan("vline", sheet(Vector3(0, 0, 0.60), Vector3.LEFT, Vector3.UP), rrect(0.735, VY, 1.225, 2.22, 0.02), [], 0.018)
	for sd: float in [-1.0, 1.0]: tb("rail", bend([Vector3(sd * 0.42, 3.24, 0.45), Vector3(sd * 0.42, 3.10, 0.42), Vector3(sd * 0.42, 3.10, -3.75), Vector3(sd * 0.42, 3.24, -3.78)], 0.05), 0.013, 10)
	for z: float in [-3.62, -2.74, -1.83, -0.91, 0.004]: _bench(0.705, z, 0.0)
	_bench(0.705, 1.31, PI); for z: float in [-2.495, -1.64, -0.79, 0.07]: _bench(-0.697, z, 0.0)
	rbx("vback", Vector3(0.62, 0.42, 0.50), Vector3(0.85, VY + 0.21, 0.646), 0.03); for i in 6: rbx("black", Vector3(0.50, 0.010, 0.012), Vector3(0.85, VY + 0.10 + i * 0.030, 0.393), 0.003)      # отопитель салона
	for z: float in [0.95, -1.05, -3.0]: turn("white", Vector3(0, 3.226, z), Vector3(0, 3.18, z), [Vector2(0.115, 0.0), Vector2(0.105, 0.022), Vector2(0.06, 0.036), Vector2(0.0, 0.040)], 26)
	for z: float in [-3.14, 0.82]: rbx("trim", Vector3(0.86, 0.012, 0.62), Vector3(0, 3.222 if z < 0.0 else 3.226, z), 0.004)
	cyl("red", Vector3(-1.12, VY + 0.02, -2.95), Vector3(-1.12, VY + 0.40, -2.95), 0.060, 20); turn("black", Vector3(-1.12, VY + 0.40, -2.95), Vector3(-1.12, VY + 0.47, -2.95), [Vector2(0.045, 0.0), Vector2(0.020, 0.03), Vector2(0.024, 0.06), Vector2(0.0, 0.07)], 14); pan("white", _x(1.0, -1.222), _s(1.0, _rect(-2.98, 2.30, -2.80, 2.50), 0.01), [], 0.02)      # огнетушитель, аптечка
	for sd: float in [-1.0, 1.0]:      # шторы у окон на струне
		var W: Array = WL_Z if sd > 0.0 else WR_Z; tb("bright", [Vector3(sd * (vx(3.04) - 0.085), 3.045, float(W[0][0]) - 0.02), Vector3(sd * (vx(3.04) - 0.085), 3.045, float(W[-1][1]) + 0.02)], 0.004, 6)
		for w: Array in W: for e in 2: _curtain(sd, float(w[0]) - 0.02 if e == 0 else float(w[1]) + 0.21, 0.19)
## Двойное сиденье: каркас, подушки, спинки с ручкой, ремни
func _bench(x: float, z: float, yaw: float) -> void:
	var F0 := F; F = F0 * Transform3D(Basis(Vector3.UP, yaw), Vector3(x, VY, z))
	for sd: float in [-1.0, 1.0]:
		var c := sd * 0.226; pad("vseat", Vector3(c, 0.430, 0.045), Vector3(0.440, 0.125, 0.455), Vector3(deg_to_rad(-5.0), 0, 0), 1); pad("vseat", Vector3(c, 0.800, -0.200), Vector3(0.430, 0.680, 0.110), Vector3(deg_to_rad(-11.0), 0, 0), 2, 0.88); rbx("vback", Vector3(0.400, 0.600, 0.018), Vector3(c, 0.790, -0.250), 0.008, Vector3(deg_to_rad(-11.0), 0, 0))
		tb("black", bend([Vector3(c - 0.13, 1.105, -0.262), Vector3(c - 0.13, 1.175, -0.275), Vector3(c + 0.13, 1.175, -0.275), Vector3(c + 0.13, 1.105, -0.262)], 0.04), 0.012, 10); tb("black", [Vector3(c - 0.20, 0.47, -0.16), Vector3(c - 0.05, 0.515, 0.05), Vector3(c + 0.06, 0.515, 0.04)], 0.012, 4); rbx("red", Vector3(0.030, 0.014, 0.045), Vector3(c + 0.09, 0.515, 0.03), 0.004)
		tb("dark", bend([Vector3(sd * 0.36, 0.0, 0.20), Vector3(sd * 0.36, 0.365, 0.20), Vector3(sd * 0.36, 0.365, -0.18), Vector3(sd * 0.36, 0.0, -0.18)], 0.05), 0.015, 10)
	for q: float in [0.18, -0.16]: tb("dark", [Vector3(-0.44, 0.360, q), Vector3(0.44, 0.360, q)], 0.014, 10)
	F = F0
func _curtain(sd: float, z: float, w: float) -> void:
	var f := func(p: Vector2) -> Vector3: var y := lerpf(2.18, 3.035, p.y); var g := 0.55 + 0.45 * absf(p.y - 0.35); return Vector3(sd * (vx(y) - 0.090 + 0.022 * sin(p.x * 34.0 + p.y * 1.2) * g), y, z - w * (0.5 + (p.x - 0.5) * g))
	skin("curt", f, PackedVector2Array([Vector2(0, 0), Vector2(1, 0), Vector2(1, 1), Vector2(0, 1)]), [], lin(0.0, 1.0, 0.034), lin(0.0, 1.0, 0.17))

# ---------- кабина водителя ----------
const HUB := Vector3(0.628, 2.075, 3.455)
const AX := Vector3(0, 0.8829, -0.4695)
func _cabin() -> void:
	# пол, моторный отсек, щит, ниша спальника
	pan("mat", sheet(Vector3(0, FL, 0), Vector3.BACK, Vector3.RIGHT), PackedVector2Array([Vector2(3.93, -1.09), Vector2(3.93, 1.09), Vector2(3.56, 1.10), Vector2(3.56, -1.10)]), [], 0.012); pan("mat", sheet(Vector3(0, 1.645, 0), Vector3.BACK, Vector3.RIGHT), PackedVector2Array([Vector2(3.40, -1.10), Vector2(3.40, 1.10), Vector2(2.44, 1.10), Vector2(2.44, -1.10)]), [], 0.012); quad("mat", [Vector3(-1.10, 1.645, 3.40), Vector3(-1.10, FL, 3.56), Vector3(1.10, FL, 3.56), Vector3(1.10, 1.645, 3.40)])
	for i in 14: bx("mat", Vector3(0.90, 0.004, 0.010), Vector3(0.66, FL + 0.002, 3.60 + i * 0.024))
	rbx("mat", Vector3(0.60, 0.36, 1.00), Vector3(0.0, 1.60, 3.42), 0.07); pan("trim", sheet(Vector3(0, 0, 3.965), Vector3.LEFT, Vector3.UP), PackedVector2Array([Vector2(-1.09, 1.34), Vector2(1.09, 1.34), Vector2(1.08, 2.12), Vector2(-1.08, 2.12)]), [], 0.02); quad("mat", [Vector3(-1.08, FL, 3.86), Vector3(-1.08, 1.58, 3.955), Vector3(1.08, 1.58, 3.955), Vector3(1.08, FL, 3.86)])
	rbx("trim", Vector3(2.18, 0.24, 0.62), Vector3(0, 1.755, 2.600), 0.012); pad("bunk", Vector3(0, 1.940, 2.610), Vector3(2.16, 0.125, 0.60), Vector3.ZERO, 0); rbx("black", Vector3(2.18, 0.045, 0.020), Vector3(0, 1.865, 2.918), 0.006)
	# потолок: плафоны, козырьки, полка над стеклом, ручки
	for x: float in [-0.55, 0.55]: turn("trim", Vector3(x, 2.955, 3.10), Vector3(x, 2.925, 3.10), [Vector2(0.075, 0.0), Vector2(0.070, 0.016), Vector2(0.060, 0.020)], 24); turn("wlens", Vector3(x, 2.940, 3.10), Vector3(x, 2.910, 3.10), [Vector2(0.058, 0.0), Vector2(0.048, 0.016), Vector2(0.0, 0.022)], 24)
	rbx("trim", Vector3(0.62, 0.020, 0.60), Vector3(0, 2.968, 3.21), 0.006); rbx("black", Vector3(0.50, 0.010, 0.48), Vector3(0, 2.955, 3.21), 0.004); tb("black", bend([Vector3(-0.08, 2.952, 2.99), Vector3(-0.08, 2.915, 2.99), Vector3(0.08, 2.915, 2.99), Vector3(0.08, 2.952, 2.99)], 0.02), 0.008, 8)
	rbx("trim", Vector3(1.90, 0.030, 0.20), Vector3(0, 2.775, 3.690), 0.010, Vector3(0.16, 0, 0)); for x: float in [0.52, -0.52]: rbx("trim", Vector3(0.84, 0.016, 0.170), Vector3(x, 2.748, 3.680), 0.007, Vector3(0.24, 0, 0)); tb("black", [Vector3(x - 0.38, 2.742, 3.765), Vector3(x + 0.38, 2.742, 3.765)], 0.006, 6)
	for sd: float in [-1.0, 1.0]: tb("black", bend([Vector3(sd * 1.00, 2.60, 3.79), Vector3(sd * 0.955, 2.57, 3.79), Vector3(sd * 0.985, 2.32, 3.88), Vector3(sd * 1.035, 2.29, 3.90)], 0.04), 0.012, 10); tb("black", bend([Vector3(sd * 1.075, 2.50, 2.90), Vector3(sd * 1.02, 2.49, 2.90), Vector3(sd * 1.02, 2.06, 2.90), Vector3(sd * 1.085, 2.05, 2.90)], 0.04), 0.013, 10)
	for i in 6: for y: float in [2.10, 2.40, 2.72]: cyl("trim", Vector3(-0.95 + i * 0.38, y, ZB + 0.030), Vector3(-0.95 + i * 0.38, y, ZB + 0.034), 0.010, 10)      # пистоны обивки
	_chair(0.628, 3.07); _chair(-0.628, 3.07)
	cyl("red", Vector3(-0.12, 1.66, 2.985), Vector3(0.20, 1.66, 2.985), 0.050, 20); turn("black", Vector3(0.20, 1.66, 2.985), Vector3(0.28, 1.66, 2.985), [Vector2(0.040, 0.0), Vector2(0.018, 0.03), Vector2(0.022, 0.06), Vector2(0.0, 0.07)], 14)
## Кресло: база, подушка и спинка с тканевой вставкой, подголовник, ремень
func _chair(x: float, z: float) -> void:
	rbx("trim", Vector3(0.42, 0.13, 0.44), Vector3(x, 1.710, z + 0.02), 0.02); pad("cloth", Vector3(x, 1.835, z + 0.06), Vector3(0.500, 0.145, 0.530), Vector3(deg_to_rad(-6.0), 0, 0), 0); pad("insert", Vector3(x, 1.880, z + 0.06), Vector3(0.300, 0.066, 0.430), Vector3(deg_to_rad(-6.0), 0, 0), 0)
	pad("cloth", Vector3(x, 2.215, z - 0.205), Vector3(0.480, 0.700, 0.130), Vector3(deg_to_rad(-10.0), 0, 0), 0, 0.84); pad("insert", Vector3(x, 2.200, z - 0.160), Vector3(0.290, 0.580, 0.078), Vector3(deg_to_rad(-10.0), 0, 0), 0, 0.88); pad("cloth", Vector3(x, 2.655, z - 0.275), Vector3(0.290, 0.180, 0.095), Vector3(deg_to_rad(-8.0), 0, 0), 0, 0.90); for s: float in [-0.06, 0.06]: tb("black", [Vector3(x + s, 2.54, z - 0.262), Vector3(x + s, 2.62, z - 0.272)], 0.006, 8)
	for sd: float in [-1.0, 1.0]: rbx("trim", Vector3(0.030, 0.135, 0.440), Vector3(x + sd * 0.250, 1.790, z + 0.02), 0.012); turn("black", Vector3(x + sd * 0.245, 1.905, z - 0.185), Vector3(x + sd * 0.275, 1.905, z - 0.185), [Vector2(0.0, 0.0), Vector2(0.048, 0.0), Vector2(0.044, 0.022), Vector2(0.0, 0.024)], 18)
	var o := signf(x); tb("black", [Vector3(o * 1.075, 2.62, z - 0.27), Vector3(x + o * 0.20, 2.545, z - 0.215)], 0.013, 4); tb("black", [Vector3(x + o * 0.20, 2.545, z - 0.215), Vector3(x + o * 0.02, 2.24, z - 0.112), Vector3(x - o * 0.17, 1.965, z - 0.02), Vector3(x - o * 0.27, 1.875, z - 0.06)], 0.013, 4); tb("black", [Vector3(x - o * 0.25, 1.88, z - 0.05), Vector3(x, 1.935, z + 0.05), Vector3(x + o * 0.26, 1.85, z - 0.03)], 0.013, 4); rbx("red", Vector3(0.030, 0.050, 0.020), Vector3(x - o * 0.275, 1.885, z - 0.06), 0.005); rbx("black", Vector3(0.030, 0.060, 0.045), Vector3(o * 1.070, 2.625, z - 0.27), 0.008)

static func _dp(px: float, py: float) -> Vector2: return Vector2((px - 145.0) * 0.003323 - 1.08, 2.140 - (py - 150.0) * 0.003323)      # рис. 4-3: пкс → лист панели
func _dash() -> void:
	strip("dash", [Vector2(3.760, 1.722), Vector2(3.700, 1.728), Vector2(3.672, 1.770), Vector2(3.660, 1.860), Vector2(3.662, 2.095), Vector2(3.678, 2.130), Vector2(3.715, 2.146), Vector2(3.80, 2.146), Vector2(3.975, 2.128)], -1.075, 1.075, 0.012)
	var X := sheet(Vector3(0, 0, 3.660), Vector3.LEFT, Vector3.UP); var F0 := F
	for sd: float in [-1.0, 1.0]: pan("dash", _x(sd, 1.078), _s(sd, [Vector2(3.970, 2.12), Vector2(3.80, 2.138), Vector2(3.69, 2.13), Vector2(3.67, 2.09), Vector2(3.67, 1.80), Vector2(3.72, 1.73), Vector2(3.970, 1.73)]), [], 0.01)
	# козырёк и щиток приборов
	var H: Array = []; for q: Vector2 in [Vector2(188, 238), Vector2(190, 164), Vector2(212, 147), Vector2(280, 141), Vector2(348, 147), Vector2(371, 164), Vector2(373, 238)]: H.append(_dp(q.x, q.y))
	var w := rpoly([_dp(206, 220), _dp(206, 180), _dp(222, 167), _dp(338, 167), _dp(354, 180), _dp(354, 220)], 0.018); pan("plast", X.translated_local(Vector3(0, 0, 0.062)), rpoly(H, 0.045), [w], 0.070); tb("plast", _loop3(X.translated_local(Vector3(0, 0, 0.060)), rpoly(H, 0.045)), 0.012, 10); tb("black", _loop3(X.translated_local(Vector3(0, 0, 0.061)), w), 0.004, 6); pan("black", X.translated_local(Vector3(0, 0, 0.006)), rrect(_dp(200, 0).x, _dp(0, 224).y, _dp(360, 0).x, _dp(0, 164).y, 0.01), [], 0.004)
	for q: float in [203, 217, 231, 329, 343, 357]: _key(X.translated_local(Vector3(0, 0, 0.062)), _dp(q, 231), 0.034, 0.026, int(q) % 3 == 0)
	# левый столбик: контрольные лампы, предпусковой подогреватель, аварийная сигнализация
	var Y := X.translated_local(Vector3(0, 0, 0.001)); pan("black", Y.translated_local(Vector3(0, 0, 0.004)), rrect(_dp(163, 0).x, _dp(0, 190).y, _dp(188, 0).x, _dp(0, 165).y, 0.004), [], 0.006)
	for i in 4: for j in 3: var c := _dp(167.0 + j * 8.4, 169.0 + i * 5.8); bx(["amber", "dash", "green", "dash", "dash", "red", "dash", "amber", "dash", "green", "dash", "red"][i * 3 + j] if (i + j) % 2 == 0 else "trim", Vector3(0.020, 0.012, 0.003), Y * Vector3(c.x, c.y, 0.006))
	_key(Y, _dp(175, 196), 0.034, 0.016, true); rbx("black", Vector3(0.080, 0.030, 0.012), Y * Vector3(_dp(175, 0).x, _dp(0, 205).y, 0.004), 0.003); for q: Array in [[170.0, "black"], [182.0, "red"]]: var c := _dp(q[0], 224.0); button(Y, c, q[1], 0.012)
	_key(Y, _dp(176, 251), 0.030, 0.034, false); turn("black", Y * Vector3(_dp(203, 0).x, _dp(0, 269).y, 0.0), Y * Vector3(_dp(203, 0).x, _dp(0, 269).y, 0.010), [Vector2(0.036, 0.0), Vector2(0.034, 0.008), Vector2(0.0, 0.010)], 24)
	# панель выключателей: лампы-кнопки, клавиши, часы и отопитель
	pan("plast", Y.translated_local(Vector3(0, 0, 0.008)), rrect(_dp(377, 0).x, _dp(0, 241).y, _dp(476, 0).x, _dp(0, 156).y, 0.010), [], 0.012); var Z := Y.translated_local(Vector3(0, 0, 0.008)); for i in 9: _key(Z, _dp(385.0 + i * 10.4, 165), 0.030, 0.022, i % 3 == 0)
	for i in 6: _key(Z, _dp(388.0 + i * 12.4, 182), 0.036, 0.042, i % 2 == 0)
	_dial(Z, _dp(391, 204), 0.036, 0.35); for i in 4: _key(Z, _dp(412.0 + i * 12.0, 204), 0.034, 0.040, i == 1)
	for q: float in [182, 199, 213, 227]: var c := _dp(464, q); turn("black", Z * Vector3(c.x, c.y, 0), Z * Vector3(c.x, c.y, 0.020), [Vector2(0.022, 0.0), Vector2(0.022, 0.006), Vector2(0.016, 0.008), Vector2(0.014, 0.020), Vector2(0.0, 0.020)], 20)
	pan("trim", Z.translated_local(Vector3(0, 0, 0.003)), rrect(_dp(410, 0).x, _dp(0, 236).y, _dp(455, 0).x, _dp(0, 215).y, 0.006), [], 0.004); for i in 3: var y := _dp(0, 219.0 + i * 6.0).y; bx("black", Vector3(0.120, 0.004, 0.001), Z * Vector3(_dp(432, 0).x, y, 0.0035)); rbx("white", Vector3(0.010, 0.014, 0.016), Z * Vector3(_dp(420.0 + i * 11.0, 0).x, y, 0.010), 0.003)
	for i in 2: _key(Z, _dp(388.0 + i * 13.0, 226), 0.034, 0.036, false)
	# нижний щиток: кран стояночного тормоза, ручки, два манометра
	var K := sheet(Vector3(0, 0, 3.690), Vector3.LEFT, Vector3(0, 0.96, -0.28)).translated_local(Vector3(0, 1.830, 0.0)); var o := _dp(425, 0).x; pan("plast", K.translated_local(Vector3(0, 0, 0.012)), rrect(o - 0.172, -0.185, o + 0.172, 0.010, 0.014), [], 0.030); K = K.translated_local(Vector3(o, 0, 0.012))
	rbx("dash", Vector3(0.075, 0.060, 0.030), K * Vector3(-0.095, -0.050, 0.012), 0.012, Vector3(0.28, 0, 0)); cyl("steel", K * Vector3(-0.110, -0.040, 0.02), K * Vector3(-0.115, -0.010, 0.085), 0.009, 12); pad("plast", K * Vector3(-0.115, -0.002, 0.098), Vector3(0.040, 0.034, 0.052), Vector3(0.4, 0, 0), 0)
	for q: Vector2 in [Vector2(-0.005, -0.062), Vector2(0.045, -0.062), Vector2(-0.110, -0.140), Vector2(-0.025, -0.140), Vector2(0.045, -0.140), Vector2(-0.150, -0.100)]: turn("black", K * Vector3(q.x, q.y, 0), K * Vector3(q.x, q.y, 0.03), [Vector2(0.018, 0.0), Vector2(0.018, 0.006), Vector2(0.012, 0.010), Vector2(0.013, 0.026), Vector2(0.0, 0.028)], 18); bx("white", Vector3(0.022, 0.004, 0.0006), K * Vector3(q.x, q.y + 0.026, 0.0006))
	_dial(K, Vector2(0.118, -0.055), 0.028, 0.6); _dial(K, Vector2(0.128, -0.135), 0.034, 0.55); _key(K, Vector2(0.118, -0.008), 0.040, 0.018, true)
	# вещевой ящик и отсек предохранителей: крышки со швами
	for q: Array in [[484, 570], [580, 748]]: var r := rrect(_dp(q[0], 0).x, _dp(0, 239).y, _dp(q[1], 0).x, _dp(0, 155).y, 0.014); pan("dash", Y.translated_local(Vector3(0, 0, 0.007)), r, [], 0.010); tb("black", _loop3(Y.translated_local(Vector3(0, 0, 0.0005)), r), 0.003, 6)
	var lk := _dp(494, 229); cyl("black", Y * Vector3(lk.x, lk.y, 0.004), Y * Vector3(lk.x, lk.y, 0.018), 0.017, 20); _key(Y, _dp(772, 180), 0.050, 0.026, true)
	# дефлекторы обдува, полка поверх панели, навигатор ЭРА-ГЛОНАСС
	for x: float in [0.98, -0.98]: turn("black", Vector3(x, 2.143, 3.80), Vector3(x, 2.160, 3.80), [Vector2(0.052, 0.0), Vector2(0.050, 0.012), Vector2(0.044, 0.014), Vector2(0.040, 0.006), Vector2(0.0, 0.006)], 26); for i in 5: bx("black", Vector3(0.075 - absf(i - 2.0) * 0.012, 0.005, 0.004), Vector3(x, 2.154, 3.776 + i * 0.012))
	for x: float in [0.45, -0.45]: rbx("black", Vector3(0.60, 0.006, 0.022), Vector3(x, 2.144, 3.905), 0.002)
	turn("black", Vector3(0.0, 2.146, 3.80), Vector3(0.0, 2.166, 3.80), [Vector2(0.034, 0.0), Vector2(0.032, 0.014), Vector2(0.0, 0.020)], 22)
func _key(X: Transform3D, c: Vector2, w: float, h: float, on: bool) -> void:
	rbx("black", Vector3(w, h, 0.012), X * Vector3(c.x, c.y, 0.003), 0.003, X.basis.get_euler() + Vector3(0.0, 0, 0)); bx("green" if on else "white", Vector3(w * 0.30, 0.0030, 0.0008), X * Vector3(c.x, c.y + h * 0.22, 0.0094), X.basis.get_euler())
func _dial(X: Transform3D, c: Vector2, r: float, val: float) -> void:
	var a = M["white"]; var b = M["black"]; var d = M["chrome"]; var e = M["red"]; M["white"] = M["black"]; M["black"] = a; M["chrome"] = M["plast"]; M["red"] = a; gauge(X, c, r, val); M["white"] = a; M["black"] = b; M["chrome"] = d; M["red"] = e

func _controls() -> void:
	# руль Ø500, ступица с широкими спицами, высокий кожух колонки
	var t := Vector3(0, -AX.z, AX.y); var E := Basis(Vector3.LEFT, t, AX); var W := Transform3D(E, HUB); var P: Array = []
	for i in 57: P.append(W * Vector3(cos(TAU * i / 56.0) * 0.240, sin(TAU * i / 56.0) * 0.240, 0))
	tb("plast", P, 0.0155, 12, false); var F0 := F; F = F0 * W; pad("plast", Vector3(0, -0.010, -0.034), Vector3(0.250, 0.170, 0.060), Vector3.ZERO, 0, 0.78)
	for sd: float in [-1.0, 1.0]: loft("plast", [Uaz._oval(Vector3(sd * 0.085, -0.020, -0.036), 0.046, 0.017), Uaz._oval(Vector3(sd * 0.155, -0.026, -0.022), 0.036, 0.013), Uaz._oval(Vector3(sd * 0.232, -0.026, -0.002), 0.032, 0.011)])
	F = F0; var C := Basis(Vector3.RIGHT, AX, Vector3.RIGHT.cross(AX)); var R: Array = []
	for q: Array in [[-0.060, 0.070, 0.070, 0.0], [-0.110, 0.092, 0.095, 0.0], [-0.24, 0.090, 0.100, 0.005], [-0.42, 0.105, 0.115, 0.015], [-0.52, 0.100, 0.110, 0.030], [-0.60, 0.062, 0.070, 0.045]]:
		var r := PackedVector3Array(); for p in rrect(-q[1], -q[2], q[1], q[2], 0.032): r.append(HUB + C * Vector3(p.x, q[0], p.y + q[3]))
		R.append(r)
	loft("plast", R); cyl("dark", HUB - AX * 0.58, Vector3(0.628, FL, 3.86), 0.036, 18); turn("rubber", Vector3(0.628, FL, 3.85), Vector3(0.628, FL + 0.12, 3.82), [Vector2(0.105, 0.0), Vector2(0.100, 0.02), Vector2(0.060, 0.05), Vector2(0.062, 0.07), Vector2(0.040, 0.10)], 22)
	var s0 := HUB - AX * 0.115; tb("plast", bend([s0 + Vector3(0.08, 0, 0), s0 + Vector3(0.15, 0.015, -0.01), s0 + Vector3(0.235, 0.040, -0.030)], 0.03), 0.008, 8); cyl("plast", s0 + Vector3(0.205, 0.031, -0.024), s0 + Vector3(0.262, 0.048, -0.037), 0.0135, 14)
	for q: float in [0.0, -0.045]: tb("plast", bend([s0 + Vector3(-0.08, q, 0), s0 + Vector3(-0.15, 0.010 + q, -0.01), s0 + Vector3(-0.23, 0.030 + q, -0.025)], 0.03), 0.0075, 8); rbx("plast", Vector3(0.060, 0.020, 0.024), s0 + Vector3(-0.235, 0.032 + q, -0.027), 0.007)
	var kx := HUB - AX * 0.26; rbx("plast", Vector3(0.05, 0.05, 0.05), kx + Vector3(-0.105, 0, 0), 0.012); cyl("bright", kx + Vector3(-0.128, 0, 0), kx + Vector3(-0.140, 0, 0), 0.013, 16); rbx("black", Vector3(0.030, 0.024, 0.006), kx + Vector3(-0.158, 0, 0), 0.003)
	# педали: сцепление и тормоз подвесные, газ
	for q: Array in [[0.835, 1.535, 3.735], [0.500, 1.535, 3.735]]: var p := Vector3(q[0], q[1], q[2]); tb("dark", bend([p + Vector3(0, 0.004, 0.012), p + Vector3(0, 0.09, 0.06), p + Vector3(0, 0.26, 0.10)], 0.05), 0.012, 8); rbx("rubber", Vector3(0.090, 0.070, 0.016), p, 0.006, Vector3(deg_to_rad(32.0), 0, 0)); for i in 4: bx("black", Vector3(0.078, 0.004, 0.005), p + Basis(Vector3.RIGHT, deg_to_rad(32.0)) * Vector3(0, -0.024 + i * 0.016, -0.009))
	rbx("rubber", Vector3(0.075, 0.245, 0.016), Vector3(0.385, FL + 0.125, 3.790), 0.006, Vector3(deg_to_rad(38.0), 0, 0)); for i in 7: bx("black", Vector3(0.060, 0.006, 0.005), Vector3(0.385, FL + 0.125, 3.790) + Basis(Vector3.RIGHT, deg_to_rad(38.0)) * Vector3(0, -0.09 + i * 0.030, -0.010))
	cyl("steel", Vector3(0.66, FL, 3.665), Vector3(0.66, FL + 0.040, 3.660), 0.018, 14)
	# рычаг КПП с делителем, рычаг раздаточной коробки
	turn("rubber", Vector3(0.200, 1.775, 3.36), Vector3(0.200, 1.875, 3.36), [Vector2(0.075, 0.0), Vector2(0.070, 0.02), Vector2(0.044, 0.035), Vector2(0.048, 0.05), Vector2(0.026, 0.065), Vector2(0.028, 0.08), Vector2(0.012, 0.10)], 20); tb("steel", bend([Vector3(0.200, 1.80, 3.36), Vector3(0.200, 1.98, 3.36), Vector3(0.230, 2.12, 3.30)], 0.08), 0.0105, 12); turn("plast", Vector3(0.226, 2.095, 3.310), Vector3(0.246, 2.195, 3.268), [Vector2(0.0, 0.0), Vector2(0.015, 0.0), Vector2(0.021, 0.025), Vector2(0.031, 0.055), Vector2(0.033, 0.080), Vector2(0.026, 0.100), Vector2(0.0, 0.106)], 22)
	tb("steel", [Vector3(0.05, 1.77, 3.50), Vector3(0.045, 1.93, 3.44)], 0.009, 10); var s := SphereMesh.new(); s.radius = 0.022; s.height = 0.044; s.radial_segments = 18; s.rings = 10; add("plast", s.get_mesh_arrays(), Transform3D(Basis.IDENTITY, Vector3(0.045, 1.945, 3.434)))

# ---------- колесо 425/85 R21 ----------
func _wheel() -> void:
	turn("rubber", Vector3(-0.212, 0, 0), Vector3(0.212, 0, 0), [Vector2(0.270, 0.050), Vector2(0.310, 0.032), Vector2(0.38, 0.010), Vector2(0.455, 0.0), Vector2(0.525, 0.008), Vector2(0.568, 0.032), Vector2(0.590, 0.075), Vector2(0.600, 0.212), Vector2(0.590, 0.349), Vector2(0.568, 0.392), Vector2(0.525, 0.416), Vector2(0.455, 0.424), Vector2(0.38, 0.414), Vector2(0.310, 0.392), Vector2(0.270, 0.374)], 60)
	for i in 22:
		for sd: float in [-1.0, 1.0]:
			var a0 := TAU * (i + (0.5 if sd > 0.0 else 0.0)) / 22.0; var R: Array = []
			for q: Array in [[0.060, -0.030, WR, 0.036], [0.110, 0.012, WR, 0.050], [0.160, 0.040, WR - 0.003, 0.054], [0.192, 0.048, 0.612, 0.053], [0.209, 0.052, 0.570, 0.048], [0.216, 0.052, 0.520, 0.038]]:      # «ёлочка»: грунтозацеп от середины к боковине
				var r: float = q[2]; var tr := r > 0.59; var ri := 0.585 if tr else r - 0.030; var x: float = sd * q[0]; var xi: float = sd * (q[0] if tr else q[0] - 0.025); var h: float = q[3] / r; var c := a0 + float(q[1]) * 1.4
				R.append(PackedVector3Array([Vector3(xi, cos(c - h) * ri, sin(c - h) * ri), Vector3(x, cos(c - h * 0.86) * r, sin(c - h * 0.86) * r), Vector3(x, cos(c + h * 0.86) * r, sin(c + h * 0.86) * r), Vector3(xi, cos(c + h) * ri, sin(c + h) * ri)]))
			loft("rubber", R); var b0 := TAU * (i + (0.22 if sd > 0.0 else 0.72)) / 22.0; var Q: Array = []
			for r: float in [0.590, WR]:
				var o := PackedVector3Array(); for d: Vector2 in [Vector2(-0.030, -0.006), Vector2(0.002, -0.044), Vector2(0.034, -0.022), Vector2(0.030, 0.016), Vector2(-0.004, 0.042)]: var an := b0 + d.y * sd / r; o.append(Vector3(sd * 0.026 + d.x * sd, cos(an) * r, sin(an) * r))
				Q.append(o)
			loft("rubber", Q)
	for sd: float in [-1.0, 1.0]: tb("rubber", _circ(Vector3(sd * 0.211, 0, 0), 0.468), 0.0035, 6, false); tb("rubber", _circ(Vector3(sd * 0.203, 0, 0), 0.355), 0.0045, 6, false)
	# обод, диск с овальными окнами, десять гаек, ступица с подводом воздуха
	for sd: float in [-1.0, 1.0]: turn("dark", Vector3(sd * 0.190, 0, 0), Vector3(0, 0, 0), [Vector2(0.266, 0.0), Vector2(0.306, 0.002), Vector2(0.312, 0.012), Vector2(0.300, 0.024), Vector2(0.278, 0.030), Vector2(0.264, 0.062), Vector2(0.258, 0.190), Vector2(0.250, 0.190), Vector2(0.252, 0.055), Vector2(0.258, 0.012), Vector2(0.266, 0.0)], 48)
	turn("dark", Vector3(0.010, 0, 0), Vector3(0.140, 0, 0), [Vector2(0.258, 0.0), Vector2(0.258, 0.012), Vector2(0.236, 0.036), Vector2(0.212, 0.084), Vector2(0.200, 0.092), Vector2(0.120, 0.094), Vector2(0.112, 0.075)], 48)
	for i in 10: var a := TAU * (i + 0.5) / 10.0; var c := Vector3(0.056, cos(a) * 0.226, sin(a) * 0.226); cyl("black", c, c + Vector3(0.024, 0, 0), 0.019, 16)
	for i in 10: var a := TAU * i / 10.0; var c := Vector3(0.102, cos(a) * 0.144, sin(a) * 0.144); cyl("steel", c, c + Vector3(0.024, 0, 0), 0.0185, 6); cyl("steel", c, c + Vector3(0.038, 0, 0), 0.010, 10)
	turn("dark", Vector3(0.040, 0, 0), Vector3(0.22, 0, 0), [Vector2(0.112, 0.0), Vector2(0.112, 0.090), Vector2(0.104, 0.104), Vector2(0.080, 0.112), Vector2(0.072, 0.150), Vector2(0.050, 0.166), Vector2(0.0, 0.170)], 32); bolts(Vector3(0.140, 0, 0), Vector3.RIGHT, 0.093, 10, 0.007, 0.010)
	tb("black", bend([Vector3(0.200, 0.0, 0.0), Vector3(0.215, 0.05, 0.0), Vector3(0.170, 0.17, 0.0), Vector3(0.130, 0.235, 0.0)], 0.04), 0.009, 8); cyl("bright", Vector3(0.120, 0.240, 0.0), Vector3(0.150, 0.236, 0.0), 0.012, 6)
	turn("dark", Vector3(-0.17, 0, 0), Vector3(0.02, 0, 0), [Vector2(0.205, 0.0), Vector2(0.225, 0.01), Vector2(0.225, 0.15), Vector2(0.15, 0.19)], 32)
static func _circ(c: Vector3, r: float) -> Array:
	var R := []; for i in 49: R.append(c + Vector3(0, cos(TAU * i / 48.0), sin(TAU * i / 48.0)) * r)
	return R

func _signs() -> void:
	var L: Array = [decal(ART + "kamaz.png", at_face(0.001, 1.668, 0.001), Vector3.RIGHT, Vector3.UP, 0.42)]
	L.append(decal(ART + "gos.png", bmp(Vector2(0, 0.887)) + Vector3(0, 0, 0.002), Vector3.RIGHT, Vector3.UP, 0.52)); L.append(decal(ART + "gos.png", Vector3(0.0, 0.80, -4.035), Vector3.LEFT, Vector3.UP, 0.52)); F = Transform3D.IDENTITY; rbx("dark", Vector3(0.56, 0.135, 0.012), Vector3(0, 0.80, -4.026), 0.004)
	for x: float in [-0.20, 0.20]: rbx("dark", Vector3(0.035, 0.20, 0.010), Vector3(x, 0.90, -4.016), 0.003)
	_flush(B, "kamaz_plate")
	for sd: float in [-1.0, 1.0]:
		var d := decal(ART + "43118.png", at_side(sd, 3.665, 1.980, 0.0065) - v.parts["door_fl" if sd > 0.0 else "door_fr"].position, Vector3(0, 0, -sd), Vector3.UP, 0.205); (v.parts["door_fl" if sd > 0.0 else "door_fr"] as Node3D).add_child(d)
		for i in ([0, 2, 4] if sd > 0.0 else [1]): var w: Array = (WL_Z if sd > 0.0 else WR_Z)[i]; L.append(decal(ART + "vyhod.png", Vector3(sd * 1.2752, 2.118, (w[0] + w[1]) * 0.5), Vector3(0, 0, -sd), Vector3.UP, 0.42))
		grt(B, Vector3(sd * 1.2775, 1.757, -1.20), Vector3(0, 0, -sd), 0.66)
	var c := decal(ART + "prib.png", Vector3(-_dp(280, 0).x, _dp(0, 193.5).y, 3.6535), Vector3.LEFT, Vector3.UP, 0.478); c.visibility_range_end = 30.0; var m: StandardMaterial3D = c.material_override; if m != null: m.emission_enabled = true; m.emission_texture = m.albedo_texture; m.emission_energy_multiplier = 0.30
	L.append(c); for e in L: B.add_child(e)
