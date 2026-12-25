class_name Ural
extends MachineKit
## Урал-4320-1912-60 с фургоном-мастерской и КМУ (ПРМ): наружная модель и кабина. Размеры — docs/measure/ural_prm.md
## (чертёж в пяти проекциях, заводской рисунок органов управления и панели приборов).
## Подвижное: колёса с поворотом передних, двери кабины, колонна КМУ, стрела, рукоять с выдвижной секцией — цилиндры по шарнирам.
const ZF := 2.95                     # мосты
const Z1 := -1.605
const Z2 := -3.005
const WY := 0.60
const WR := 0.615
const YV := 1.43                     # пол фургона
const VF := 1.02                     # фургон: перед и зад
const VB := -2.57
const FL := 1.27                     # пол кабины
const CZ := -4.42                    # ось КМУ
const HOOD := [[4.225, 0.462, 1.835], [4.200, 0.474, 1.880], [4.065, 0.500, 1.937], [3.818, 0.556, 2.005], [3.544, 0.622, 2.052], [3.270, 0.690, 2.082], [2.997, 0.760, 2.101], [2.668, 0.850, 2.113]]      # z, полуширина, верх
const TAIL := [Vector2(2.70, 1.649), Vector2(2.668, 1.649), Vector2(2.558, 1.635), Vector2(2.476, 1.594), Vector2(2.408, 1.526), Vector2(2.312, 1.375), Vector2(2.147, 1.101), Vector2(2.093, 0.992), Vector2(2.065, 0.882), Vector2(2.060, 0.827)]      # хвост крыла (z, y)
const ART := "res://assets/models/uraln/"
var v: AuxVehicle
var B: Node3D

func _node(nm: String, par: Node3D, pos: Vector3) -> Node3D:
	var n := Node3D.new(); n.name = nm; n.position = pos; par.add_child(n); v.parts[nm] = n; return n
func _flush(n: Node3D, nm: String) -> MeshInstance3D: var mi := k.build(n); mi.name = nm; k = Kit.new(); return mi
static func _s(sd: float, P: Array) -> PackedVector2Array:      # (z, y) → оси листа борта
	var R := PackedVector2Array(); for q: Vector2 in P: R.append(Vector2(-sd * q.x, q.y))
	return R
static func _x(sd: float, x: float) -> Transform3D: return sheet(Vector3(sd * x, 0, 0), Vector3(0, 0, -sd), Vector3.UP)
## Вертикальная стенка вдоль пути в плане P (x, z), наружу — вправо по ходу
func wall(m: String, P: Array, y0: float, y1: float, th: float) -> void:
	var R: Array = []; var n := P.size()
	for i in n:
		var t: Vector2 = P[mini(i + 1, n - 1)] - P[maxi(i - 1, 0)]; t = t.normalized(); var p: Vector2 = P[i]; var q := p + Vector2(t.y, -t.x) * th
		R.append(PackedVector3Array([Vector3(p.x, y0, p.y), Vector3(q.x, y0, q.y), Vector3(q.x, y1, q.y), Vector3(p.x, y1, p.y)]))
	loft(m, R)

static func build(a: AuxVehicle) -> void:
	var m := Ural.new(); m.v = a; m.mats(Color(0.90, 0.635, 0.16), Color(0.045, 0.047, 0.052))
	m.M["van"] = paint(Color(0.145, 0.315, 0.545)); m.M["crane"] = paint(Color(0.145, 0.315, 0.545)); m.M["alu"] = plain(Color(0.60, 0.61, 0.62), 0.38, 0.85); m.M["yel"] = plain(Color(0.88, 0.58, 0.03), 0.45); m.M["mat"] = plain(Color(0.040, 0.040, 0.042), 0.92)
	m.M["vinyl"] = plain(Color(0.035, 0.035, 0.038), 0.42, 0.0, 0.5); m.M["cloth"] = m.M["vinyl"]; m.M["plast"] = plain(Color(0.028, 0.029, 0.031), 0.50); m.M["dial"] = plain(Color(0.012, 0.012, 0.013), 0.35); m.M["head"] = plain(Color(0.52, 0.52, 0.50), 0.85); m.M["wood"] = plain(Color(0.30, 0.23, 0.15), 0.85)
	m.B = m._node("body", a, Vector3.ZERO)
	m._frame(); m._under(); m._flush(m.B, "ural_frame"); m._nose(); m._fenders(); m._shell(); m._flush(m.B, "ural_cab"); m._van(); m._bed(); m._flush(m.B, "ural_van"); m._cabin(); m._flush(m.B, "ural_cabin").visibility_range_end = 60.0
	for sd: float in [-1.0, 1.0]: m._door(sd)
	m._crane(); m._signs()
	m._wheel(); var w0 := m.k.build(null); m.k = Kit.new()
	for z: float in [ZF, Z1, Z2]:
		for x: float in [-1.0, 1.0]:
			var n := m._node("wheel_%s_%s" % [x, z], a, Vector3(x, WY, z)); var mi: MeshInstance3D = w0.duplicate(); mi.name = "ural_wheel"; n.add_child(mi); if x < 0.0: n.rotation.y = PI
			a.wheel_nodes.append([n, WY, false, n.rotation.y, 0.0, 5.25])
	w0.free(); a.wheelbase = 5.25; crane(a, 0.0, 47.0, -158.0, 0.0)
	var eye := Marker3D.new(); eye.name = "Eye"; eye.position = Vector3(0.48, FL + 1.12, 1.70); eye.rotation.y = PI; m.B.add_child(eye)

## Положение КМУ: slew — поворот колонны, °; b — подъём стрелы от горизонта, °; j — рукоять относительно стрелы, ° (0 — вытянута); ext — выдвижение, м
static func crane(a: AuxVehicle, slew: float, b: float, j: float, ext: float) -> void:
	(a.parts["crane_column"] as Node3D).rotation.y = deg_to_rad(slew); (a.parts["crane_boom"] as Node3D).rotation.x = -deg_to_rad(b); (a.parts["crane_jib"] as Node3D).rotation.x = -deg_to_rad(j); (a.parts["crane_ext"] as Node3D).position.z = clampf(ext, 0.0, 1.5)
	for c in a.cyls: c.update()

# ---------- рама и ходовая ----------
func _frame() -> void:
	for sd: float in [-1.0, 1.0]:
		rbx("dark", Vector3(0.012, 0.253, 9.08), Vector3(sd * 0.494, 1.003, -0.16), 0.004); for y: float in [0.882, 1.124]: rbx("dark", Vector3(0.085, 0.012, 9.08), Vector3(sd * 0.457, y, -0.16), 0.003)
		for i in 26: for y: float in [0.94, 1.065]: cyl("dark", Vector3(sd * 0.50, y, 4.20 - i * 0.345), Vector3(sd * 0.512, y, 4.20 - i * 0.345), 0.014, 6)
	for z: float in [3.55, 2.35, 1.25, -0.15, -1.45, Z1 - 0.70, -3.15, -4.60]: rbx("dark", Vector3(0.90, 0.20, 0.09), Vector3(0, 1.00, z), 0.01)
	# передний бампер — швеллер со скошенными концами, проушины, площадки перед крыльями
	wall("dark", [Vector2(-1.093, 4.375), Vector2(-1.050, 4.435), Vector2(1.050, 4.435), Vector2(1.093, 4.375)], 0.942, 1.134, -0.012); for y: float in [0.948, 1.128]: rbx("dark", Vector3(2.09, 0.012, 0.10), Vector3(0, y, 4.383), 0.003)
	for sd: float in [-1.0, 1.0]:
		rbx("dark", Vector3(0.10, 0.075, 0.13), Vector3(sd * 0.40, 1.170, 4.32), 0.02); tb("dark", bend([Vector3(sd * 0.40, 1.19, 4.30), Vector3(sd * 0.40, 1.275, 4.32), Vector3(sd * 0.40, 1.275, 4.42), Vector3(sd * 0.40, 1.20, 4.425)], 0.05), 0.026, 10)
		pan("dark", sheet(Vector3(0, 1.217, 0), Vector3.LEFT, Vector3.BACK), PackedVector2Array([Vector2(-sd * 0.50, 4.37), Vector2(-sd * 0.961, 4.37), Vector2(-sd * 0.961, 3.93), Vector2(-sd * 0.56, 3.93)]), [], 0.004)
		for i in 7: for j in 5: cyl("dark", Vector3(sd * (0.60 + j * 0.075), 1.217, 3.97 + i * 0.06), Vector3(sd * (0.60 + j * 0.075), 1.2205, 3.97 + i * 0.06), 0.011, 6)
		for x: float in [0.56, 0.93]: pan("dark", sheet(Vector3(sd * x, 0, 0), Vector3(0, 0, -1), Vector3.UP), PackedVector2Array([Vector2(-4.37, 1.13), Vector2(-3.95, 1.19), Vector2(-3.95, 1.215), Vector2(-4.37, 1.215)]), [], 0.006)
		cyl("dark", Vector3(sd * 0.85, 1.04, 4.435), Vector3(sd * 0.85, 1.04, 4.443), 0.016, 6)
	_axle(ZF, true); _axle(Z1); _axle(Z2)
	# передние рессоры с амортизаторами
	for sd: float in [-1.0, 1.0]:
		for i in 9:
			var l := 0.74 - i * 0.065; var P: Array = []
			for q in 9: var t := q / 4.0 - 1.0; P.append(Vector3(sd * 0.46, 0.800 - i * 0.013 + 0.075 * t * t * (l / 0.74) * (l / 0.74), ZF + 0.03 + t * l))
			for q in 8: bar("dark", P[q], P[q + 1], 0.075, 0.012)
		for dz: float in [-0.07, 0.13]: tb("steel", bend([Vector3(sd * 0.415, 0.60, ZF + dz), Vector3(sd * 0.415, 0.85, ZF + dz), Vector3(sd * 0.505, 0.85, ZF + dz), Vector3(sd * 0.505, 0.60, ZF + dz)], 0.03), 0.010, 8)
		rbx("dark", Vector3(0.10, 0.10, 0.10), Vector3(sd * 0.46, 0.86, ZF + 0.76), 0.02); rbx("dark", Vector3(0.10, 0.20, 0.10), Vector3(sd * 0.47, 0.79, ZF - 0.88), 0.03); cyl("steel", Vector3(sd * 0.40, 0.76, ZF - 0.92), Vector3(sd * 0.54, 0.76, ZF - 0.92), 0.022, 12)
		cyl("dark", Vector3(sd * 0.56, 0.62, ZF + 0.16), Vector3(sd * 0.56, 0.92, ZF + 0.36), 0.034, 14); cyl("dark", Vector3(sd * 0.56, 0.86, ZF + 0.32), Vector3(sd * 0.56, 1.06, ZF + 0.455), 0.044, 14)
	# балансирная подвеска тележки: рессоры, башмаки, штанги
	var zb := (Z1 + Z2) * 0.5; cyl("dark", Vector3(-0.72, 0.78, zb), Vector3(0.72, 0.78, zb), 0.062, 20)
	for sd: float in [-1.0, 1.0]:
		for i in 10: rbx("dark", Vector3(0.085, 0.016, 1.42 - i * 0.12), Vector3(sd * 0.60, 0.865 + i * 0.0165, zb), 0.004)
		rbx("dark", Vector3(0.20, 0.14, 0.24), Vector3(sd * 0.60, 0.795, zb), 0.03); turn("dark", Vector3(sd * 0.68, 0.78, zb), Vector3(sd * 0.75, 0.78, zb), [Vector2(0.11, 0.0), Vector2(0.11, 0.04), Vector2(0.09, 0.07), Vector2(0.0, 0.07)], 22); rbx("dark", Vector3(0.10, 0.22, 0.34), Vector3(sd * 0.50, 0.86, zb), 0.03)
		for s: float in [-1.0, 1.0]: tb("dark", [Vector3(sd * 0.44, 0.66, zb + s * 0.10), Vector3(sd * 0.44, 0.44, zb + s * 0.62)], 0.030, 12); rbx("dark", Vector3(0.11, 0.055, 0.14), Vector3(sd * 0.60, 0.832, zb + s * 0.70), 0.015)
	for s: float in [-1.0, 1.0]: tb("dark", [Vector3(0, 0.98, zb + s * 0.06), Vector3(0, 0.82, zb + s * 0.62)], 0.032, 12)

func _axle(z: float, front := false) -> void:
	turn("dark", Vector3(-0.80, WY, z), Vector3(0.80, WY, z), [Vector2(0.0, 0.0), Vector2(0.15, 0.0), Vector2(0.15, 0.05), Vector2(0.085, 0.08), Vector2(0.080, 0.50), Vector2(0.10, 0.58), Vector2(0.185, 0.68), Vector2(0.205, 0.80), Vector2(0.185, 0.92), Vector2(0.10, 1.02), Vector2(0.080, 1.10), Vector2(0.085, 1.52), Vector2(0.15, 1.55), Vector2(0.15, 1.60), Vector2(0.0, 1.60)], 24)
	var s := -1.0 if front else 1.0; turn("dark", Vector3(0, WY + 0.02, z + s * 0.12), Vector3(0, WY + 0.02, z + s * 0.44), [Vector2(0.17, 0.0), Vector2(0.155, 0.10), Vector2(0.10, 0.18), Vector2(0.085, 0.28), Vector2(0.06, 0.32), Vector2(0.0, 0.32)], 20); turn("dark", Vector3(0, WY, z - s * 0.16), Vector3(0, WY, z - s * 0.24), [Vector2(0.19, 0.0), Vector2(0.17, 0.04), Vector2(0.10, 0.075), Vector2(0.0, 0.08)], 20)
	for sd: float in [-1.0, 1.0]:
		turn("dark", Vector3(sd * 0.70, WY, z), Vector3(sd * 0.80, WY, z), [Vector2(0.21, 0.0), Vector2(0.21, 0.085), Vector2(0.19, 0.10), Vector2(0.0, 0.10)], 28)
		if front: var b := SphereMesh.new(); b.radius = 0.155; b.height = 0.31; b.radial_segments = 24; b.rings = 12; add("dark", b.get_mesh_arrays(), Transform3D(Basis.IDENTITY, Vector3(sd * 0.66, WY, z)))
	if front: tb("steel", [Vector3(-0.62, WY - 0.03, z - 0.24), Vector3(0.62, WY - 0.03, z - 0.24)], 0.026, 12); tb("steel", [Vector3(0.62, WY + 0.10, z + 0.16), Vector3(0.46, 0.86, z + 0.62)], 0.022, 10)

func _under() -> void:
	# двигатель, КПП, раздаточная коробка, карданные валы
	rbx("dark", Vector3(0.62, 0.52, 1.20), Vector3(0, 1.30, 3.28), 0.06); rbx("dark", Vector3(0.50, 0.24, 0.86), Vector3(0, 0.93, 3.30), 0.05); turn("dark", Vector3(0, 1.16, 2.68), Vector3(0, 1.10, 1.50), [Vector2(0.0, 0.0), Vector2(0.27, 0.0), Vector2(0.26, 0.24), Vector2(0.17, 0.34), Vector2(0.17, 0.86), Vector2(0.09, 0.92), Vector2(0.09, 1.10), Vector2(0.0, 1.10)], 20)
	rbx("dark", Vector3(0.44, 0.50, 0.34), Vector3(0, 0.88, 0.72), 0.06)
	for q: Array in [[Vector3(0, 0.80, 0.90), Vector3(0, WY + 0.03, ZF - 0.46)], [Vector3(0, 1.08, 1.42), Vector3(0, 1.02, 0.90)], [Vector3(0, 0.80, 0.54), Vector3(0, WY + 0.03, Z1 + 0.46)], [Vector3(0, WY + 0.05, Z1 - 0.18), Vector3(0, WY + 0.03, Z2 + 0.46)]]:
		tb("dark", q, 0.042, 14); for e: Vector3 in q: cyl("dark", e - Vector3(0, 0, 0.03), e + Vector3(0, 0, 0.03), 0.075, 16)
	# глушитель и труба
	turn("steel", Vector3(-0.56, 0.72, -0.55), Vector3(-0.56, 0.72, 0.42), [Vector2(0.0, 0.0), Vector2(0.06, 0.0), Vector2(0.145, 0.04), Vector2(0.145, 0.93), Vector2(0.06, 0.97), Vector2(0.0, 0.97)], 22); tb("steel", bend([Vector3(-0.30, 1.05, 2.70), Vector3(-0.36, 0.80, 2.20), Vector3(-0.40, 0.74, 1.10), Vector3(-0.56, 0.72, 0.60), Vector3(-0.56, 0.72, 0.40)], 0.16), 0.042, 12); tb("steel", bend([Vector3(-0.56, 0.72, -0.55), Vector3(-0.56, 0.72, -0.78), Vector3(-0.98, 0.70, -0.80)], 0.12), 0.040, 12)
	# бак слева на хомутах
	rbx("dark", Vector3(0.58, 0.43, 1.05), Vector3(0.87, 0.935, 0.675), 0.07); for z: float in [0.32, 1.03]: tb("steel", bend([Vector3(0.52, 1.17, z), Vector3(1.172, 1.17, z), Vector3(1.172, 0.70, z), Vector3(0.52, 0.70, z)], 0.07), 0.013, 6)
	turn("dark", Vector3(0.98, 1.14, 0.84), Vector3(1.04, 1.24, 0.84), [Vector2(0.062, 0.0), Vector2(0.062, 0.06), Vector2(0.072, 0.065), Vector2(0.072, 0.09), Vector2(0.0, 0.10)], 20)
	# справа: ящик АКБ со ступенями, ресиверы, ящик инструмента; слева подножка
	rbx("dark", Vector3(0.36, 0.378, 0.582), Vector3(-0.99, 0.897, 1.768), 0.02); for a: Array in [[0.0, 1.0], [1.0, 0.0]]: bar("dark", Vector3(-1.172, lerpf(0.74, 1.06, a[0]), 1.50), Vector3(-1.172, lerpf(0.74, 1.06, a[1]), 2.035), 0.004, 0.020)
	tb("black", bend([Vector3(-1.172, 0.91, 1.72), Vector3(-1.195, 0.91, 1.72), Vector3(-1.195, 0.91, 1.82), Vector3(-1.172, 0.91, 1.82)], 0.015), 0.006, 6)
	for sd: float in [-1.0, 1.0]:
		var ys := 0.648 if sd > 0.0 else 0.545; for z: float in [1.68, 1.95]: rbx("dark", Vector3(0.05, 0.215, 0.018), Vector3(sd * 1.06, ys + 0.095, z), 0.004)
		rbx("dark", Vector3(0.17, 0.045, 0.345), Vector3(sd * 1.09, ys, 1.815), 0.008); for i in 9: bar("steel", Vector3(sd * 1.02, ys + 0.024, 1.665 + i * 0.0375), Vector3(sd * 1.165, ys + 0.024, 1.665 + i * 0.0375), 0.006, 0.005)
	for y: float in [0.80, 1.02]:
		turn("dark", Vector3(-0.82, y, -0.10), Vector3(-0.82, y, 0.52), [Vector2(0.0, 0.0), Vector2(0.06, 0.01), Vector2(0.105, 0.05), Vector2(0.105, 0.57), Vector2(0.06, 0.61), Vector2(0.0, 0.62)], 22); for z: float in [0.03, 0.40]: turn("steel", Vector3(-0.82, y, z), Vector3(-0.82, y, z + 0.025), [Vector2(0.106, 0.0), Vector2(0.109, 0.002), Vector2(0.109, 0.023), Vector2(0.106, 0.025)], 22)
	rbx("dark", Vector3(0.50, 0.44, 0.66), Vector3(-0.90, 0.95, 0.98), 0.02); rbx("dark", Vector3(0.012, 0.36, 0.56), Vector3(-1.153, 0.95, 0.98), 0.005); for z: float in [0.80, 1.16]: rbx("steel", Vector3(0.018, 0.05, 0.035), Vector3(-1.162, 1.08, z), 0.004)
	# крылья тележки с брызговиками
	for sd: float in [-1.0, 1.0]:
		var x0 := 0.785 if sd > 0.0 else -1.225; strip("plast", [Vector2(-3.78, 0.72), Vector2(-3.72, 1.10), Vector2(-3.56, 1.285), Vector2(-3.34, 1.345), Vector2(-1.27, 1.345), Vector2(-1.05, 1.285), Vector2(-0.89, 1.10), Vector2(-0.83, 0.72)], x0, x0 + 0.44, 0.012)
		pan("rubber", sheet(Vector3(0, 0, -3.80), Vector3.LEFT, Vector3.UP), rrect(minf(-x0, -x0 - 0.44), 0.33, maxf(-x0, -x0 - 0.44), 0.78, 0.02), [], 0.010); for z: float in [-3.62, -2.305, -0.99]: tb("dark", [Vector3(sd * 0.48, 1.05, z), Vector3(sd * 1.10, 1.24 if absf(z + 2.305) > 1.0 else 1.335, z)], 0.018, 8)

# ---------- оперение ----------
static func _hr(q: Array, up := 0.0, wk := 1.0) -> PackedVector3Array:
	var z: float = q[0]; var w: float = q[1] * wk; var y: float = q[2]; var h := y - 1.807; var P := PackedVector3Array([Vector3(w, 1.807 + up, z)])
	for t: Array in [[0.992, 0.30], [0.965, 0.55], [0.91, 0.72], [0.82, 0.83], [0.62, 0.92], [0.34, 0.98], [0.0, 1.0], [-0.34, 0.98], [-0.62, 0.92], [-0.82, 0.83], [-0.91, 0.72], [-0.965, 0.55], [-0.992, 0.30]]: P.append(Vector3(w * t[0], 1.807 + h * t[1] + up, z))
	P.append(Vector3(-w, 1.807 + up, z)); return P
func _nose() -> void:
	var R: Array = []; for q in HOOD: R.append(_hr(q))
	loft("body", R); tb("black", Array(_hr([2.662, 0.851, 2.114])), 0.0035, 6)
	# выштамповка на капоте: клин от облицовки к кабине
	var C: Array = []
	for q: Array in [[4.205, 0.118, 1.868], [4.10, 0.124, 1.932], [3.818, 0.148, 2.012], [3.544, 0.170, 2.059], [3.270, 0.192, 2.089], [2.997, 0.215, 2.104], [2.70, 0.236, 2.108]]: C.append(PackedVector3Array([Vector3(q[1] + 0.022, q[2] - 0.025, q[0]), Vector3(q[1], q[2] + 0.010, q[0]), Vector3(-q[1], q[2] + 0.010, q[0]), Vector3(-q[1] - 0.022, q[2] - 0.025, q[0])]))
	loft("body", C)
	for sd: float in [-1.0, 1.0]:
		# боковина моторного отсека с жабрами
		var a := Vector3(sd * 0.846, 0, 2.668); var b := Vector3(sd * 0.488, 0, 4.18); var u := (a - b).normalized() * sd; var L := a.distance_to(b); var X := sheet(b if sd > 0.0 else a, u, Vector3.UP); pan("body", X, PackedVector2Array([Vector2(0, 1.20), Vector2(L, 1.20), Vector2(L, 1.806), Vector2(0, 1.806)]), [], 0.012)
		for i in 9:
			var t := (3.640 - i * 0.0986 - 4.18) / (2.668 - 4.18); var c := b.lerp(a, t); var n := X.basis.z; var G := Transform3D(X.basis, c + Vector3(0, 1.733, 0)); var F0 := F; F = F0 * G; var s := sd
			strip("body", [Vector2(0.000, 0.056), Vector2(0.026, 0.050), Vector2(0.030, 0.030), Vector2(0.030, -0.030), Vector2(0.026, -0.050), Vector2(0.000, -0.056)], -0.030, 0.030, 0.004); bx("black", Vector3(0.005, 0.094, 0.025), Vector3(s * 0.0315, 0, 0.0130)); F = F0
		tb("steel", [b.lerp(a, 0.17) + Vector3(sd * 0.018, 1.86, 0), b.lerp(a, 0.17) + Vector3(sd * 0.018, 1.71, 0)], 0.008, 8); for y: float in [1.86, 1.71]: turn("rubber", b.lerp(a, 0.17) + Vector3(sd * 0.018, y - 0.012, 0), b.lerp(a, 0.17) + Vector3(sd * 0.018, y + 0.012, 0), [Vector2(0.0, 0.0), Vector2(0.018, 0.004), Vector2(0.018, 0.020), Vector2(0.0, 0.024)], 12)
		# скруглённые бока облицовки
		wall("body", [Vector2(sd * 0.488, 4.17), Vector2(sd * 0.497, 4.215), Vector2(sd * 0.495, 4.255), Vector2(sd * 0.478, 4.285), Vector2(sd * 0.446, 4.302)], 1.219, 1.806, -sd * 0.014)
	# облицовка: лист с проёмом, рёбра, сердцевина радиатора
	var N := sheet(Vector3(0, 0, 4.304), Vector3.RIGHT, Vector3.UP); for r: Rect2 in [Rect2(-0.449, 1.752, 0.898, 0.054), Rect2(-0.449, 1.219, 0.898, 0.141), Rect2(-0.449, 1.360, 0.048, 0.392), Rect2(0.401, 1.360, 0.048, 0.392)]: pan("body", N, PackedVector2Array([r.position, Vector2(r.end.x, r.position.y), r.end, Vector2(r.position.x, r.end.y)]), [], 0.014)
	for i in 8: rbx("body", Vector3(0.031, 0.394, 0.045), Vector3((i - 3.5) * 0.0925, 1.556, 4.283), 0.004)
	pan("black", N.translated_local(Vector3(0, 0, -0.075)), rrect(-0.43, 1.33, 0.43, 1.78, 0.02), [], 0.006)
	for i in 34: bar("black", Vector3(-0.405 + i * 0.0245, 1.345, 4.240), Vector3(-0.405 + i * 0.0245, 1.765, 4.240), 0.004, 0.012)
	for i in 10: var x := (i - 4.5) * 0.0925; tb("body", bend([Vector3(x, 1.766, 4.300), Vector3(x, 1.752, 4.316), Vector3(x, 1.360, 4.316), Vector3(x, 1.346, 4.300)], 0.012), 0.0135, 8)      # выпуклые рёбра между прорезями
	for x: float in [-0.262, -0.175, -0.044, 0.044, 0.175, 0.262]: pan("black", N.translated_local(Vector3(x, 1.288, 0.002)), rrect(-0.036, -0.015, 0.036, 0.015, 0.014), [], 0.002)
	rbx("body", Vector3(0.88, 0.05, 0.10), Vector3(0, 1.195, 4.25), 0.015); for x: float in [-0.372, 0.0, 0.372]: rbx("steel", Vector3(0.06, 0.018, 0.02), Vector3(x, 1.798, 4.312), 0.005)
	# воздухоочиститель справа: корпус, заборник, гофр, колено в боковину
	var A := Vector3(-0.905, 1.833, 2.82); var E := Vector3(-0.955, 1.833, 3.262); turn("black", A, E, [Vector2(0.0, 0.0), Vector2(0.125, 0.0), Vector2(0.158, 0.02), Vector2(0.158, 0.225), Vector2(0.165, 0.228), Vector2(0.165, 0.245), Vector2(0.158, 0.248), Vector2(0.158, 0.275), Vector2(0.165, 0.278), Vector2(0.165, 0.295), Vector2(0.158, 0.30), Vector2(0.158, 0.405), Vector2(0.140, 0.435), Vector2(0.075, 0.440), Vector2(0.070, 0.425), Vector2(0.0, 0.425)], 36)
	turn("black", Vector3(-0.918, 1.94, 2.965), Vector3(-0.918, 2.25, 2.965), [Vector2(0.0, 0.0), Vector2(0.078, 0.0), Vector2(0.078, 0.145), Vector2(0.100, 0.165), Vector2(0.100, 0.185), Vector2(0.092, 0.19), Vector2(0.100, 0.20), Vector2(0.100, 0.27), Vector2(0.085, 0.305), Vector2(0.0, 0.31)], 28)
	tb("black", bend([Vector3(-0.905, 1.850, 2.84), Vector3(-0.900, 1.880, 2.58), Vector3(-0.985, 1.885, 2.42), Vector3(-0.90, 1.885, 2.385)], 0.10, 8), 0.062, 16); for i in 5: turn("rubber", Vector3(-0.903, 1.858 + i * 0.003, 2.72 - i * 0.018), Vector3(-0.903, 1.858 + i * 0.003, 2.708 - i * 0.018), [Vector2(0.062, 0.0), Vector2(0.076, 0.004), Vector2(0.076, 0.008), Vector2(0.062, 0.012)], 20)
	for z: float in [2.86, 3.14]: tb("black", bend([Vector3(-0.74, 1.655, z), Vector3(-1.08, 1.655, z), Vector3(-1.09, 1.833, z), Vector3(-0.93, 1.997, z), Vector3(-0.76, 1.833, z)], 0.10), 0.010, 6)

func _fenders() -> void:
	for sd: float in [-1.0, 1.0]:
		# верх крыла: лист в плане со скруглённым передним углом, отбортовка по кромке
		var O := rpoly([Vector2(-sd * 0.55, 3.936), Vector2(-sd * 1.030, 3.936), Vector2(-sd * 1.194, 3.366), Vector2(-sd * 1.194, 2.66), Vector2(-sd * 0.80, 2.66)], 0.055); pan("body", sheet(Vector3(0, 1.649, 0), Vector3.LEFT, Vector3.BACK), O, [], 0.010)
		wall("body", [Vector2(sd * 0.50, 3.936), Vector2(sd * 0.985, 3.936), Vector2(sd * 1.018, 3.925), Vector2(sd * 1.042, 3.888), Vector2(sd * 1.194, 3.366), Vector2(sd * 1.194, 2.66)], 1.578, 1.649, sd * 0.010)
		var x0 := minf(sd * 0.935, sd * 1.194); strip("body", TAIL, x0, x0 + 0.259, 0.012)      # хвост крыла до подножки
		var P: Array = TAIL.duplicate(); var Q: Array = []
		for i in TAIL.size():
			var t: Vector2 = (TAIL[mini(i + 1, TAIL.size() - 1)] - TAIL[maxi(i - 1, 0)]).normalized(); Q.append((TAIL[i] as Vector2) + Vector2(-t.y, t.x) * -0.0 + Vector2(t.y, -t.x) * -0.0 + Vector2(-t.y, t.x).normalized() * 0.068 * (1.0 if Vector2(-t.y, t.x).dot(Vector2(0.7, -0.7)) > 0.0 else -1.0))
		Q.reverse(); P.append_array(Q); pan("body", _x(sd, 1.194), _s(sd, P), [], 0.010)
		# передняя стенка крыла с фарой
		pan("body", sheet(Vector3(0, 0, 3.800), Vector3.RIGHT, Vector3.UP), PackedVector2Array([Vector2(sd * 0.50, 1.217), Vector2(sd * 0.849, 1.217), Vector2(sd * 1.003, 1.436), Vector2(sd * 1.003, 1.645), Vector2(sd * 0.50, 1.645)]), [], 0.012)
		turn("body", Vector3(sd * 0.757, 1.410, 3.795), Vector3(sd * 0.757, 1.410, 3.86), [Vector2(0.128, 0.0), Vector2(0.116, 0.030), Vector2(0.108, 0.052), Vector2(0.100, 0.055)], 32); turn("chrome", Vector3(sd * 0.757, 1.410, 3.83), Vector3(sd * 0.757, 1.410, 3.87), [Vector2(0.104, 0.0), Vector2(0.104, 0.024), Vector2(0.090, 0.030), Vector2(0.088, 0.020)], 32); reflector(Vector3(sd * 0.757, 1.410, 3.862), Vector3(0, 0, 1), 0.089)
		turn("black", Vector3(sd * 0.917, 1.515, 3.80), Vector3(sd * 0.917, 1.515, 3.84), [Vector2(0.060, 0.0), Vector2(0.060, 0.022), Vector2(0.052, 0.028)], 24); cyl("amber", Vector3(sd * 0.917, 1.515, 3.81), Vector3(sd * 0.917, 1.515, 3.836), 0.052, 24)
		turn("amber", Vector3(sd * 1.134, 1.649, 2.736), Vector3(sd * 1.134, 1.70, 2.736), [Vector2(0.036, 0.0), Vector2(0.034, 0.016), Vector2(0.026, 0.044), Vector2(0.0, 0.050)], 18)
		# арка: внутренний фартук и подкосы
		var X := _x(sd, 0.585); pan("dark", X, _s(sd, [Vector2(3.79, 1.12), Vector2(3.79, 1.64), Vector2(2.66, 1.64), Vector2(2.42, 1.50), Vector2(2.22, 1.10), Vector2(2.75, 1.10), Vector2(2.86, 1.26), Vector2(3.40, 1.26), Vector2(3.52, 1.12)]), [], 0.006)
		pan("body", _x(sd, 1.03), _s(sd, [Vector2(2.24, 1.189), Vector2(1.49, 1.189), Vector2(1.49, 0.830), Vector2(2.055, 0.830), Vector2(2.09, 0.99), Vector2(2.14, 1.09)]), [], 0.10); rbx("body", Vector3(0.022, 0.108, 0.565), Vector3(sd * 1.036, 0.882, 1.775), 0.008); for y: float in [1.150, 1.085, 1.005]: tb("body", [Vector3(sd * 1.030, y, 1.60), Vector3(sd * 1.030, y, 1.99)], 0.0055, 6)

# ---------- кабина ----------
const DX := [0.942, 0.994]           # полуширина у передней и задней кромки двери
static func _dx(sd: float, y0 := 0.0, tilt := 0.0) -> Transform3D:      # плоскость двери: начало у задней (sd>0 — передней) кромки
	var a := Vector3(sd * DX[0], y0, 2.290); var b := Vector3(sd * DX[1], y0, 1.490); return sheet(a if sd > 0.0 else b, (b - a) * sd, Vector3(-sd * tilt, 1.0, 0))
static func _dz(sd: float, P: Array) -> PackedVector2Array:            # (z, y) → плоскость двери
	var R := PackedVector2Array(); for q: Vector2 in P: R.append(Vector2((2.290 - q.x) if sd > 0.0 else (q.x - 1.490), q.y))
	return R
func _shell() -> void:
	# щит перед стеклом
	var W: Array = []
	for q: Array in [[2.655, 0.850, 2.113], [2.52, 0.888, 2.117], [2.455, 0.905, 2.105]]: W.append(_hr(q))
	loft("body", W); rbx("black", Vector3(0.30, 0.012, 0.075), Vector3(0, 2.119, 2.585), 0.005); for i in 9: bx("dark", Vector3(0.012, 0.006, 0.060), Vector3(-0.13 + i * 0.0325, 2.126, 2.585))
	for sd: float in [-1.0, 1.0]:
		var a := Vector3(sd * 0.850, 0, 2.668); var b := Vector3(sd * 0.940, 0, 2.300); var X := sheet(a if sd > 0.0 else b, (b - a) * sd, Vector3.UP); var L := a.distance_to(b)
		pan("body", X, PackedVector2Array([Vector2(0, 1.20), Vector2(L, 1.20), Vector2(L, 2.10), Vector2(0, 1.98)]) if sd > 0.0 else PackedVector2Array([Vector2(0, 1.20), Vector2(L, 1.20), Vector2(L, 1.98), Vector2(0, 2.10)]), [], 0.016)
		# половина ветрового стекла: рама, стекло, угловое стекло
		var P := [Vector3(sd * 0.022, 2.142, 2.500), Vector3(sd * 0.752, 2.128, 2.462), Vector3(sd * 0.735, 2.566, 2.308), Vector3(sd * 0.022, 2.592, 2.350)]; if sd < 0.0: P = [P[1], P[0], P[3], P[2]]
		quad("glass", P); _seal(P, 0.016)
		var Q := [Vector3(sd * 0.790, 2.126, 2.440), Vector3(sd * 0.912, 2.120, 2.325), Vector3(sd * 0.878, 2.548, 2.196), Vector3(sd * 0.770, 2.560, 2.290)]; if sd < 0.0: Q = [Q[1], Q[0], Q[3], Q[2]]
		quad("glass", Q); _seal(Q, 0.012)
		_rail([Vector3(sd * 0.771, 2.10, 2.460), Vector3(sd * 0.752, 2.60, 2.292)], 0.036, 0.034); _rail([Vector3(sd * 0.932, 2.07, 2.318), Vector3(sd * 0.928, 2.14, 2.302), Vector3(sd * 0.900, 2.60, 2.172)], 0.052, 0.050)      # средняя и передняя стойки
		_rail([Vector3(0, 2.116, 2.505), Vector3(sd * 0.76, 2.104, 2.468), Vector3(sd * 0.93, 2.095, 2.322)], 0.034, 0.050); _rail([Vector3(0, 2.617, 2.350), Vector3(sd * 0.74, 2.590, 2.302), Vector3(sd * 0.895, 2.572, 2.186)], 0.050, 0.046)
		# за дверью: задняя стойка и угол
		var ys := [1.189, 1.24, 1.60, 2.02, 2.585]; var R: Array = []
		for i in 5:
			var y: float = ys[i]; var zb: float = [1.385, 1.340, 1.307, 1.326, 1.367][i]; var dx: float = [0.0, 0.0, 0.0, 0.0, -0.038][i]; var P2 := PackedVector3Array(); var c := [Vector2(0.996 + dx, 1.484), Vector2(1.000 + dx, zb + 0.10), Vector2(0.980 + dx, zb + 0.045), Vector2(0.940 + dx, zb + 0.012), Vector2(0.88 + dx, zb), Vector2(0.88 + dx, zb + 0.030), Vector2(0.925 + dx, zb + 0.045), Vector2(0.952 + dx, zb + 0.085), Vector2(0.955 + dx, 1.484)]
			for q: Vector2 in c: P2.append(Vector3(sd * q.x, y, q.y))
			R.append(P2)
		loft("body", R)
		tb("black", bend([Vector3(sd * 0.998, 2.02, 1.415), Vector3(sd * 1.055, 1.99, 1.405), Vector3(sd * 1.055, 1.79, 1.405), Vector3(sd * 1.000, 1.76, 1.415)], 0.03), 0.011, 10)
		_rail([Vector3(sd * 0.915, 2.582, 2.21), Vector3(sd * 0.955, 2.582, 1.48)], 0.036, 0.040); rbx("body", Vector3(0.05, 0.045, 0.80), Vector3(sd * 0.945, 1.190, 1.89), 0.01)      # верх и порог проёма
		# зеркало на рамке
		tb("black", bend([Vector3(sd * 0.925, 2.594, 2.24), Vector3(sd * 1.12, 2.575, 2.12), Vector3(sd * 1.236, 2.50, 2.06), Vector3(sd * 1.236, 2.17, 2.06), Vector3(sd * 1.14, 2.10, 2.13), Vector3(sd * 0.955, 2.06, 2.29)], 0.07), 0.009, 10)
		mir(Vector3(sd * 1.236, 2.342, 2.075), Vector3(0.48, FL + 1.12, 1.70), 0.158, 0.355, 0.045, Vector3(sd * 0.03, -0.05, -1))
		# щётка
		var h := Vector3(-0.24 if sd < 0.0 else 0.50, 2.121, 2.500 if sd < 0.0 else 2.486); cyl("black", h, h + Vector3(0, 0.03, 0.012), 0.013, 12); tb("black", [h + Vector3(0, 0.028, 0.012), h + Vector3(0.13, 0.155, -0.025)], 0.0055, 6); bar("black", h + Vector3(0.04, 0.045, 0.005), h + Vector3(0.26, 0.285, -0.075), 0.010, 0.010)
	_rail([Vector3(0, 2.115, 2.512), Vector3(0, 2.612, 2.354)], 0.046, 0.030)      # средняя стойка между половинами стекла
	# задняя стенка, крыша с козырьком
	for q: Array in [[1.189, 1.60, 1.385, 1.307], [1.60, 2.02, 1.307, 1.326], [2.02, 2.585, 1.326, 1.367]]: pan("body", sheet(Vector3(0, q[0], q[2]), Vector3.LEFT, Vector3(0, q[1] - q[0], q[3] - q[2])), PackedVector2Array([Vector2(-0.885, 0), Vector2(0.885, 0), Vector2(0.885, Vector2(q[1] - q[0], q[3] - q[2]).length()), Vector2(-0.885, Vector2(q[1] - q[0], q[3] - q[2]).length())]), [], 0.02)
	var T: Array = []
	for q: Array in [[1.350, 2.578, 0.80, 0.015], [1.367, 2.594, 0.885, 0.030], [1.490, 2.664, 0.930, 0.085], [1.654, 2.712, 0.945, 0.130], [1.901, 2.731, 0.945, 0.148], [2.175, 2.717, 0.930, 0.135], [2.312, 2.690, 0.90, 0.105], [2.421, 2.644, 0.84, 0.045], [2.440, 2.630, 0.80, 0.020]]: T.append(_rr(q[0], q[1], q[2], q[3]))
	loft("body", T); pan("dark", sheet(Vector3(0, 2.745, 1.875), Vector3.LEFT, Vector3.BACK), rrect(-0.146, -0.094, 0.146, 0.094, 0.02), [], 0.02); rbx("body", Vector3(0.30, 0.03, 0.20), Vector3(0, 2.728, 1.875), 0.008)
	for x: float in [-0.25, 0.0, 0.25]: turn("amber", Vector3(x, 2.700, 2.262), Vector3(x, 2.756, 2.262), [Vector2(0.050, 0.0), Vector2(0.046, 0.020), Vector2(0.030, 0.050), Vector2(0.0, 0.056)], 18)
	turn("black", Vector3(0.36, 2.700, 1.72), Vector3(0.36, 2.745, 1.72), [Vector2(0.0, 0.0), Vector2(0.095, 0.0), Vector2(0.095, 0.035), Vector2(0.085, 0.045), Vector2(0.0, 0.045)], 24); turn("amber", Vector3(0.36, 2.742, 1.72), Vector3(0.36, 2.875, 1.72), [Vector2(0.084, 0.0), Vector2(0.080, 0.05), Vector2(0.068, 0.118), Vector2(0.055, 0.130), Vector2(0.0, 0.133)], 24)
	# фара-прожектор слева
	tb("black", bend([Vector3(0.93, 1.97, 2.40), Vector3(0.99, 1.99, 2.42), Vector3(0.99, 2.05, 2.42)], 0.02), 0.010, 8); lamp(Vector3(0.992, 2.111, 2.475), Vector3(0, -0.04, 1.0), 0.073)
	tb("black", [Vector3(-0.80, 2.60, 1.62), Vector3(-0.80, 3.45, 1.50)], 0.0025, 5); cyl("black", Vector3(-0.80, 2.60, 1.62), Vector3(-0.80, 2.70, 1.606), 0.008, 8)
static func _rr(z: float, y: float, w: float, h: float) -> PackedVector3Array:      # поперечник крыши: борт, скругление, пологий верх
	var P := PackedVector3Array(); var y0 := y - h
	for t: Array in [[1.0, 0.0], [0.995, 0.22], [0.965, 0.50], [0.90, 0.74], [0.75, 0.90], [0.42, 0.98], [0.0, 1.0], [-0.42, 0.98], [-0.75, 0.90], [-0.90, 0.74], [-0.965, 0.50], [-0.995, 0.22], [-1.0, 0.0]]: P.append(Vector3(w * t[0], y0 + h * t[1], z))
	return P
func _seal(P: Array, r: float) -> void: tb("rubber", P + [P[0], (P[0] as Vector3).lerp(P[1], 0.02)], r, 8, false)
## Стойка кузова: гнутый короб w × d по точкам
func _rail(P: Array, w: float, d: float) -> void:
	for i in P.size() - 1:
		var a: Vector3 = P[i]; var b: Vector3 = P[i + 1]; if a.x < b.x and absf(a.x - b.x) > absf(a.y - b.y): var t := a; a = b; b = t
		bar("body", a, b, w, d)
	for i in range(1, P.size() - 1): var s := SphereMesh.new(); s.radius = minf(w, d) * 0.56; s.height = s.radius * 2.0; s.radial_segments = 14; s.rings = 8; add("body", s.get_mesh_arrays(), Transform3D(Basis.IDENTITY, P[i]))

func _door(sd: float) -> void:
	var hinge := Vector3(sd * DX[0], 0, 2.290); var n := _node("door_fl" if sd > 0.0 else "door_fr", B, hinge); F = Transform3D(Basis.IDENTITY, -hinge)
	var X := _dx(sd); var low := _dz(sd, [Vector2(2.286, 1.200), Vector2(1.530, 1.200), Vector2(1.494, 1.250), Vector2(1.494, 2.075), Vector2(2.286, 2.075)]); pan("body", X.translated_local(Vector3(0, 0, 0.002)), low, [], 0.030, "liner")
	var U := _dx(sd, 2.060, 0.075); var hole := rpoly(Array(_dz(sd, [Vector2(2.243, 0.045), Vector2(1.567, 0.045), Vector2(1.567, 0.470), Vector2(2.118, 0.470)])), 0.05); pan("body", U.translated_local(Vector3(0, 0, 0.002)), rpoly(Array(_dz(sd, [Vector2(2.284, 0.0), Vector2(1.496, 0.0), Vector2(1.496, 0.512), Vector2(2.158, 0.512)])), 0.03), [hole], 0.034); pane(U, hole, -0.016, "glass", 0.011)
	var d0 := U * Vector3(_dz(sd, [Vector2(2.005, 0.0)])[0].x, 0.045, -0.014); var d1 := U * Vector3(_dz(sd, [Vector2(2.005, 0.0)])[0].x, 0.470, -0.014); bar("black", d0, d1, 0.016, 0.020)
	for y: float in [1.95, 1.463]: rbx("body", Vector3(0.022, 0.085, 0.050), Vector3(sd * (DX[0] + 0.012), y, 2.276), 0.006); cyl("dark", Vector3(sd * (DX[0] + 0.022), y - 0.048, 2.288), Vector3(sd * (DX[0] + 0.022), y + 0.048, 2.288), 0.010, 12)
	var c := X * Vector3(_dz(sd, [Vector2(1.548, 0.0)])[0].x, 1.882, 0.0); turn("black", c, c + X.basis.z * 0.022, [Vector2(0.030, 0.0), Vector2(0.026, 0.018), Vector2(0.0, 0.022)], 18); bar("black", c + X.basis.z * 0.030, c + X.basis.z * 0.034 + Vector3(0, -0.006, 0.150), 0.016, 0.020)
	var q0 := X * Vector3(_dz(sd, [Vector2(2.27, 0.0)])[0].x, 1.819, 0.003); var q1 := X * Vector3(_dz(sd, [Vector2(1.51, 0.0)])[0].x, 1.819, 0.003); tb("body", [q0, q1], 0.0045, 6)      # подштамповка
	# обивка: чёрный стёганый лист, ручка, стеклоподъёмник
	var H := _dz(sd, [Vector2(2.21, 1.32), Vector2(1.56, 1.32), Vector2(1.56, 1.98), Vector2(2.21, 1.98)]); pan("vinyl", X.translated_local(Vector3(0, 0, -0.029)), rpoly(Array(H), 0.04), [], 0.012)
	for i in 5: var y := 1.44 + i * 0.105; tb("vinyl", [X * Vector3(_dz(sd, [Vector2(2.20, y)])[0].x, y, -0.041), X * Vector3(_dz(sd, [Vector2(1.57, y)])[0].x, y, -0.041)], 0.005, 6)
	var w := X * Vector3(_dz(sd, [Vector2(1.90, 0.0)])[0].x, 1.80, -0.042); turn("plast", w, w - X.basis.z * 0.020, [Vector2(0.032, 0.0), Vector2(0.028, 0.016), Vector2(0.0, 0.020)], 18); bar("steel", w - X.basis.z * 0.022, w - X.basis.z * 0.030 + Vector3(0, -0.075, 0.05), 0.012, 0.006); cyl("plast", w - X.basis.z * 0.028 + Vector3(0, -0.075, 0.05), w - X.basis.z * 0.065 + Vector3(0, -0.075, 0.05), 0.013, 12)
	tb("plast", bend([X * Vector3(_dz(sd, [Vector2(2.13, 0.0)])[0].x, 1.93, -0.040), X * Vector3(_dz(sd, [Vector2(2.13, 0.0)])[0].x, 1.93, -0.080), X * Vector3(_dz(sd, [Vector2(1.99, 0.0)])[0].x, 1.93, -0.080), X * Vector3(_dz(sd, [Vector2(1.99, 0.0)])[0].x, 1.93, -0.040)], 0.02), 0.010, 8)
	_flush(n, "ural_door"); F = Transform3D.IDENTITY

# ---------- салон ----------
func _dial(X: Transform3D, x: float, y: float, r: float, val: float) -> void:      # чёрная шкала, белые деления, чёрный ободок
	var w = M["white"]; var b = M["black"]; var c = M["chrome"]; var rd = M["red"]; M["white"] = M["dial"]; M["black"] = w; M["chrome"] = M["plast"]; M["red"] = w; gauge(X, Vector2(x, y), r, val); M["white"] = w; M["black"] = b; M["chrome"] = c; M["red"] = rd
func _cabin() -> void:
	# пол, моторный щит, задняя стенка, потолок
	rbx("mat", Vector3(1.82, 0.03, 1.12), Vector3(0, FL - 0.015, 1.91), 0.004); for i in 44: bx("mat", Vector3(0.012, 0.006, 0.74), Vector3(-0.86 + i * 0.040, FL + 0.002, 2.09))
	pan("liner", sheet(Vector3(0, 0, 2.545), Vector3.LEFT, Vector3.UP), PackedVector2Array([Vector2(-0.84, 1.24), Vector2(0.84, 1.24), Vector2(0.84, 2.06), Vector2(-0.84, 2.06)]), [], 0.02); rbx("mat", Vector3(1.68, 0.022, 0.22), Vector3(0, FL + 0.055, 2.475), 0.004, Vector3(-0.75, 0, 0))
	for sd: float in [-1.0, 1.0]: pan("liner", sheet(Vector3(sd * 0.840, 0, 0), Vector3(0, 0, sd), Vector3.UP), PackedVector2Array([Vector2(sd * 2.29, 1.24), Vector2(sd * 2.55, 1.24), Vector2(sd * 2.55, 2.06), Vector2(sd * 2.29, 2.06)]), [], 0.01)
	pan("head", sheet(Vector3(0, 0, 1.400), Vector3.RIGHT, Vector3.UP), rrect(-0.89, 1.27, 0.89, 2.56, 0.05), [], 0.006); pan("head", sheet(Vector3(0, 2.578, 1.86), Vector3.LEFT, Vector3.FORWARD), rrect(-0.88, -0.46, 0.88, 0.46, 0.06), [], 0.004)
	for x: float in [-0.44, 0.0, 0.44]: tb("head", [Vector3(x, 1.32, 1.408), Vector3(x, 2.53, 1.408)], 0.007, 6)
	for x: float in [0.44, -0.44]: rbx("vinyl", Vector3(0.44, 0.150, 0.018), Vector3(x, 2.581, 2.205), 0.008, Vector3(-1.46, 0, 0)); tb("black", [Vector3(x - 0.20, 2.580, 2.285), Vector3(x + 0.20, 2.580, 2.285)], 0.006, 6)
	turn("white", Vector3(0, 2.574, 1.80), Vector3(0, 2.550, 1.80), [Vector2(0.075, 0.0), Vector2(0.068, 0.014), Vector2(0.0, 0.024)], 22)
	# панель: металл кабины, гнутый профиль
	strip("body", [Vector2(2.505, 2.098), Vector2(2.40, 2.100), Vector2(2.335, 2.092), Vector2(2.300, 2.070), Vector2(2.290, 2.035), Vector2(2.265, 1.780), Vector2(2.262, 1.715), Vector2(2.278, 1.700)], -0.90, 0.90, 0.012)
	var X := sheet(Vector3(0.835, 1.792, 2.258), Vector3.LEFT, Vector3(0, 0.995, 0.098)); var kx := 0.00104      # начало — левый нижний угол щитка; 1 пкс рис. 2 = 1,04 мм
	pan("plast", X.translated_local(Vector3(0, 0, 0.018)), rpoly([Vector2(0, -0.008), Vector2(0.775, -0.008), Vector2(0.775, 0.268), Vector2(0.06, 0.268), Vector2(0.0, 0.215)], 0.030), [], 0.030)
	var Y := X.translated_local(Vector3(0, 0, 0.0185)); var pt := func(px: float, py: float) -> Vector2: return Vector2((px - 172.0) * kx, (925.0 - py) * kx)
	for q: Array in [[112, 722, 485, 872], [500, 722, 705, 872], [708, 722, 800, 872]]:      # три накладные панели приборов
		var a: Vector2 = pt.call(maxf(q[0], 282.0) if q[0] < 200 else q[0], q[3]); var b: Vector2 = pt.call(q[2], q[1]); pan("dial", Y.translated_local(Vector3(0, 0, 0.002)), rrect(a.x, a.y, b.x, b.y, 0.012), [], 0.002)
		for c: Vector2 in [Vector2(a.x + 0.010, b.y - 0.010), Vector2(b.x - 0.010, a.y + 0.010)]: cyl("bright", Y * Vector3(c.x, c.y, 0.002), Y * Vector3(c.x, c.y, 0.005), 0.0045, 10)
	var c1: Vector2 = pt.call(243, 815); turn("plast", Y * Vector3(c1.x, c1.y, 0), Y * Vector3(c1.x, c1.y, 0.012), [Vector2(0.056, 0.0), Vector2(0.056, 0.006), Vector2(0.050, 0.009), Vector2(0.0, 0.009)], 30); _dial(Y.translated_local(Vector3(0, 0, 0.009)), c1.x, c1.y, 0.028, 0.72)
	for s: float in [-1.0, 1.0]: bx("amber", Vector3(0.018, 0.014, 0.004), Y * Vector3(c1.x + s * 0.034, c1.y + 0.034, 0.010))
	for q: Array in [[330, 765, 28, 0.42], [342, 838, 28, 0.45], [418, 783, 48, 0.0], [574, 783, 46, 0.0], [655, 765, 28, 0.62], [645, 832, 28, 0.5], [740, 832, 30, 0.40]]: var c: Vector2 = pt.call(q[0], q[1]); _dial(Y.translated_local(Vector3(0, 0, 0.003)), c.x, c.y, float(q[2]) * kx, q[3])
	var c2: Vector2 = pt.call(757, 758); turn("plast", Y * Vector3(c2.x, c2.y, 0.002), Y * Vector3(c2.x, c2.y, 0.010), [Vector2(0.033, 0.0), Vector2(0.033, 0.005), Vector2(0.029, 0.007), Vector2(0.0, 0.004)], 26)
	for i in 3:
		for j in 2: var c: Vector2 = pt.call(832 + j * 43, 762 + i * 54); rbx("black", Vector3(0.026, 0.040, 0.010), Y * Vector3(c.x, c.y, 0.004), 0.003, Vector3(-0.10 + 0.16 * ((i + j) % 2), 0, 0)); bx("white", Vector3(0.010, 0.003, 0.0008), Y * Vector3(c.x, c.y - 0.012, 0.0095))
	for q: Array in [[222, 7], [594, 7]]:
		for i in q[1]: var c: Vector2 = pt.call(q[0] + 5 + i * 23, 895); rbx(["red", "dial", "green", "dial", "amber", "dial", "red"][i], Vector3(0.018, 0.018, 0.005), Y * Vector3(c.x, c.y, 0.002), 0.002)
	# ряд ручек под щитком
	var Z := sheet(Vector3(0.835, 1.738, 2.246), Vector3.LEFT, Vector3.UP)
	for px: float in [187, 228, 272, 314, 355, 802, 845, 880]:
		var x := (px - 172.0) * kx; cyl("bright", Z * Vector3(x, 0, -0.012), Z * Vector3(x, 0, 0.010), 0.013, 6); cyl("red" if px == 845.0 else "plast", Z * Vector3(x, 0, 0.010), Z * Vector3(x, 0, 0.030), 0.013 if px != 845.0 else 0.016, 18)
	var tx := (765.0 - 172.0) * kx; cyl("bright", Z * Vector3(tx, 0, 0.0), Z * Vector3(tx, 0, 0.022), 0.007, 10); rbx("bright", Vector3(0.018, 0.058, 0.010), Z * Vector3(tx, 0, 0.026), 0.004); rbx("plast", Vector3(0.085, 0.022, 0.012), Z * Vector3((635.0 - 172.0) * kx, 0, 0.004), 0.004)
	# правая часть: рычаги заслонок, крышка предохранителей, вещевой ящик, поручень, дефлекторы, табличка
	var D := sheet(Vector3(0, 1.792, 2.262), Vector3.LEFT, Vector3(0, 0.995, 0.098)); for x: float in [0.0, 0.036]: rbx("black", Vector3(0.018, 0.150, 0.004), D * Vector3(x + 0.005, 0.060, 0.002), 0.002); bar("bright", D * Vector3(x + 0.005, 0.085, 0.002), D * Vector3(x + 0.005, 0.100, 0.040), 0.006, 0.004); rbx("plast", Vector3(0.016, 0.034, 0.018), D * Vector3(x + 0.005, 0.104, 0.046), 0.005)
	for q: Array in [[0.095, 0.245, 0.230], [0.285, 0.760, 0.215]]:
		pan("plast", D.translated_local(Vector3(0, 0, 0.012)), rrect(q[0], -0.03, q[1], q[2], 0.020), [], 0.014); var xc: float = (q[0] + q[1]) * 0.5; rbx("black", Vector3(0.062, 0.040, 0.020), D * Vector3(xc, q[2] - 0.035, 0.020), 0.008); for i in 4: bx("plast", Vector3(0.050, 0.003, 0.003), D * Vector3(xc, q[2] - 0.022 - i * 0.008, 0.031))
	pan("black", D.translated_local(Vector3(0, 0, 0.0135)), rrect(0.335, 0.0, 0.710, 0.150, 0.015), [], 0.001); tb("plast", bend([D * Vector3(0.285, 0.262, 0.0), D * Vector3(0.285, 0.250, 0.062), D * Vector3(0.760, 0.250, 0.062), D * Vector3(0.760, 0.262, 0.0)], 0.025), 0.016, 12)
	for x: float in [0.66, 0.20, -0.06, -0.42, -0.70]:
		turn("plast", Vector3(x, 2.098, 2.405), Vector3(x, 2.116, 2.405), [Vector2(0.058, 0.0), Vector2(0.058, 0.010), Vector2(0.050, 0.016), Vector2(0.046, 0.008), Vector2(0.0, 0.008)], 28); for i in 7: bx("plast", Vector3(sqrt(maxf(0.0021 - pow((i - 3) * 0.013, 2), 0.0)) * 2.0, 0.008, 0.004), Vector3(x, 2.111, 2.405 + (i - 3) * 0.013))
	pan("dial", sheet(Vector3(0.43, 2.1045, 2.385), Vector3.LEFT, Vector3.BACK), rrect(-0.13, -0.022, 0.13, 0.022, 0.004), [], 0.002); for i in 4: bx("white", Vector3(0.22 - (i % 2) * 0.03, 0.0006, 0.003), Vector3(0.43, 2.1052, 2.370 + i * 0.010))
	# рулевая колонка и колесо Ø530, три спицы
	var hub := Vector3(0.48, 2.030, 2.075); var ax := Vector3(0, 0.860, -0.510).normalized(); var f := hub - ax * 0.62; tb("steel", [hub - ax * 0.18, Vector3(0.44, 1.30, 2.52)], 0.022, 12); turn("rubber", Vector3(0.445, 1.36, 2.485), Vector3(0.44, 1.29, 2.525), [Vector2(0.030, 0.0), Vector2(0.050, 0.03), Vector2(0.070, 0.08)], 18)
	var CB := Basis(Vector3.RIGHT, ax, Vector3.RIGHT.cross(ax)); var col: Array = []
	for q: Array in [[-0.045, 0.085, 0.070, 0.0], [-0.085, 0.092, 0.090, 0.0], [-0.20, 0.080, 0.085, 0.01], [-0.36, 0.055, 0.055, 0.02]]: var r := PackedVector3Array(); for p in rrect(-q[1], -q[2], q[1], q[2], 0.030): r.append(hub + CB * Vector3(p.x, q[0], p.y + q[3])); col.append(r)
	loft("plast", col); var rim: Array = []
	for i in 65: var a := TAU * i / 64.0; rim.append(hub + CB * Vector3(cos(a) * 0.265, 0.0, sin(a) * 0.265))
	tb("plast", rim, 0.0155, 12, false); turn("plast", hub - ax * 0.045, hub + ax * 0.012, [Vector2(0.050, 0.0), Vector2(0.078, 0.012), Vector2(0.078, 0.040), Vector2(0.062, 0.055), Vector2(0.0, 0.057)], 28)
	for i in 3:
		var a := -PI * 0.5 + TAU * i / 3.0; var d := CB * Vector3(cos(a), 0, sin(a)); var s := CB * Vector3(-sin(a), 0, cos(a)); var sp: Array = []
		for q: Array in [[0.050, 0.044, -0.012], [0.15, 0.030, -0.014], [0.262, 0.022, -0.002]]: var o: Vector3 = hub + d * q[0] + ax * q[2]; sp.append(PackedVector3Array([o - s * q[1] - ax * 0.008, o + s * q[1] - ax * 0.008, o + s * q[1] * 0.85 + ax * 0.008, o - s * q[1] * 0.85 + ax * 0.008]))
		loft("plast", sp)
	var e := hub - ax * 0.115; tb("plast", bend([e + Vector3(-0.08, 0, 0), e + Vector3(-0.15, 0.015, -0.015), e + Vector3(-0.235, 0.035, -0.045)], 0.03), 0.0085, 8); rbx("plast", Vector3(0.060, 0.024, 0.030), e + Vector3(-0.255, 0.040, -0.052), 0.008); tb("plast", bend([e + Vector3(0.08, 0, 0), e + Vector3(0.15, 0.010, -0.015), e + Vector3(0.22, 0.028, -0.040)], 0.03), 0.0085, 8); rbx("plast", Vector3(0.055, 0.022, 0.028), e + Vector3(0.235, 0.032, -0.046), 0.008)
	bar("steel", e + Vector3(0.08, -0.07, 0.0), e + Vector3(0.17, -0.055, -0.045), 0.016, 0.005); cyl("red", e + Vector3(0.16, -0.057, -0.040), e + Vector3(0.265, -0.040, -0.090), 0.013, 14)      # рычаг тормоза прицепа
	cyl("plast", hub - ax * 0.20 + CB * Vector3(-0.05, 0, 0.090), hub - ax * 0.20 + CB * Vector3(-0.05, 0, 0.115), 0.030, 22)
	# педали: сцепление, тормоз, газ; вспомогательный тормоз кнопкой
	for x: float in [0.64, 0.42]: tb("steel", bend([Vector3(x, 1.66, 2.50), Vector3(x, 1.52, 2.44), Vector3(x, 1.42, 2.395)], 0.05), 0.011, 8); rbx("rubber", Vector3(0.085, 0.018, 0.070), Vector3(x, 1.418, 2.388), 0.006, Vector3(-1.0, 0, 0)); for i in 4: bx("rubber", Vector3(0.076, 0.005, 0.005), Vector3(x, 1.398 + i * 0.013, 2.372 + i * 0.008))
	rbx("steel", Vector3(0.070, 0.010, 0.235), Vector3(0.27, FL + 0.085, 2.395), 0.003, Vector3(-0.62, 0, 0)); for i in 6: for j in 3: cyl("bright", Vector3(0.25 + j * 0.020, FL + 0.034 + i * 0.0205, 2.314 + i * 0.0288), Vector3(0.25 + j * 0.020, FL + 0.040 + i * 0.0205, 2.310 + i * 0.0288), 0.0045, 6)
	cyl("steel", Vector3(0.53, FL, 2.36), Vector3(0.53, FL + 0.035, 2.35), 0.016, 14)
	# рычаги: КПП, раздаточная коробка (2), стояночный тормоз слева от сиденья
	for q: Array in [[Vector3(0.10, FL + 0.03, 2.16), Vector3(0.175, FL + 0.62, 1.93), 0.011, 0.030], [Vector3(-0.07, FL + 0.02, 2.20), Vector3(-0.075, FL + 0.36, 2.09), 0.009, 0.022], [Vector3(-0.15, FL + 0.02, 2.20), Vector3(-0.155, FL + 0.33, 2.10), 0.009, 0.022]]:
		var a: Vector3 = q[0]; var b: Vector3 = q[1]; var u := (b - a).normalized(); turn("rubber", a - Vector3(0, 0.03, 0), a + Vector3(0, 0.07, 0), [Vector2(0.085, 0.0), Vector2(0.080, 0.02), Vector2(0.050, 0.035), Vector2(0.055, 0.05), Vector2(0.030, 0.065), Vector2(0.032, 0.08), Vector2(0.012, 0.10)], 20); cyl("steel", a, b, q[2], 12)
		var r: float = q[3]; turn("plast", b - u * r * 1.2, b + u * r, [Vector2(0.0, 0.0), Vector2(r * 0.5, 0.0), Vector2(r * 0.85, r * 0.45), Vector2(r, r * 1.1), Vector2(r * 0.85, r * 1.7), Vector2(r * 0.45, r * 2.1), Vector2(0.0, r * 2.2)], 20)
	tb("steel", [Vector3(0.80, FL + 0.05, 1.72), Vector3(0.80, FL + 0.30, 2.02)], 0.012, 10); cyl("plast", Vector3(0.80, FL + 0.235, 1.94), Vector3(0.80, FL + 0.315, 2.036), 0.018, 14)
	# отопитель под панелью справа, розетка, лючок
	turn("dark", Vector3(-0.10, 1.60, 2.42), Vector3(-0.44, 1.60, 2.42), [Vector2(0.0, 0.0), Vector2(0.075, 0.0), Vector2(0.080, 0.012), Vector2(0.080, 0.16), Vector2(0.105, 0.17), Vector2(0.105, 0.34), Vector2(0.0, 0.34)], 26); turn("bright", Vector3(-0.092, 1.60, 2.42), Vector3(-0.10, 1.60, 2.42), [Vector2(0.0, 0.0), Vector2(0.030, 0.0), Vector2(0.034, 0.008)], 18)
	cyl("plast", Vector3(0.78, 1.60, 2.535), Vector3(0.78, 1.60, 2.505), 0.030, 20); rbx("liner", Vector3(0.13, 0.11, 0.03), Vector3(0.62, 1.58, 2.53), 0.006)
	# сиденья: водителя отдельное, пассажиров двойное
	for q: Array in [[0.48, 0.52], [-0.36, 1.00]]:
		var x: float = q[0]; var w: float = q[1]; rbx("body", Vector3(w * 0.90, 0.24, 0.40), Vector3(x, FL + 0.125, 1.66), 0.02)
		for j in 2 if w > 0.8 else 1:
			var cw := w / (2.0 if w > 0.8 else 1.0); var cx := x + (j - 0.5) * cw if w > 0.8 else x; pad("vinyl", Vector3(cx, FL + 0.335, 1.70), Vector3(cw * 0.985, 0.17, 0.52), Vector3(deg_to_rad(-4.0), 0, 0)); pad("vinyl", Vector3(cx, FL + 0.700, 1.468), Vector3(cw * 0.985, 0.56, 0.13), Vector3(deg_to_rad(-7.0), 0, 0))
	for q: Array in [[0.76, 0.24], [-0.88, -0.36], [0.16, -0.36]]: tb("black", [Vector3(q[0], 2.25, 1.42), Vector3(q[0], 1.98, 1.47), Vector3((q[0] + q[1]) * 0.5, 1.72, 1.565), Vector3(q[1], 1.66, 1.62)], 0.012, 4)
	cyl("red", Vector3(-0.80, FL + 0.02, 1.50), Vector3(-0.80, FL + 0.36, 1.50), 0.055, 20); turn("black", Vector3(-0.80, FL + 0.36, 1.50), Vector3(-0.80, FL + 0.43, 1.50), [Vector2(0.045, 0.0), Vector2(0.020, 0.03), Vector2(0.024, 0.06), Vector2(0.0, 0.07)], 14)      # огнетушитель

# ---------- фургон и площадка ----------
static func _vs(z: float, e := 0.0) -> PackedVector3Array: return PackedVector3Array([Vector3(-1.25 - e, YV - e, z), Vector3(1.25 + e, YV - e, z), Vector3(1.25 + e, 3.28, z), Vector3(0.93, 3.58 + e, z), Vector3(-0.93, 3.58 + e, z), Vector3(-1.25 - e, 3.28, z)])
func _van() -> void:
	loft("van", [_vs(VB), _vs(VF)]); for z: float in [VB, VF]: var P := Array(_vs(z, 0.004)); for i in 6: _trim(P[i], P[(i + 1) % 6])
	for q: Vector2 in [Vector2(1.254, YV), Vector2(1.254, 3.28), Vector2(0.93, 3.584)]: for s: float in [-1.0, 1.0]: _trim(Vector3(s * q.x, q.y, VB), Vector3(s * q.x, q.y, VF))
	# листы обшивки: накладки с заклёпками по швам и вдоль окантовки
	for x: float in [-0.42, 0.42]: _rivets(Vector3(x, YV + 0.06, VF), Vector3(x, 3.55, VF), Vector3.BACK)
	_rivets(Vector3(-1.20, 2.42, VF), Vector3(1.20, 2.42, VF), Vector3.BACK)
	for sd: float in [-1.0, 1.0]:
		_rivets(Vector3(sd * 1.20, YV + 0.05, VF), Vector3(sd * 1.20, 3.26, VF), Vector3.BACK, 0.0); _rivets(Vector3(sd * 0.92, 3.54, VF), Vector3(sd * 1.21, 3.27, VF), Vector3.BACK, 0.0)
		_rivets(Vector3(sd * 1.25, 3.235, VF - 0.03), Vector3(sd * 1.25, 3.235, VB + 0.03), Vector3(sd, 0, 0), 0.0); _rivets(Vector3(sd * 1.25, YV + 0.13, VF - 0.03), Vector3(sd * 1.25, YV + 0.13, VB + 0.03), Vector3(sd, 0, 0), 0.0)
		for z: float in ([VF - 0.045, VB + 0.045] if sd > 0.0 else [VF - 0.045, -1.72, VB + 0.045]): _rivets(Vector3(sd * 1.25, YV + 0.13, z), Vector3(sd * 1.25, 3.235, z), Vector3(sd, 0, 0), 0.0)
		var u := Vector3(sd * 0.30, 0.32, 0).normalized(); for z: float in [VF - 0.045, -0.78, VB + 0.045]: _rivets(Vector3(sd * 1.235, 3.296, z), Vector3(sd * 0.95, 3.565, z), u, 0.036 if z == -0.78 else 0.0)
	_rivets(Vector3(-1.20, YV + 0.05, VF), Vector3(1.20, YV + 0.05, VF), Vector3.BACK, 0.0); _rivets(Vector3(-0.90, 3.545, VF), Vector3(0.90, 3.545, VF), Vector3.BACK, 0.0)
	for sd: float in [-1.0, 1.0]: bx("yel", Vector3(0.004, 0.055, VF - VB - 0.10), Vector3(sd * 1.252, YV + 0.075, (VF + VB) * 0.5))
	for z: float in [0.85, -0.10, -1.15, -2.40]: rbx("dark", Vector3(2.30, 0.10, 0.07), Vector3(0, YV - 0.055, z), 0.008)
	for sd: float in [-1.0, 1.0]: rbx("dark", Vector3(0.09, 0.17, VF - VB - 0.05), Vector3(sd * 0.46, 1.215, (VF + VB) * 0.5), 0.01)
	# правый борт: входная дверь с тамбуром-ступенью, задний люк; левый: окна, люк инструмента
	rbx("van", Vector3(0.52, 0.58, 0.80), Vector3(-0.985, 1.145, 0.06), 0.012); _hatch(-1.0, -0.295, 0.415, 0.875, 3.20, Vector4(-0.215, 0.335, 2.33, 3.02)); _hatch(-1.0, -2.46, -1.78, 1.60, 3.23, Vector4(-2.38, -1.86, 2.33, 3.02))
	_hatch(1.0, -2.46, -1.30, 1.56, 2.36, Vector4(0, 0, 0, 0)); for z: float in [0.05, -1.90]: _window(1.0, z - 0.30, z + 0.30, 2.50, 3.05)
	rbx("steel", Vector3(0.22, 0.02, 0.56), Vector3(-1.13, 0.60, 0.06), 0.005); for z: float in [-0.20, 0.32]: tb("steel", [Vector3(-1.13, 0.86, z), Vector3(-1.13, 0.60, z)], 0.012, 8)
	tb("alu", bend([Vector3(-1.262, 2.20, 0.49), Vector3(-1.32, 2.20, 0.49), Vector3(-1.32, 1.55, 0.49), Vector3(-1.262, 1.55, 0.49)], 0.03), 0.012, 10)
	# крыша: вентилятор, люк; фары рабочего света; сцепка проводов спереди
	turn("alu", Vector3(0, 3.58, -0.6), Vector3(0, 3.70, -0.6), [Vector2(0.13, 0.0), Vector2(0.13, 0.05), Vector2(0.18, 0.06), Vector2(0.17, 0.10), Vector2(0.0, 0.12)], 24); rbx("alu", Vector3(0.55, 0.05, 0.55), Vector3(0, 3.60, -1.7), 0.015)
	for x: float in [-0.85, 0.85]: lamp(Vector3(x, 3.36, VB - 0.09), Vector3(0, -0.6, -1), 0.065)
	for sd: float in [-1.0, 1.0]: lamp(Vector3(sd * 1.33, 3.17, 0.70 if sd > 0.0 else -0.42), Vector3(sd, -0.7, 0), 0.060); for z: float in [0.9, -0.8, -2.45]: rbx("amber", Vector3(0.018, 0.03, 0.075), Vector3(sd * 1.259, YV + 0.012, z), 0.004)
	for x: float in [-1.12, 1.12]: rbx("lens", Vector3(0.09, 0.035, 0.015), Vector3(x, 3.22, VF + 0.012), 0.004)
	pan("van", sheet(Vector3(0, 0, VB - 0.006), Vector3.LEFT, Vector3.UP), rrect(-0.95, 1.50, 0.95, 3.10, 0.02), [], 0.008); tb("alu", [Vector3(0, 1.52, VB - 0.016), Vector3(0, 3.08, VB - 0.016)], 0.006, 6); for x: float in [-0.12, 0.12]: tb("steel", [Vector3(x, 1.55, VB - 0.034), Vector3(x, 3.05, VB - 0.034)], 0.011, 8); rbx("steel", Vector3(0.03, 0.12, 0.02), Vector3(x, 2.15, VB - 0.05), 0.004)
func _trim(a: Vector3, b: Vector3) -> void: rbx("van", Vector3(0.036, 0.036, 0.036), a, 0.008); tb("van", [a, b], 0.017, 6)      # окантовка крашена вместе с кузовом (эталон 25.12.2026)
## Ряд заклёпок по накладке: от a до b, n — наружу; w — ширина накладной полосы (0 — без полосы)
func _rivets(a: Vector3, b: Vector3, n: Vector3, w := 0.036, step := 0.075) -> void:
	var l := a.distance_to(b); var c := maxi(1, roundi(l / step)); var d := (b - a) / l; var B0 := Basis(d, n, d.cross(n)); var A := _raw_dome()
	if w > 0.0: bx_b("van", Vector3(l, 0.003, w), Transform3D(B0, (a + b) * 0.5 + n * 0.0015))
	for i in c: add("van", A, Transform3D(B0, a + d * l * (i + 0.5) / c + n * (0.003 if w > 0.0 else 0.0)))
func bx_b(m: String, sz: Vector3, x: Transform3D) -> void: _bm.size = sz; add(m, _bm.get_mesh_arrays(), x)
static var _dome: Array = []
static func _raw_dome() -> Array:      # головка заклёпки Ø14 × 4,5 мм
	if not _dome.is_empty(): return _dome
	var V := PackedVector3Array(); var N := PackedVector3Array(); var I := PackedInt32Array(); var K := 8
	for q: Array in [[0.0070, 0.0, 0.25], [0.0058, 0.0030, 0.62]]: for i in K: var t := TAU * i / K; V.append(Vector3(cos(t) * q[0], q[1], sin(t) * q[0])); N.append(Vector3(cos(t), q[2] * 2.0, sin(t)).normalized())
	V.append(Vector3(0, 0.0046, 0)); N.append(Vector3.UP)
	for i in K: var j := (i + 1) % K; I.append_array([i, j, K + i, j, K + j, K + i, K + i, K + j, 2 * K])
	var o: Array = []; o.resize(Mesh.ARRAY_MAX); o[Mesh.ARRAY_VERTEX] = V; o[Mesh.ARRAY_NORMAL] = N; o[Mesh.ARRAY_INDEX] = I; _dome = o; return o
func _hatch(sd: float, z0: float, z1: float, y0: float, y1: float, w: Vector4) -> void:
	var X := _x(sd, 1.268); var O := _s(sd, [Vector2(z0, y0), Vector2(z1, y0), Vector2(z1, y1), Vector2(z0, y1)]); pan("van", X, O, [], 0.018); var L := Array(O); for i in 4: var a: Vector2 = L[i]; var b: Vector2 = L[(i + 1) % 4]; bar("van", X * Vector3(a.x, a.y, 0.0), X * Vector3(b.x, b.y, 0.0), 0.012, 0.026)
	for y: float in [lerpf(y0, y1, 0.14), lerpf(y0, y1, 0.86)]: rbx("dark", Vector3(0.022, 0.050, 0.11), Vector3(sd * 1.276, y, z1 - 0.01), 0.005)
	var h := Vector3(sd * 1.27, lerpf(y0, y1, 0.42), z0 + 0.07); rbx("black", Vector3(0.022, 0.115, 0.055), h, 0.008); rbx("black", Vector3(0.030, 0.024, 0.085), h + Vector3(sd * 0.018, 0.02, 0.02), 0.007)
	if w.y != w.x: _window(sd, w.x, w.y, w.z, w.w, 0.020)
func _window(sd: float, z0: float, z1: float, y0: float, y1: float, e := 0.0) -> void:
	var X := _x(sd, 1.262 + e); var o := rpoly(Array(_s(sd, [Vector2(z0, y0), Vector2(z1, y0), Vector2(z1, y1), Vector2(z0, y1)])), 0.02); var h := rpoly(Array(_s(sd, [Vector2(z0 + 0.055, y0 + 0.055), Vector2(z1 - 0.055, y0 + 0.055), Vector2(z1 - 0.055, y1 - 0.055), Vector2(z0 + 0.055, y1 - 0.055)])), 0.015); pan("van", X, o, [h], 0.020); for i in h.size(): tb("rubber", [X * Vector3(h[i].x, h[i].y, 0.002), X * Vector3(h[(i + 1) % h.size()].x, h[(i + 1) % h.size()].y, 0.002)], 0.007, 5, false)
	pan("dial", X.translated_local(Vector3(0, 0, -0.012)), h, [], 0.003); pan("glass", X.translated_local(Vector3(0, 0, -0.006)), h, [], 0.003)

func _bed() -> void:
	var z0 := -4.05; var z1 := -2.63; rbx("dark", Vector3(2.40, 0.09, z1 - z0), Vector3(0, YV - 0.05, (z0 + z1) * 0.5), 0.01); rbx("wood", Vector3(2.36, 0.03, z1 - z0 - 0.04), Vector3(0, YV + 0.012, (z0 + z1) * 0.5), 0.004)
	for z: float in [-2.80, -3.35, -3.90]: rbx("dark", Vector3(2.20, 0.10, 0.07), Vector3(0, YV - 0.14, z), 0.008)
	for sd: float in [-1.0, 1.0]:
		rbx("van", Vector3(0.030, 0.62, z1 - z0 - 0.03), Vector3(sd * 1.225, YV + 0.335, (z0 + z1) * 0.5), 0.006); for y: float in [0.10, 0.25, 0.42, 0.57]: rbx("van", Vector3(0.022, 0.055, z1 - z0 - 0.10), Vector3(sd * 1.246, YV + y, (z0 + z1) * 0.5), 0.008)
		bx("yel", Vector3(0.004, 0.050, z1 - z0 - 0.06), Vector3(sd * 1.252, YV + 0.018, (z0 + z1) * 0.5)); for z: float in [z0 + 0.04, z1 - 0.04]: rbx("van", Vector3(0.06, 0.70, 0.06), Vector3(sd * 1.22, YV + 0.33, z), 0.008); rbx("steel", Vector3(0.03, 0.10, 0.03), Vector3(sd * 1.258, YV + 0.52, z), 0.006)
	rbx("van", Vector3(2.38, 0.62, 0.030), Vector3(0, YV + 0.335, z0 + 0.02), 0.006); for y: float in [0.10, 0.25, 0.42, 0.57]: rbx("van", Vector3(2.26, 0.055, 0.022), Vector3(0, YV + y, z0 - 0.002), 0.008)
	# груз: ящик с инструментом и баллоны в стойке
	rbx("dark", Vector3(0.80, 0.42, 0.50), Vector3(0.66, YV + 0.24, -2.98), 0.02); for x: float in [-0.95, -0.66]: turn("van" if x < -0.8 else "white", Vector3(x, YV + 0.03, -2.86), Vector3(x, YV + 1.40, -2.86), [Vector2(0.0, 0.0), Vector2(0.105, 0.0), Vector2(0.109, 0.02), Vector2(0.109, 1.12), Vector2(0.085, 1.21), Vector2(0.035, 1.26), Vector2(0.040, 1.37), Vector2(0.0, 1.37)], 22)
	for y: float in [0.45, 0.95]: tb("steel", bend([Vector3(-1.10, YV + y, -2.70), Vector3(-1.10, YV + y, -2.985), Vector3(-0.51, YV + y, -2.985), Vector3(-0.51, YV + y, -2.70)], 0.05), 0.013, 8)
	# задняя балка с фонарями, сцепное устройство, номер
	rbx("dark", Vector3(2.36, 0.16, 0.10), Vector3(0, 0.76, -4.66), 0.012)
	for sd: float in [-1.0, 1.0]:
		tb("dark", [Vector3(sd * 0.46, 0.90, -4.45), Vector3(sd * 0.46, 0.78, -4.64)], 0.030, 8); rbx("black", Vector3(0.36, 0.115, 0.045), Vector3(sd * 0.93, 0.77, -4.725), 0.008)
		for q: Array in [[0.82, "red"], [0.93, "amber"], [1.04, "lens"]]: rbx(q[1], Vector3(0.10, 0.085, 0.012), Vector3(sd * q[0], 0.77, -4.75), 0.004)
	rbx("dark", Vector3(0.20, 0.18, 0.16), Vector3(0, 1.00, -4.78), 0.02); turn("steel", Vector3(0, 0.93, -4.90), Vector3(0, 1.07, -4.90), [Vector2(0.040, 0.0), Vector2(0.030, 0.03), Vector2(0.022, 0.07), Vector2(0.030, 0.11), Vector2(0.040, 0.14)], 16); tb("dark", bend([Vector3(-0.05, 1.0, -4.85), Vector3(-0.05, 0.92, -4.93), Vector3(0.05, 0.92, -4.93), Vector3(0.05, 1.0, -4.85)], 0.03), 0.022, 8)

# ---------- КМУ ----------
func _crane() -> void:
	# опорная рама с выдвижными балками, гидроопоры
	rbx("crane", Vector3(2.30, 0.20, 0.30), Vector3(0, 1.245, CZ), 0.02); for sd: float in [-1.0, 1.0]:
		rbx("crane", Vector3(0.62, 0.15, 0.17), Vector3(sd * 0.86, 1.245, CZ), 0.012); rbx("crane", Vector3(0.16, 0.24, 0.20), Vector3(sd * 1.15, 1.30, CZ), 0.015); cyl("crane", Vector3(sd * 1.15, 0.72, CZ), Vector3(sd * 1.15, 1.75, CZ), 0.060, 20); cyl("chrome", Vector3(sd * 1.15, 0.50, CZ), Vector3(sd * 1.15, 0.74, CZ), 0.042, 18)
		turn("dark", Vector3(sd * 1.15, 0.44, CZ), Vector3(sd * 1.15, 0.52, CZ), [Vector2(0.0, 0.0), Vector2(0.14, 0.0), Vector2(0.14, 0.018), Vector2(0.055, 0.04), Vector2(0.055, 0.08), Vector2(0.0, 0.08)], 24); cyl("yel", Vector3(sd * 1.15, 1.70, CZ), Vector3(sd * 1.15, 1.76, CZ), 0.064, 20); tb("hose", bend([Vector3(sd * 1.15, 1.72, CZ + 0.06), Vector3(sd * 1.05, 1.80, CZ + 0.14), Vector3(sd * 0.60, 1.50, CZ + 0.18), Vector3(sd * 0.25, 1.42, CZ + 0.10)], 0.10), 0.011, 8)
	turn("crane", Vector3(0, 1.32, CZ), Vector3(0, 1.72, CZ), [Vector2(0.27, 0.0), Vector2(0.27, 0.05), Vector2(0.21, 0.08), Vector2(0.21, 0.32), Vector2(0.24, 0.35), Vector2(0.24, 0.40), Vector2(0.0, 0.40)], 30); bolts(Vector3(0, 1.37, CZ), Vector3.UP, 0.24, 12, 0.014, 0.02)
	cyl("crane", Vector3(-0.52, 1.46, CZ), Vector3(0.52, 1.46, CZ), 0.075, 20)
	# пульт с рычагами справа
	rbx("black", Vector3(0.34, 0.12, 0.16), Vector3(-0.72, 1.52, CZ - 0.02), 0.012); for i in 6: cyl("bright", Vector3(-0.86 + i * 0.056, 1.57, CZ - 0.04), Vector3(-0.86 + i * 0.056, 1.70, CZ - 0.07), 0.005, 8); cyl("red" if i % 2 else "plast", Vector3(-0.86 + i * 0.056, 1.69, CZ - 0.067), Vector3(-0.86 + i * 0.056, 1.735, CZ - 0.078), 0.011, 12)
	_flush(B, "ural_crane_base")
	# колонна
	var col := _node("crane_column", B, Vector3(0, 1.72, CZ)); var P: Array = []
	for q: Array in [[0.0, 0.20, 0.20, 0.0], [0.30, 0.16, 0.18, 0.0], [0.80, 0.13, 0.15, -0.04], [1.02, 0.12, 0.13, -0.06]]: var r := PackedVector3Array(); for p in rrect(-q[1], -q[2] + q[3], q[1], q[2] + q[3], 0.05): r.append(Vector3(p.x, q[0], p.y)); P.append(r)
	loft("crane", P); for sd: float in [-1.0, 1.0]: pan("crane", _x(sd, 0.150), rpoly(Array(_s(sd, [Vector2(-0.17, 0.72), Vector2(0.10, 0.72), Vector2(0.09, 1.16), Vector2(-0.16, 1.16)])), 0.07), [], 0.030)
	cyl("steel", Vector3(-0.17, 1.06, -0.03), Vector3(0.17, 1.06, -0.03), 0.038, 18); tb("hose", bend([Vector3(-0.10, 0.10, -0.22), Vector3(-0.10, 0.60, -0.26), Vector3(-0.08, 1.05, -0.24)], 0.10), 0.012, 8); tb("hose", bend([Vector3(-0.06, 0.10, -0.22), Vector3(-0.06, 0.62, -0.28), Vector3(-0.05, 1.08, -0.25)], 0.10), 0.012, 8); _flush(col, "ural_crane_column")
	# стрела (вдоль +z), рукоять, выдвижная секция с крюком
	var bm := _node("crane_boom", col, Vector3(0, 1.06, -0.03)); _beam("crane", 0.0, 1.72, 0.090, 0.150, 0.115); rbx("crane", Vector3(0.12, 0.16, 0.20), Vector3(0, -0.14, 0.72), 0.03); for sd: float in [-1.0, 1.0]: pan("crane", _x(sd, 0.110), rpoly(Array(_s(sd, [Vector2(1.52, -0.11), Vector2(1.84, -0.07), Vector2(1.84, 0.19), Vector2(1.52, 0.13)])), 0.06), [], 0.025)
	cyl("steel", Vector3(-0.13, 0.06, 1.72), Vector3(0.13, 0.06, 1.72), 0.034, 16); tb("hose", [Vector3(-0.115, 0.10, 0.05), Vector3(-0.115, 0.10, 1.55)], 0.012, 8); tb("hose", [Vector3(-0.115, 0.07, 0.05), Vector3(-0.115, 0.07, 1.55)], 0.012, 8); _flush(bm, "ural_crane_boom")
	var jb := _node("crane_jib", bm, Vector3(0, 0.06, 1.72)); F = Transform3D(Basis.IDENTITY, Vector3(0, 0.10, 0)); _beam("crane", -0.10, 1.40, 0.072, 0.120, 0.105); F = Transform3D.IDENTITY; rbx("crane", Vector3(0.10, 0.22, 0.16), Vector3(0, 0.02, 0.02), 0.03); rbx("yel", Vector3(0.150, 0.05, 0.22), Vector3(0, 0.10, 1.22), 0.006); _flush(jb, "ural_crane_jib")
	var ex := _node("crane_ext", jb, Vector3(0, 0.10, 0)); _beam("crane", 0.10, 1.62, 0.052, 0.090, 0.085); rbx("steel", Vector3(0.07, 0.10, 0.08), Vector3(0, -0.06, 1.60), 0.01); tb("steel", [Vector3(0, -0.10, 1.60), Vector3(0, -0.17, 1.60)], 0.014, 8)
	tb("red", bend([Vector3(0, -0.17, 1.60), Vector3(0, -0.24, 1.64), Vector3(0, -0.31, 1.62), Vector3(0, -0.33, 1.57), Vector3(0, -0.29, 1.525)], 0.04), 0.016, 10); _flush(ex, "ural_crane_ext")
	v.cyls.append(Sd32.Ram.new(B, col, Vector3(0, 0.36, 0.16), bm, Vector3(0, -0.18, 0.72), 0.060, 0.05, 0.62, 0.034, self, "crane", 0.60)); v.cyls.append(Sd32.Ram.new(B, bm, Vector3(0, 0.19, 0.62), jb, Vector3(0, 0.12, -0.10), 0.050, 0.05, 0.62, 0.028, self, "crane", 0.60))
func _beam(m: String, z0: float, z1: float, w: float, h0: float, h1: float) -> void:      # шестигранный короб стрелы
	var R: Array = []; for q: Array in [[z0, h0], [z1, h1]]: var h: float = q[1]; R.append(PackedVector3Array([Vector3(-w * 0.55, -h, q[0]), Vector3(w * 0.55, -h, q[0]), Vector3(w, -h * 0.45, q[0]), Vector3(w, h, q[0]), Vector3(-w, h, q[0]), Vector3(-w, -h * 0.45, q[0])]))
	loft(m, R)

# ---------- колесо 14.00-20 ----------
func _wheel() -> void:
	turn("rubber", Vector3(-0.19, 0, 0), Vector3(0.19, 0, 0), [Vector2(0.262, 0.045), Vector2(0.30, 0.030), Vector2(0.38, 0.010), Vector2(0.455, 0.0), Vector2(0.520, 0.008), Vector2(0.560, 0.030), Vector2(0.582, 0.070), Vector2(0.590, 0.19), Vector2(0.582, 0.31), Vector2(0.560, 0.350), Vector2(0.520, 0.372), Vector2(0.455, 0.380), Vector2(0.38, 0.370), Vector2(0.30, 0.350), Vector2(0.262, 0.335)], 56)
	for i in 20:
		for sd: float in [-1.0, 1.0]:
			var a0 := TAU * (i + (0.5 if sd > 0.0 else 0.0)) / 20.0; var R: Array = []
			for q: Array in [[0.082, 0.0, WR, 0.050], [0.130, 0.030, WR, 0.054], [0.168, 0.045, 0.603, 0.056], [0.186, 0.050, 0.565, 0.052], [0.194, 0.050, 0.515, 0.040]]:      # плечевой грунтозацеп с заходом на боковину
				var r: float = q[2]; var tr := r > 0.58; var ri := 0.575 if tr else r - 0.030; var x: float = sd * q[0]; var xi: float = sd * (q[0] if tr else q[0] - 0.025); var h: float = q[3] / r; var c := a0 + float(q[1]) * 1.4
				R.append(PackedVector3Array([Vector3(xi, cos(c - h) * ri, sin(c - h) * ri), Vector3(x, cos(c - h * 0.86) * r, sin(c - h * 0.86) * r), Vector3(x, cos(c + h * 0.86) * r, sin(c + h * 0.86) * r), Vector3(xi, cos(c + h) * ri, sin(c + h) * ri)]))
			loft("rubber", R); var b0 := TAU * (i + (0.25 if sd > 0.0 else 0.75)) / 20.0; var Q: Array = []      # шашки посередине — ромбами
			for r: float in [0.580, WR]: var o := PackedVector3Array(); for d: Vector2 in [Vector2(-0.034, 0.0), Vector2(-0.004, -0.044), Vector2(0.036, -0.010), Vector2(0.036, 0.024), Vector2(0.004, 0.046)]: var an := b0 + d.y * sd / r; o.append(Vector3(sd * 0.040 + d.x * sd, cos(an) * r, sin(an) * r)); Q.append(o)
			loft("rubber", Q)
	# обод, диск с десятью гайками, крышка ступицы
	for sd: float in [-1.0, 1.0]: turn("dark", Vector3(sd * 0.165, 0, 0), Vector3(0, 0, 0), [Vector2(0.258, 0.0), Vector2(0.284, 0.002), Vector2(0.288, 0.012), Vector2(0.276, 0.022), Vector2(0.258, 0.028), Vector2(0.250, 0.060), Vector2(0.246, 0.165), Vector2(0.238, 0.165), Vector2(0.240, 0.050), Vector2(0.248, 0.012), Vector2(0.258, 0.0)], 44)
	turn("dark", Vector3(0.030, 0, 0), Vector3(0.140, 0, 0), [Vector2(0.246, 0.0), Vector2(0.246, 0.012), Vector2(0.222, 0.030), Vector2(0.205, 0.070), Vector2(0.196, 0.078), Vector2(0.135, 0.080), Vector2(0.125, 0.060)], 44); for i in 10: var a := TAU * i / 10.0; var c := Vector3(0.108, cos(a) * 0.1675, sin(a) * 0.1675); cyl("steel", c, c + Vector3(0.022, 0, 0), 0.018, 6); cyl("steel", c, c + Vector3(0.036, 0, 0), 0.010, 10)
	for i in 10: var a := TAU * (i + 0.5) / 10.0; var c := Vector3(0.082, cos(a) * 0.219, sin(a) * 0.219); cyl("black", c, c + Vector3(0.012, 0, 0), 0.013, 14)
	turn("dark", Vector3(0.05, 0, 0), Vector3(0.20, 0, 0), [Vector2(0.130, 0.0), Vector2(0.130, 0.055), Vector2(0.112, 0.070), Vector2(0.104, 0.115), Vector2(0.088, 0.130), Vector2(0.040, 0.134), Vector2(0.0, 0.134)], 32); bolts(Vector3(0.120, 0, 0), Vector3.RIGHT, 0.118, 12, 0.008, 0.012)
	for i in 6: var a := TAU * i / 6.0; bar("dark", Vector3(0.184, cos(a) * 0.030, sin(a) * 0.030), Vector3(0.180, cos(a) * 0.092, sin(a) * 0.092), 0.012, 0.012)
	turn("dark", Vector3(-0.16, 0, 0), Vector3(0.03, 0, 0), [Vector2(0.20, 0.0), Vector2(0.215, 0.01), Vector2(0.215, 0.15), Vector2(0.15, 0.19)], 32); cyl("bright", Vector3(0.115, 0.215, 0.05), Vector3(0.165, 0.225, 0.052), 0.007, 8)

func _signs() -> void:
	for sd: float in [-1.0, 1.0]:
		var a := Vector3(sd * 0.846, 0, 2.668); var b := Vector3(sd * 0.488, 0, 4.18); var u := (a - b).normalized() * sd; var X := sheet(b, u, Vector3.UP); B.add_child(decal(ART + "ural.png", b.lerp(a, 0.075) + X.basis.z * 0.002 + Vector3(0, 1.735, 0), u, Vector3.UP, 0.17))
		grt(B, Vector3(sd * 1.252, 2.84, -0.92), Vector3(0, 0, -sd), 0.80); B.add_child(decal(ART + "prm.png", Vector3(sd * 1.252, 2.10 if sd < 0.0 else 1.86, -1.03 if sd < 0.0 else -0.33), Vector3(0, 0, -sd), Vector3.UP, 1.20))
		(v.parts["door_fl" if sd > 0.0 else "door_fr"] as Node3D).add_child(decal(ART + "nomer.png", Vector3(sd * 0.030, 1.62, -0.40), Vector3(sd * -DX[0] + sd * DX[1], 0, -0.80).normalized() * sd, Vector3.UP, 0.30))
	B.add_child(decal(ART + "gos.png", Vector3(0, 1.04, 4.437), Vector3.RIGHT, Vector3.UP, 0.52)); B.add_child(decal(ART + "gos.png", Vector3(0, 0.76, -4.711), Vector3.LEFT, Vector3.UP, 0.52))
