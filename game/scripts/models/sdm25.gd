class_name Sdm25
extends MachineKit
## Автогрейдер СДМ-25 — наружная модель и кабина. Размеры — docs/measure/sdm25.md (каталог деталей изготовителя, рис. 1.1.1, 1.3, 1.10.1, 1.11; боковое фото кабины).
## Рама цельная; управляемый передний мост; задние мосты на балансирах. Подвижное: тяговая рама на шаре, круг с двумя цилиндрами, грейдерный отвал, бульдозерный отвал на раме и двух тягах, рыхлитель, двери-купе.
const BALL := Vector3(0, 1.08, 2.83)      # шаровая опора тяговой рамы
const RING := Vector3(0, 0.0, -1.93)      # ось круга в осях тяговой рамы
const EDGE := Vector3(0, -0.80, 0.07)     # середина режущей кромки в осях круга
const WY := 0.72
const WR := 0.746                         # радиус шины 16.00-24
const FL := 2.06                          # пол кабины
const PA := Vector2(4.04, 0.66)           # толкающая рама на раме машины (z, y)
const PB := Vector2(4.04, 1.08)           # тяга на раме машины
const PD := Vector2(0.02, 0.70)           # палец тяги на отвале относительно нижнего пальца
const PE := Vector2(0.32, -0.35)          # кромка бульдозерного отвала относительно нижнего пальца
const PL := 0.848                         # длина толкающей рамы
const TL := 0.993                         # длина тяги
const RIP := Vector3(0, 0.88, -5.25)      # ось рычагов рыхлителя
const BZ := -2.785                        # ось балансиров
var v: AuxVehicle

func _node(nm: String, par: Node3D, pos: Vector3) -> Node3D:
	var n := Node3D.new(); n.name = nm; n.position = pos; par.add_child(n); v.parts[nm] = n; return n
func _flush(n: Node3D, nm: String) -> MeshInstance3D: var mi := k.build(n); mi.name = nm; k = Kit.new(); return mi
static func _s(sd: float, P: Array) -> PackedVector2Array:      # (z, y) → оси листа борта
	var R := PackedVector2Array(); for q: Vector2 in P: R.append(Vector2(-sd * q.x, q.y))
	return R
static func _x(sd: float, x: float) -> Transform3D: return sheet(Vector3(sd * x, 0, 0), Vector3(0, 0, -sd), Vector3.UP)

static func build(a: AuxVehicle, orange: bool) -> void:
	var m := Sdm25.new(); m.v = a; m.mats(Color(0.86, 0.235, 0.035) if orange else Color(0.90, 0.60, 0.05), Color(0.125, 0.130, 0.142)); m.M["mat"] = plain(Color(0.040, 0.040, 0.042), 0.92); m.M["wear"] = plain(Color(0.34, 0.325, 0.31), 0.40, 0.8); m.M["tyre"] = m.M["rubber"]; m.M["blue"] = plain(Color(0.03, 0.10, 0.34), 0.45); m.M["wood"] = plain(Color(0.30, 0.20, 0.12), 0.70)
	CabSkin.all(m.M, {"liner": "hard", "liner2": "satin", "cloth": "weave", "mat": "rubber"})
	var f := m._node("frame", a, Vector3.ZERO); m._frame(); m._axles(); m._hood(); m._decks(); m._cab(f); m._flush(f, "sdm25_frame"); m._cabin(); m._flush(f, "sdm25_cabin").visibility_range_end = 60.0
	m._drawbar(); m._dozer(); m._ripper()
	var ZS: Array[float] = [3.50, -1.78, -3.79]; var ax: Array[Node3D] = []
	for i in 3: var X := m._node("axle_%d" % i, a, Vector3.ZERO); m._axle(ZS[i]); m._flush(X, "sdm25_axle"); ax.append(X); a.swing.append([X, "a", Vector3(0, 0.96 if i == 0 else 0.60, ZS[i]), i, i + 3])
	for sd: float in [-1.0, 1.0]: var X := m._node("bogie_%d" % int(sd), a, Vector3.ZERO); m._bogie(sd); m._flush(X, "sdm25_bogie"); a.swing.append([X, "b", Vector3(0, 0.60, BZ), 1 if sd < 0.0 else 4, 2 if sd < 0.0 else 5])
	for sd: float in [-1.0, 1.0]:
		for i in 3:
			var n := m._node("wheel_%s_%s" % [sd * 1.05, ZS[i]], ax[i], Vector3(sd * 1.05, WY, ZS[i])); m._wheel(); m._flush(n, "sdm25_wheel"); if sd < 0.0: n.rotation.y = PI
			a.wheel_nodes.append([n, WY, false, n.rotation.y, 0.0, 6.285])
	var P: Dictionary = a.parts; var C: Node3D = P["circle"]
	for sd: float in [1.0, -1.0]: a.cyls.append(Sd32.Ram.new(a, f, Vector3(sd * 0.56, 2.335, 0.83), C, Vector3(sd * 0.588, -0.09, -2.0), 0.070, 0.56, 0.44, 0.036, m, "dark", 1.50, Vector3.BACK))      # подъём отвала
	a.cyls.append(Sd32.Ram.new(a, f, Vector3(-0.56, 1.99, 0.28), C, Vector3(0.45, 0.25, -2.36), 0.060, 0.08, 0.86, 0.030, m, "dark", 0.95, Vector3.BACK))      # увод тяговой рамы
	for sd: float in [1.0, -1.0]: a.cyls.append(Sd32.Ram.new(a, C, Vector3(sd * 0.23, 0.15, -0.98), P["ring"], Vector3(0.25 if sd > 0.0 else -0.25, 0.20, -0.07), 0.080, 0.07, 0.60, 0.036, m, "dark", 0.62, Vector3.UP))      # поворот круга
	a.cyls.append(Sd32.Ram.new(a, f, Vector3(0, 1.77, 4.18), P["push"], Vector3(0, 0.12, 0.62), 0.062, 0.50, 0.12, 0.032, m, "dark", 0.90))      # бульдозерный отвал
	for sd: float in [1.0, -1.0]: a.cyls.append(Sd32.Ram.new(a, f, Vector3(sd * 0.40, 1.42, -5.20), P["ripper"], Vector3(sd * 0.40, 0.22, -0.86), 0.055, 0.07, 0.42, 0.030, m, "dark", 0.62))
	m._signs(f); blade(a, 0.42, 0.0); dozer(a, 0.59); rip(a, 0.42); a.wheelbase = 6.285
	var eye := Marker3D.new(); eye.name = "Eye"; eye.position = Vector3(0, FL + 1.19, -2.05); eye.rotation.y = PI; f.add_child(eye)

# ================= движения рабочих органов =================
## Поза тяговой рамы: кромка на высоте h, отвал повёрнут на b (плюс — сталкивает вправо). Рама качается на шаре: подъём — оба цилиндра, крен — разница их хода, чтобы кромка осталась горизонтальной
static func _pose(h: float, b: float) -> Array:
	var a := 0.0; var B := Basis.IDENTITY; var c := Vector3.ZERO
	for i in 6: B = Basis(Vector3.BACK, atan(tan(b) * sin(a))) * Basis(Vector3.RIGHT, a); c = BALL + B * (RING + Basis(Vector3.UP, -b) * EDGE); a += (h - c.y) / 1.86
	return [B, c]
static func edge_at(b: float) -> Vector3: var c: Vector3 = _pose(0.0, b)[1]; return Vector3(c.x, 0, c.z)
static func blade(a: AuxVehicle, h: float, b: float) -> void:
	(a.parts["circle"] as Node3D).basis = _pose(h, b)[0]; (a.parts["ring"] as Node3D).rotation.y = -b
	for i in mini(5, a.cyls.size()): a.cyls[i].update()
## Бульдозерный отвал: четырёхзвенник «толкающая рама — тяга», кромка на высоте y (0,59 — поднят)
static func dozer(a: AuxVehicle, y: float) -> void:
	var cy := y - PE.y; var c := PA; var t := 0.0
	for i in 5:
		var s := clampf((cy - PA.y) / PL, -0.95, 0.95); c = PA + Vector2(sqrt(1.0 - s * s), s) * PL; var d := PB - c; var L := d.length(); var r := PD.length(); var g := acos(clampf((r * r + L * L - TL * TL) / (2.0 * r * L), -1.0, 1.0))
		t = d.angle() - g - PD.angle(); cy += y - (c + PE.rotated(t)).y
	var n: Node3D = a.parts["dozer"]; n.position = Vector3(0, c.y, c.x); n.rotation.x = -t; (a.parts["push"] as Node3D).rotation.x = -(c - PA).angle()
	var e := c + PD.rotated(t) - PB; (a.parts["ties"] as Node3D).rotation.x = -e.angle(); if a.cyls.size() > 5: a.cyls[5].update()
## Рыхлитель: 0 — зубья у земли, 0,42 — поднят
static func rip(a: AuxVehicle, g: float) -> void:
	(a.parts["ripper"] as Node3D).rotation.x = g; for i in [6, 7]: if i < a.cyls.size(): a.cyls[i].update()

# ================= рама и ходовая =================
func _frame() -> void:
	var T: Array = [[4.00, 1.73, 1.20], [3.28, 1.74, 1.10], [2.84, 1.86, 1.42], [2.45, 1.975, 1.63], [1.32, 2.30, 1.94], [0.95, 2.31, 1.95], [0.55, 2.30, 1.96], [-0.50, 2.04, 1.65], [-0.95, 1.92, 1.50]]; var R: Array = []; var U: Array = []; var L: Array = []
	for q: Array in T:
		var z: float = q[0]; R.append(PackedVector3Array([Vector3(-0.19, q[1], z), Vector3(0.19, q[1], z), Vector3(0.19, q[2], z), Vector3(-0.19, q[2], z)])); U.append(Vector2(z, float(q[1]) + 0.016)); L.append(Vector2(z, float(q[2])))
	loft("body", R); strip("body", U, -0.215, 0.215, -0.018); strip("body", L, -0.215, 0.215, -0.018)
	for sd: float in [-1.0, 1.0]:
		# передняя стойка: проушины бульдозерного отвала спереди, балка переднего моста, фланец шара
		pan("body", _x(sd, 0.25), _s(sd, [Vector2(3.99, 1.66), Vector2(4.11, 1.20), Vector2(4.13, 1.08), Vector2(4.06, 0.98), Vector2(4.05, 0.78), Vector2(4.13, 0.66), Vector2(4.06, 0.56), Vector2(3.94, 0.58), Vector2(3.74, 0.68), Vector2(3.60, 1.02), Vector2(3.32, 1.08), Vector2(3.08, 0.88), Vector2(2.87, 0.90), Vector2(2.87, 1.58), Vector2(3.20, 1.70)]), [], 0.03)
		for q: Vector2 in [PA, PB]: cyl("body", Vector3(sd * 0.235, q.y, q.x), Vector3(sd * 0.275, q.y, q.x), 0.085, 22); cyl("steel", Vector3(sd * 0.27, q.y, q.x), Vector3(sd * 0.30, q.y, q.x), 0.045, 18)
		pan("body", _x(sd, 0.15), _s(sd, [Vector2(3.90, 1.70), Vector2(4.04, 1.86), Vector2(4.18, 1.87), Vector2(4.27, 1.78), Vector2(4.23, 1.66), Vector2(4.06, 1.52), Vector2(3.92, 1.40)]), [], 0.03); cyl("steel", Vector3(sd * 0.12, 1.77, 4.18), Vector3(sd * 0.185, 1.77, 4.18), 0.040, 16)
		# седло цилиндров подъёма: две поперечные щёки с каждой стороны хребта
		for z: float in [0.70, 0.99]: pan("body", sheet(Vector3(0, 0, z), Vector3.RIGHT, Vector3.UP), rpoly([Vector2(sd * 0.18, 1.94), Vector2(sd * 0.44, 2.16), Vector2(sd * 0.66, 2.24), Vector2(sd * 0.68, 2.43), Vector2(sd * 0.48, 2.46), Vector2(sd * 0.18, 2.36)], 0.05), [], 0.030)
		cyl("steel", Vector3(sd * 0.56, 2.335, 0.655), Vector3(sd * 0.56, 2.335, 1.005), 0.045, 18); bx("body", Vector3(0.20, 0.03, 0.29), Vector3(sd * 0.30, 2.06, 0.83), Vector3(0, 0, sd * 0.70))
		# рукава к цилиндрам вдоль хребта
		for i in 4: tb("hose", bend([Vector3(sd * (0.215 + i * 0.024), 1.80, -0.82), Vector3(sd * (0.215 + i * 0.024), 2.06, 0.05), Vector3(sd * (0.215 + i * 0.024), 2.10 + i * 0.02, 0.50), Vector3(sd * (0.30 + i * 0.05), 2.62 + i * 0.03, 0.62), Vector3(sd * 0.56, 2.78, 0.76)], 0.16), 0.0125, 6)
		for z: float in [-0.35, 0.10]: rbx("steel", Vector3(0.13, 0.03, 0.04), Vector3(sd * 0.25, 1.96 + (z + 0.35) * 0.27, z), 0.005)
		# заднее уширение рамы: лонжерон с нижней полкой под опору балансира
		pan("body", _x(sd, 0.47), _s(sd, [Vector2(-0.90, 1.92), Vector2(-1.15, 1.80), Vector2(-1.50, 1.66), Vector2(-5.50, 1.64), Vector2(-5.50, 1.22), Vector2(-4.95, 1.14), Vector2(-4.30, 1.10), Vector2(-3.80, 1.03), Vector2(-3.50, 1.05), Vector2(-3.26, 1.00), Vector2(-3.24, 0.86), Vector2(-2.36, 0.86), Vector2(-2.26, 1.05), Vector2(-1.83, 1.25), Vector2(-1.19, 1.44), Vector2(-0.90, 1.55)]), [], 0.09)
		bx("body", Vector3(0.26, 0.030, 0.90), Vector3(sd * 0.44, 0.850, -2.80)); for z: float in [-2.45, -2.62, -2.96, -3.14]: bx("body", Vector3(0.10, 0.20, 0.014), Vector3(sd * 0.51, 0.965, z))
		for z: float in [-2.40, -2.55, -3.02, -3.18]: for x: float in [0.35, 0.53]: cyl("steel", Vector3(sd * x, 0.862, z), Vector3(sd * x, 0.885, z), 0.018, 6)
		quad("body", ([Vector3(0.19, 1.95, -0.86), Vector3(0.47, 1.90, -0.93), Vector3(0.47, 1.655, -1.52), Vector3(0.19, 1.66, -1.52)] if sd < 0.0 else [Vector3(0.19, 1.95, -0.86), Vector3(0.19, 1.66, -1.52), Vector3(0.47, 1.655, -1.52), Vector3(0.47, 1.90, -0.93)]).map(func(p: Vector3) -> Vector3: return Vector3(p.x * sd, p.y, p.z)))
		quad("body", [Vector3(sd * 0.19, 1.93, -0.87), Vector3(sd * 0.19, 1.52, -0.87), Vector3(sd * 0.47, 1.54, -0.90), Vector3(sd * 0.47, 1.91, -0.90)])
		# ресиверы под площадкой перед средним мостом
		var o := Vector3(sd * 0.76, 1.42, -0.62); turn("dark", o, o + Vector3(0, 0, -1), [Vector2(0.0, 0.0), Vector2(0.10, 0.012), Vector2(0.142, 0.05), Vector2(0.148, 0.09), Vector2(0.148, 0.55), Vector2(0.142, 0.59), Vector2(0.10, 0.628), Vector2(0.0, 0.64)], 26); for z: float in [-0.78, -1.10]: tb("steel", [Vector3(sd * 0.62, 1.60, z), Vector3(sd * 0.76, 1.575, z), Vector3(sd * 0.912, 1.42, z), Vector3(sd * 0.76, 1.268, z), Vector3(sd * 0.606, 1.42, z)], 0.008, 6); bx("body", Vector3(0.18, 0.05, 0.05), Vector3(sd * 0.55, 1.62, z))
		cyl("steel", o + Vector3(0, 0.03, 0.0), o + Vector3(0, 0.03, 0.03), 0.02, 10)
		# фары на стойках от носа рамы
		tb("body", bend([Vector3(sd * 0.22, 1.62, 3.90), Vector3(sd * 0.60, 1.78, 3.98), Vector3(sd * 0.93, 1.92, 4.00), Vector3(sd * 0.93, 2.06, 4.00)], 0.12), 0.022, 10); rbx("dark", Vector3(0.26, 0.18, 0.13), Vector3(sd * 0.95, 2.13, 3.99), 0.02); for e: float in [-0.058, 0.058]: cyl("lens", Vector3(sd * 0.95 + e, 2.13, 4.054), Vector3(sd * 0.95 + e, 2.13, 4.062), 0.048, 20)
		bx("amber", Vector3(0.05, 0.10, 0.02), Vector3(sd * 1.10, 2.13, 4.03))
		# крылья передних колёс с брызговиком
		strip("dark", [Vector2(3.80, 1.50), Vector2(3.66, 1.60), Vector2(3.45, 1.655), Vector2(3.20, 1.645), Vector2(3.00, 1.58), Vector2(2.86, 1.44), Vector2(2.76, 1.24)], sd * 0.80, sd * 1.29, 0.008); strip("rubber", [Vector2(2.765, 1.26), Vector2(2.72, 1.05), Vector2(2.70, 0.80)], sd * 0.80, sd * 1.29, 0.010); tb("dark", bend([Vector3(sd * 0.24, 1.45, 3.35), Vector3(sd * 0.60, 1.56, 3.35), Vector3(sd * 1.25, 1.63, 3.35)], 0.10), 0.020, 8)
	pan("body", sheet(Vector3(0, 0, 3.995), Vector3.RIGHT, Vector3.UP), rrect(-0.235, 0.80, 0.235, 1.70, 0.03), [rrect(-0.10, 1.14, 0.10, 1.40, 0.03)], 0.025); pan("body", sheet(Vector3(0, 0, 2.87), Vector3.LEFT, Vector3.UP), rrect(-0.25, 0.86, 0.25, 1.62, 0.04), [], 0.04)
	turn("steel", Vector3(0, BALL.y, 2.865), Vector3(0, BALL.y, 2.0), [Vector2(0.0, -0.02), Vector2(0.135, -0.02), Vector2(0.135, 0.018), Vector2(0.085, 0.020), Vector2(0.075, 0.05), Vector2(0.060, 0.05)], 26); bolts(Vector3(0, BALL.y, 2.845), Vector3(0, 0, -1), 0.110, 6, 0.015, 0.03)
	bar("body", Vector3(-0.44, 1.42, -5.46), Vector3(0.44, 1.42, -5.46), 0.09, 0.40); for z: float in [-1.62, -3.35, -4.50]: bar("body", Vector3(-0.44, 1.45, z), Vector3(0.44, 1.45, z), 0.12, 0.16)
	pan("body", sheet(Vector3(-0.21, 0, 0), Vector3.BACK, Vector3.UP), rpoly([Vector2(0.12, 1.82), Vector2(0.44, 1.82), Vector2(0.44, 2.18), Vector2(0.12, 2.12)], 0.04), [], 0.05); for z: float in [0.16, 0.40]: bx("body", Vector3(0.40, 0.17, 0.025), Vector3(-0.42, 1.99, z))
	cyl("steel", Vector3(-0.56, 1.99, 0.14), Vector3(-0.56, 1.99, 0.42), 0.032, 16)
	for i in 6: tb("hose", bend([Vector3(-0.10 + i * 0.04, 2.02, -0.70), Vector3(-0.10 + i * 0.04, 2.14, -0.82), Vector3(-0.12 + i * 0.05, 2.10, -1.02), Vector3(-0.12 + i * 0.05, 1.92, -1.12)], 0.08), 0.014, 6)
	rbx("steel", Vector3(0.42, 0.12, 0.16), Vector3(0, 2.00, -0.72), 0.01)      # гидрораспределитель перед кабиной

## Мост: балка с редуктором; передний — на пальце, со своими рулевыми цилиндрами и тягой, качается вместе с колёсами
func _axle(z: float) -> void:
	if true:
		cyl("dark", Vector3(-0.84, WY, z), Vector3(0.84, WY, z), 0.115, 24); turn("dark", Vector3(-0.24, WY, z), Vector3(1, WY, z), [Vector2(0.115, 0.0), Vector2(0.20, 0.03), Vector2(0.275, 0.10), Vector2(0.300, 0.18), Vector2(0.300, 0.30), Vector2(0.275, 0.38), Vector2(0.20, 0.45), Vector2(0.115, 0.48)], 32); bolts(Vector3(0.10, WY, z), Vector3(1, 0, 0), 0.285, 16, 0.010, 0.02)
		for sd: float in [-1.0, 1.0]: turn("dark", Vector3(sd * 0.70, WY, z), Vector3(sd * 0.90, WY, z), [Vector2(0.115, 0.0), Vector2(0.17, 0.02), Vector2(0.27, 0.08), Vector2(0.27, 0.17), Vector2(0.10, 0.18)], 28)
	if z < 0.0: return
	# передний мост: балка на пальце, рулевые цилиндры и поперечная тяга сзади
	rbx("dark", Vector3(0.36, 0.20, 0.46), Vector3(0, 0.96, 3.48), 0.03); tb("steel", [Vector3(-0.78, WY - 0.02, 3.16), Vector3(0.78, WY - 0.02, 3.16)], 0.026, 12)
	for sd: float in [-1.0, 1.0]: cyl("dark", Vector3(sd * 0.20, WY + 0.12, 3.20), Vector3(sd * 0.56, WY + 0.06, 3.17), 0.045, 18); cyl("chrome", Vector3(sd * 0.56, WY + 0.06, 3.17), Vector3(sd * 0.76, WY + 0.03, 3.16), 0.022, 14); cyl("dark", Vector3(sd * 0.80, WY - 0.17, 3.50), Vector3(sd * 0.80, WY + 0.17, 3.50), 0.060, 18)
## Балансир одного борта: качается на общей оси, на концах — задние мосты
func _bogie(sd: float) -> void:
	if true:
		var P: Array = []; for q: Vector2 in [Vector2(-0.45, 0.745), Vector2(0.45, 0.745), Vector2(0.64, 0.66), Vector2(0.80, 0.555), Vector2(1.12, 0.555), Vector2(1.12, 0.44), Vector2(0.72, 0.41), Vector2(0.50, 0.46), Vector2(-0.50, 0.46), Vector2(-0.72, 0.41), Vector2(-1.12, 0.44), Vector2(-1.12, 0.555), Vector2(-0.80, 0.555), Vector2(-0.64, 0.66)]: P.append(q + Vector2(BZ, 0))
		pan("dark", _x(sd, 0.63), _s(sd, P), [], 0.34); rbx("dark", Vector3(0.20, 0.10, 0.26), Vector3(sd * 0.46, 0.79, BZ), 0.02); turn("dark", Vector3(sd * 0.62, 0.60, BZ), Vector3(sd * 0.72, 0.60, BZ), [Vector2(0.0, 0.0), Vector2(0.125, 0.0), Vector2(0.125, 0.03), Vector2(0.085, 0.05), Vector2(0.05, 0.075), Vector2(0.0, 0.08)], 28); bolts(Vector3(sd * 0.65, 0.60, BZ), Vector3(sd, 0, 0), 0.105, 8, 0.010, 0.012)
		for e: float in [-1.0, 1.0]:
			var z := BZ + e * 1.005; rbx("dark", Vector3(0.24, 0.08, 0.22), Vector3(sd * 0.46, 0.60, z), 0.015); cyl("steel", Vector3(sd * 0.30, 0.50, z), Vector3(sd * 0.655, 0.50, z), 0.040, 18); for q: float in [-0.13, 0.13]: tb("steel", bend([Vector3(sd * 0.40, 0.58, z + q), Vector3(sd * 0.40, 0.86, z + q), Vector3(sd * 0.52, 0.86, z + q), Vector3(sd * 0.52, 0.58, z + q)], 0.05), 0.012, 6)
			rbx("dark", Vector3(0.10, 0.18, 0.12), Vector3(sd * 0.32, 0.92, z), 0.02); tb("steel", [Vector3(sd * 0.32, 0.98, z), Vector3(sd * 0.34, 1.00, BZ + e * 0.12)], 0.026, 12); for p: Vector3 in [Vector3(sd * 0.32, 0.98, z), Vector3(sd * 0.34, 1.00, BZ + e * 0.12)]: cyl("steel", p - Vector3(0.045, 0, 0), p + Vector3(0.045, 0, 0), 0.050, 18)
			turn("dark", Vector3(sd * 0.36, 0.80, z + e * 0.20), Vector3(sd * 0.36, 0.80, z + e * 0.40), [Vector2(0.0, 0.0), Vector2(0.075, 0.01), Vector2(0.080, 0.04), Vector2(0.080, 0.10), Vector2(0.0, 0.12)], 22)
func _axles() -> void:
	cyl("steel", Vector3(0, WY + 0.02, 3.18), Vector3(0, 0.98, 2.40), 0.045, 16); cyl("steel", Vector3(-0.70, 0.60, BZ), Vector3(0.70, 0.60, BZ), 0.058, 22)      # вал переднего моста, общая ось балансиров, карданы
	_shaft(Vector3(0.0, 0.80, -1.50), Vector3(0.0, 1.05, -0.30)); _shaft(Vector3(0.0, 0.78, -3.48), Vector3(0.0, 0.78, -2.10)); _shaft(Vector3(0, 1.34, -0.25), Vector3(0, 1.10, 2.10)); _shaft(Vector3(0, 1.08, 2.15), Vector3(0, WY + 0.02, 3.22)); rbx("dark", Vector3(0.24, 0.34, 0.22), Vector3(0, 1.18, -0.30), 0.03); bar("body", Vector3(0, 1.36, -0.30), Vector3(0, 1.72, -0.30), 0.20, 0.10)
	rbx("dark", Vector3(0.62, 0.62, 1.05), Vector3(0, 1.32, -2.30), 0.05); for i in 6: bx("dark", Vector3(0.66, 0.02, 1.0), Vector3(0, 1.10 + i * 0.09, -2.30))
	rbx("dark", Vector3(0.56, 0.62, 1.30), Vector3(0, 1.46, -3.95), 0.05)      # КПП и двигатель под полом
func _shaft(a: Vector3, b: Vector3) -> void:
	var d := (b - a).normalized(); cyl("dark", a + d * 0.12, b - d * 0.12, 0.042, 16)
	for p: Array in [[a, 1.0], [b, -1.0]]: var o: Vector3 = p[0]; var n: Vector3 = d * float(p[1]); cyl("steel", o, o + n * 0.025, 0.080, 20); bolts(o + n * 0.025, n, 0.062, 8, 0.008, 0.010); rbx("steel", Vector3(0.09, 0.09, 0.09), o + n * 0.085, 0.02)

func _wheel() -> void:
	var w := 0.215; turn("tyre", Vector3(-w, 0, 0), Vector3(w, 0, 0), [Vector2(0.312, 0.060), Vector2(0.36, 0.030), Vector2(0.45, 0.006), Vector2(0.54, 0.0), Vector2(0.62, 0.012), Vector2(0.672, 0.036), Vector2(0.700, 0.080), Vector2(0.710, 0.215), Vector2(0.700, 0.350), Vector2(0.672, 0.394), Vector2(0.62, 0.418), Vector2(0.54, 0.430), Vector2(0.45, 0.424), Vector2(0.36, 0.400), Vector2(0.312, 0.370)], 56)
	for i in 20:
		for sd: float in [-1.0, 1.0]:
			var a0 := TAU * (i + (0.5 if sd > 0.0 else 0.0)) / 20.0; var R: Array = []      # «ёлочка» 16.00-24: грунтозацепы от середины к плечу
			for q: Array in [[0.012, 0.0, WR, 0.048], [0.070, 0.050, WR, 0.052], [0.140, 0.095, WR - 0.002, 0.056], [0.192, 0.120, 0.724, 0.056], [0.214, 0.125, 0.680, 0.050], [0.221, 0.125, 0.610, 0.036]]:
				var r: float = q[2]; var ri := (0.690 if r > 0.72 else r - 0.045); var x: float = sd * q[0]; var xi: float = sd * (q[0] if r > 0.72 else q[0] - 0.035); var h: float = q[3] / r; var c := a0 + float(q[1]) * 1.5; R.append(PackedVector3Array([Vector3(xi, cos(c - h) * ri, sin(c - h) * ri), Vector3(x, cos(c - h * 0.86) * r, sin(c - h * 0.86) * r), Vector3(x, cos(c + h * 0.86) * r, sin(c + h * 0.86) * r), Vector3(xi, cos(c + h) * ri, sin(c + h) * ri)]))
			loft("tyre", R)
	for sd: float in [-1.0, 1.0]: turn("dark", Vector3(sd * 0.190, 0, 0), Vector3(sd * 0.02, 0, 0), [Vector2(0.318, 0.0), Vector2(0.350, 0.0), Vector2(0.358, 0.010), Vector2(0.350, 0.024), Vector2(0.325, 0.030), Vector2(0.300, 0.034), Vector2(0.290, 0.055), Vector2(0.286, 0.17), Vector2(0.276, 0.17), Vector2(0.279, 0.05), Vector2(0.297, 0.028), Vector2(0.318, 0.0)], 44)
	turn("dark", Vector3(0.030, 0, 0), Vector3(0.24, 0, 0), [Vector2(0.288, 0.0), Vector2(0.288, 0.018), Vector2(0.268, 0.030), Vector2(0.200, 0.036), Vector2(0.186, 0.050)], 40); bolts(Vector3(0.066, 0, 0), Vector3.RIGHT, 0.232, 12, 0.016, 0.028)
	turn("dark", Vector3(0.06, 0, 0), Vector3(0.30, 0, 0), [Vector2(0.188, 0.0), Vector2(0.188, 0.055), Vector2(0.170, 0.080), Vector2(0.120, 0.100), Vector2(0.110, 0.118), Vector2(0.0, 0.122)], 32); bolts(Vector3(0.158, 0, 0), Vector3.RIGHT, 0.090, 6, 0.009, 0.028); turn("dark", Vector3(-0.22, 0, 0), Vector3(-0.02, 0, 0), [Vector2(0.17, 0.0), Vector2(0.255, 0.03), Vector2(0.255, 0.14), Vector2(0.20, 0.20)], 30)
	cyl("bright", Vector3(0.06, 0.262, 0.04), Vector3(0.125, 0.285, 0.045), 0.007, 8)

# ================= капот, площадки =================
static func _hr(z: float, tilt: float) -> PackedVector3Array:      # сечение капота; tilt — наклон кормы
	var P := PackedVector3Array(); for q: Vector2 in [Vector2(-0.58, 1.62), Vector2(0.58, 1.62), Vector2(0.58, 2.62), Vector2(0.565, 2.67), Vector2(0.33, 2.80), Vector2(-0.33, 2.80), Vector2(-0.565, 2.67), Vector2(-0.58, 2.62)]: P.append(Vector3(q.x, q.y, z - (2.80 - q.y) * tilt))
	return P
func _hood() -> void:
	# передний короб за кабиной, скошенный к кабине, и капот двигателя
	var B: Array = []; for q: Array in [[-2.72, 2.93], [-3.27, 2.66], [-3.66, 2.66]]: B.append(PackedVector3Array([Vector3(-0.60, 1.62, q[0]), Vector3(0.60, 1.62, q[0]), Vector3(0.60, q[1], q[0]), Vector3(-0.60, q[1], q[0])]))
	loft("body", B); loft("body", [_hr(-3.66, 0.0), _hr(-4.72, 0.0)]); loft("body", [_hr(-4.73, 0.0), _hr(-5.20, 0.40)]); bar("black", Vector3(-0.34, 2.80, -4.725), Vector3(0.34, 2.80, -4.725), 0.012, 0.012); bar("black", Vector3(0.0, 2.803, -3.68), Vector3(0.0, 2.803, -4.70), 0.012, 0.008)
	rbx("body", Vector3(0.52, 0.11, 0.44), Vector3(0, 2.83, -4.98), 0.03, Vector3(-0.10, 0, 0)); for sd: float in [-1.0, 1.0]: for z: float in [-3.85, -4.50]: tb("black", bend([Vector3(sd * 0.16, 2.80, z - 0.06), Vector3(sd * 0.16, 2.84, z - 0.06), Vector3(sd * 0.16, 2.84, z + 0.06), Vector3(sd * 0.16, 2.80, z + 0.06)], 0.02), 0.008, 6)
	for sd: float in [-1.0, 1.0]:
		var X := _x(sd, 0.583); pan("core", X, _s(sd, [Vector2(-3.82, 2.09), Vector2(-3.82, 2.40), Vector2(-4.44, 2.40), Vector2(-4.44, 2.09)]), [], 0.004); for i in 11: bar("dark", Vector3(sd * 0.588, 2.105 + i * 0.028, -3.83), Vector3(sd * 0.588, 2.105 + i * 0.028, -4.43), 0.010, 0.006)
		tb("body", [X * Vector3(sd * 3.81, 2.08, 0.003), X * Vector3(sd * 4.45, 2.08, 0.003), X * Vector3(sd * 4.45, 2.41, 0.003), X * Vector3(sd * 3.81, 2.41, 0.003), X * Vector3(sd * 3.81, 2.08, 0.003)], 0.008, 6, false)
		for z: float in [-3.66, -4.56]: bar("black", Vector3(sd * 0.584, 1.98, z), Vector3(sd * 0.584, 2.62, z), 0.004, 0.006)
		bar("black", Vector3(sd * 0.584, 1.985, -3.66), Vector3(sd * 0.584, 1.985, -4.56), 0.004, 0.006); for z: float in [-3.92, -4.36]: rbx("black", Vector3(0.018, 0.034, 0.20), Vector3(sd * 0.592, 2.035, z), 0.007)
		for z: float in [-3.72, -4.50]: cyl("chrome", Vector3(sd * 0.58, 2.04, z), Vector3(sd * 0.592, 2.04, z), 0.013, 14)
		# нижние щитки под площадкой, с ручками и защёлками
		pan("body", _x(sd, 0.62), _s(sd, [Vector2(-1.52, 1.93), Vector2(-5.30, 1.93), Vector2(-5.52, 1.42), Vector2(-4.72, 1.52), Vector2(-3.40, 1.50), Vector2(-2.60, 1.50), Vector2(-1.90, 1.44), Vector2(-1.52, 1.56)]), [], 0.03)
		for z: float in [-2.05, -2.90, -3.75, -4.60]: bar("black", Vector3(sd * 0.622, 1.53, z), Vector3(sd * 0.622, 1.92, z), 0.004, 0.007); for q: float in [-0.22, -0.60]: tb("dark", bend([Vector3(sd * 0.62, 1.66, z - q), Vector3(sd * 0.650, 1.66, z - q), Vector3(sd * 0.650, 1.60, z - q), Vector3(sd * 0.62, 1.60, z - q)], 0.015), 0.006, 6)
		# задний фонарь и рабочая фара на углу кормы
		rbx("black", Vector3(0.15, 0.09, 0.05), Vector3(sd * 0.50, 1.80, -5.63), 0.012); cyl("red", Vector3(sd * 0.535, 1.80, -5.65), Vector3(sd * 0.535, 1.80, -5.662), 0.032, 18); cyl("amber", Vector3(sd * 0.465, 1.80, -5.65), Vector3(sd * 0.465, 1.80, -5.662), 0.032, 18); lamp(Vector3(sd * 0.70, 2.55, -5.18), Vector3(sd * 0.1, -0.25, -1), 0.065); tb("dark", [Vector3(sd * 0.56, 2.44, -5.14), Vector3(sd * 0.70, 2.44, -5.14)], 0.012, 6)
	# наклонная корма с сеткой радиатора
	var Q := sheet(Vector3(0, 1.62, -5.20 - 1.18 * 0.40), Vector3.LEFT, Vector3(0, 1.0, 0.40)); pan("body", Q.translated_local(Vector3(0, 0, 0.022)), rrect(-0.56, 0.02, 0.56, 1.06, 0.02), [rrect(-0.40, 0.14, 0.40, 0.95, 0.03)], 0.03); pan("core", Q.translated_local(Vector3(0, 0, 0.003)), rrect(-0.42, 0.12, 0.42, 0.97, 0.02), [], 0.002); mesh_guard("dark", Q * Transform3D(Basis.IDENTITY, Vector3(-0.40, 0.14, 0.012)), 0.80, 0.81, 0.032, 0.0022)
	pan("body", sheet(Vector3(0, 1.20, -5.56), Vector3.LEFT, Vector3.UP), rrect(-0.62, 0.0, 0.62, 0.46, 0.02), [], 0.03)
	# предочиститель воздуха, выхлопная труба у правого переднего угла
	turn("dark", Vector3(0.14, 2.65, -3.36), Vector3(0.14, 3.0, -3.36), [Vector2(0.09, 0.0), Vector2(0.09, 0.06), Vector2(0.145, 0.07), Vector2(0.155, 0.085), Vector2(0.155, 0.10), Vector2(0.0, 0.10)], 28); turn("glass", Vector3(0.14, 2.75, -3.36), Vector3(0.14, 3.0, -3.36), [Vector2(0.148, 0.0), Vector2(0.148, 0.075)], 28); turn("dark", Vector3(0.14, 2.825, -3.36), Vector3(0.14, 3.2, -3.36), [Vector2(0.0, 0.0), Vector2(0.158, 0.0), Vector2(0.158, 0.014), Vector2(0.06, 0.030), Vector2(0.0, 0.032)], 28)
	var e := Vector3(-0.70, 0, -3.42); turn("dark", e + Vector3(0, 1.98, 0), e + Vector3(0, 2.98, 0), [Vector2(0.0, 0.0), Vector2(0.085, 0.0), Vector2(0.095, 0.02), Vector2(0.095, 0.74), Vector2(0.085, 0.76), Vector2(0.052, 0.80), Vector2(0.050, 1.30)], 26); tb("dark", bend([e + Vector3(0, 3.20, 0), e + Vector3(0, 3.40, 0), e + Vector3(0, 3.50, -0.10)], 0.08), 0.050, 18); for y: float in [2.12, 2.56]: turn("steel", e + Vector3(0, y, 0), e + Vector3(0, y + 1, 0), [Vector2(0.095, 0.0), Vector2(0.101, 0.0), Vector2(0.101, 0.03), Vector2(0.095, 0.03)], 26); bx("body", Vector3(0.06, 0.03, 0.08), e + Vector3(0.095, y + 0.015, 0))

func _decks() -> void:
	for sd: float in [-1.0, 1.0]:
		# площадка: окантовка, у двери — сетчатый настил, дальше рифлёный лист
		pan("dark", _x(sd, 1.25), _s(sd, [Vector2(-1.10, 1.97), Vector2(-4.47, 1.97), Vector2(-4.47, 1.87), Vector2(-1.10, 1.87)]), [], 0.012); pan("dark", _x(sd, 0.87), _s(sd, [Vector2(-1.10, 1.965), Vector2(-4.47, 1.965), Vector2(-4.47, 1.90), Vector2(-1.10, 1.90)]), [], 0.010); bar("dark", Vector3(sd * 0.87, 1.92, -1.105), Vector3(sd * 1.25, 1.92, -1.105), 0.010, 0.10)
		mesh_guard("dark", sheet(Vector3(sd * 0.87 if sd > 0.0 else -1.25, 1.955, -2.02), Vector3.RIGHT, Vector3.BACK), 0.38, 0.92, 0.038, 0.0045); bx("dark", Vector3(0.38, 0.006, 2.44), Vector3(sd * 1.06, 1.957, -3.25))
		for i in 26: for q in 4: bx("dark", Vector3(0.050, 0.004, 0.010), Vector3(sd * (0.93 + q * 0.085), 1.962, -2.12 - i * 0.090), Vector3(0, (0.7 if (i + q) % 2 == 0 else -0.7), 0))
		for z: float in [-1.60, -2.45, -3.30, -4.15]: bar("dark", Vector3(sd * 0.62, 1.90, z), Vector3(sd * 1.24, 1.90, z), 0.06, 0.07); quad("dark", [Vector3(sd * 0.64, 1.87, z), Vector3(sd * 0.64, 1.70, z), Vector3(sd * 0.80, 1.85, z), Vector3(sd * 0.95, 1.87, z)])
		# перила
		tb("dark", bend([Vector3(sd * 1.235, 1.96, -1.14), Vector3(sd * 1.235, 2.88, -1.12), Vector3(sd * 1.235, 2.88, -4.45), Vector3(sd * 1.235, 2.06, -5.26), Vector3(sd * 1.235, 1.23, -5.26)], 0.09), 0.019, 10); tb("dark", [Vector3(sd * 1.235, 2.42, -1.13), Vector3(sd * 1.235, 2.42, -1.52)], 0.013, 8); tb("dark", [Vector3(sd * 1.235, 2.42, -2.91), Vector3(sd * 1.235, 2.42, -4.42)], 0.013, 8)
		for z: float in [-1.52, -2.91, -3.66, -4.42]: tb("dark", [Vector3(sd * 1.235, 1.90, z), Vector3(sd * 1.235, 2.88, z)], 0.016, 8)
		# трап: косоуры, ступени из просечки, подвесная нижняя
		for x: float in [0.88, 1.245]: bar("dark", Vector3(sd * x, 1.93, -4.45), Vector3(sd * x, 0.79, -5.73), 0.012, 0.14)
		for i in 5: var t := (i + 0.75) / 5.0; var c := Vector3(sd * 1.0625, lerpf(1.95, 0.79, t), lerpf(-4.47, -5.73, t)); bx("dark", Vector3(0.36, 0.030, 0.17), c); for j in 5: bx("steel", Vector3(0.33, 0.008, 0.006), c + Vector3(0, 0.018, -0.07 + j * 0.035))
		for x: float in [0.91, 1.215]: tb("hose", bend([Vector3(sd * x, 0.84, -5.70), Vector3(sd * x, 0.62, -5.78), Vector3(sd * x, 0.50, -5.86)], 0.05), 0.012, 6)
		bx("dark", Vector3(0.36, 0.035, 0.16), Vector3(sd * 1.0625, 0.485, -5.88)); for j in 4: bx("steel", Vector3(0.33, 0.008, 0.006), Vector3(sd * 1.0625, 0.506, -5.94 + j * 0.04))
		# поручень у переднего угла кабины
		tb("dark", bend([Vector3(sd * 0.92, 1.98, -0.98), Vector3(sd * 0.98, 2.56, -0.94), Vector3(sd * 0.98, 2.56, -1.12), Vector3(sd * 1.235, 2.56, -1.13)], 0.05), 0.014, 8)

# ================= кабина =================
func _cab(f: Node3D) -> void:
	bx("dark", Vector3(1.68, 0.09, 1.58), Vector3(0, FL - 0.055, -1.90)); bx("dark", Vector3(0.90, 0.05, 0.12), Vector3(0, FL - 0.035, -1.075)); for x: float in [-0.62, 0.62]: for z: float in [-1.35, -2.50]: cyl("rubber", Vector3(x, 1.93, z), Vector3(x, 2.00, z), 0.07, 18)
	for sd: float in [-1.0, 1.0]:
		var X := _x(sd, 0.84); var a := rpoly(Array(_s(sd, [Vector2(-1.085, 2.12), Vector2(-0.915, 3.60), Vector2(-1.50, 3.60), Vector2(-1.69, 2.12)])), 0.03); var o := _s(sd, [Vector2(-1.80, 2.10), Vector2(-1.61, 3.64), Vector2(-2.44, 3.64), Vector2(-2.44, 2.10)])
		pan("dark", X, _s(sd, [Vector2(-1.035, 2.0), Vector2(-0.845, 3.73), Vector2(-2.69, 3.73), Vector2(-2.69, 2.0)]), [a, o], 0.045, "liner"); pane(X, a)
		# дверь-купе: рама со стеклом на роликах, сдвигается вперёд
		var dn := _node("door_l" if sd > 0.0 else "door_r", f, Vector3.ZERO); var kk := k; k = Kit.new(); var D := _x(sd, 0.872); var w := rpoly(Array(_s(sd, [Vector2(-1.815, 2.17), Vector2(-1.625, 3.58), Vector2(-2.40, 3.58), Vector2(-2.40, 2.17)])), 0.03)
		pan("dark", D, _s(sd, [Vector2(-1.735, 2.055), Vector2(-1.535, 3.665), Vector2(-2.50, 3.665), Vector2(-2.50, 2.055)]), [w], 0.026, "black"); pane(D, w); rbx("black", Vector3(0.028, 0.17, 0.040), Vector3(sd * 0.884, 2.86, -2.45), 0.010); rbx("black", Vector3(0.028, 0.17, 0.040), Vector3(sd * 0.835, 2.86, -2.45), 0.010); _flush(dn, "sdm25_door"); k = kk
		bar("dark", Vector3(sd * 0.862, 3.690, -0.95), Vector3(sd * 0.862, 3.690, -2.55), 0.05, 0.030); bar("steel", Vector3(sd * 0.862, 2.035, -1.02), Vector3(sd * 0.862, 2.035, -2.55), 0.05, 0.014)
		# зеркала на кронштейнах, подфарник
		tb("dark", bend([Vector3(sd * 0.85, 3.52, -0.86), Vector3(sd * 1.14, 3.56, -0.70), Vector3(sd * 1.14, 3.02, -0.70), Vector3(sd * 0.87, 2.98, -0.93)], 0.05), 0.012, 8); mir(Vector3(sd * 1.13, 3.29, -0.68), Vector3(0, FL + 1.19, -2.05), 0.21, 0.40, 0.055, Vector3(sd * 0.03, -0.10, -1))
		for i in 3: var x := sd * (0.40 + i * 0.165); rbx("black", Vector3(0.12, 0.12, 0.075), Vector3(x, 3.60, -0.72), 0.012, Vector3(0.12, 0, 0)); bx("lens", Vector3(0.098, 0.098, 0.004), Vector3(x, 3.596, -0.681), Vector3(0.12, 0, 0)); bx("dark", Vector3(0.03, 0.06, 0.03), Vector3(x, 3.69, -0.74))
		lamp(Vector3(sd * 0.66, 3.80, -2.75), Vector3(0, -0.35, -1), 0.070); tb("steel", [Vector3(sd * 0.72, 3.98, -0.95), Vector3(sd * 0.72, 4.02, -0.95), Vector3(sd * 0.72, 4.02, -1.03), Vector3(sd * 0.72, 3.98, -1.03)], 0.010, 6); tb("steel", [Vector3(sd * 0.72, 3.98, -2.42), Vector3(sd * 0.72, 4.02, -2.42), Vector3(sd * 0.72, 4.02, -2.50), Vector3(sd * 0.72, 3.98, -2.50)], 0.010, 6)
		# стёкла в скошенных передних углах пола: видно нож
		quad("glass", ([Vector3(0.45, FL, -1.02), Vector3(0.82, FL, -1.05), Vector3(0.82, FL, -1.12), Vector3(0.62, FL, -1.12)] if sd < 0.0 else [Vector3(0.45, FL, -1.02), Vector3(0.62, FL, -1.12), Vector3(0.82, FL, -1.12), Vector3(0.82, FL, -1.05)]).map(func(p: Vector3) -> Vector3: return Vector3(p.x * sd, p.y, p.z)), 0.006)
	# лобовое стекло во всю ширину, над ним чёрная полоса под козырьком
	var W := sheet(Vector3(0, 2.0, -1.035), Vector3.RIGHT, Vector3(0, 1.73, 0.19)); var h := rrect(-0.76, 0.07, 0.76, 1.46, 0.03); pan("dark", W, rrect(-0.84, 0.0, 0.84, 1.74, 0.005), [h], 0.045, "liner"); pane(W, h)
	for x: float in [-0.10, 0.12]: tb("black", [W * Vector3(x, 1.52, 0.02), W * Vector3(x + 0.05, 1.45, 0.035), W * Vector3(x + 0.20, 0.86, 0.020)], 0.008, 6); tb("black", [W * Vector3(x + 0.09, 1.20, 0.012), W * Vector3(x + 0.31, 0.52, 0.012)], 0.007, 6)
	rbx("black", Vector3(0.34, 0.09, 0.06), W * Vector3(0.0, 1.55, 0.02), 0.02)
	var Rr := sheet(Vector3(0, 2.0, -2.69), Vector3.LEFT, Vector3.UP); var rw := rrect(-0.72, 0.80, 0.72, 1.60, 0.04); pan("dark", Rr, rrect(-0.84, 0.0, 0.84, 1.73, 0.005), [rw], 0.045, "wood"); pane(Rr, rw); tb("black", [Rr * Vector3(0.0, 1.62, 0.02), Rr * Vector3(0.22, 1.05, 0.016)], 0.008, 6)
	# крыша с выносом вперёд, люк-вентилятор, маяк
	loft("dark", [ring(-0.86, -2.71, 0.86, -0.83, 0.02, 3.70), ring(-0.88, -2.73, 0.88, -0.63, 0.02, 3.73), ring(-0.88, -2.73, 0.88, -0.63, 0.02, 3.955), ring(-0.85, -2.70, 0.85, -0.67, 0.02, 3.985)]); turn("dark", Vector3(0.10, 3.98, -1.75), Vector3(0.10, 5.0, -1.75), [Vector2(0.26, 0.0), Vector2(0.27, 0.05), Vector2(0.20, 0.085), Vector2(0.0, 0.095)], 32)
	turn("black", Vector3(-0.55, 3.98, -2.45), Vector3(-0.55, 5.0, -2.45), [Vector2(0.065, 0.0), Vector2(0.065, 0.03), Vector2(0.0, 0.03)], 20); turn("amber", Vector3(-0.55, 4.01, -2.45), Vector3(-0.55, 5.0, -2.45), [Vector2(0.055, 0.0), Vector2(0.055, 0.09), Vector2(0.040, 0.125), Vector2(0.0, 0.135)], 22)

func _cabin() -> void:
	bx("mat", Vector3(1.58, 0.010, 1.46), Vector3(0, FL + 0.005, -1.91)); bx("mat", Vector3(0.88, 0.010, 0.13), Vector3(0, FL + 0.005, -1.11)); for i in 13: for j in 12: cyl("mat", Vector3(-0.72 + i * 0.12, FL + 0.009, -1.24 - j * 0.12), Vector3(-0.72 + i * 0.12, FL + 0.013, -1.24 - j * 0.12), 0.018, 8)
	quad("liner2", [Vector3(-0.80, 3.685, -0.90), Vector3(0.80, 3.685, -0.90), Vector3(0.80, 3.685, -2.64), Vector3(-0.80, 3.685, -2.64)])
	# колонка с овальным щитком: экран с тремя приборами, клавиши по бокам, ряд переключателей под ним
	rbx("liner2", Vector3(0.20, 0.62, 0.13), Vector3(0, FL + 0.32, -1.255), 0.03, Vector3(-0.10, 0, 0)); rbx("liner2", Vector3(0.44, 0.17, 0.17), Vector3(0, FL + 0.09, -1.22), 0.03); var X := sheet(Vector3(0, 2.775, -1.335), Vector3.LEFT, Vector3(0, 0.86, 0.50)); var O := PackedVector2Array(); for i in 36: var a := TAU * i / 36.0; O.append(Vector2(cos(a) * 0.200, sin(a) * 0.128 + 0.010 * cos(2.0 * a)))
	loft("liner2", [_ov(X, O, 1.0, 0.0), _ov(X, O, 1.03, -0.020), _ov(X, O, 0.96, -0.075), _ov(X, O, 0.60, -0.125)]); pan("black", X.translated_local(Vector3(0, 0, 0.004)), rrect(-0.115, -0.045, 0.115, 0.085, 0.012), [], 0.004); display(X.translated_local(Vector3(0, 0.020, 0.0048)), 0.210, 0.112, "grader")
	var G := X.translated_local(Vector3(0, 0, 0.0055)); gauge(G, Vector2(0.0, 0.030), 0.034, 0.42, "rpm"); gauge(G, Vector2(-0.070, 0.012), 0.025, 0.62, "temp"); gauge(G, Vector2(0.070, 0.012), 0.025, 0.55, "fuel")
	for sd: float in [-1.0, 1.0]: for i in 3: pan("black", X.translated_local(Vector3(0, 0, 0.007)), rrect(sd * 0.142 - 0.014, -0.030 + i * 0.036, sd * 0.142 + 0.014, -0.002 + i * 0.036, 0.004), [], 0.006); button(X, Vector2(sd * 0.142, -0.016 + i * 0.036), ["green", "amber", "white"][i], 0.0035)
	for i in 6: pan("red" if i == 5 else "black", X.translated_local(Vector3(0, 0, 0.009)), rrect(-0.098 + i * 0.034, -0.098, -0.070 + i * 0.034, -0.060, 0.004), [], 0.008); if i < 5: pan("white", X.translated_local(Vector3(0, 0, 0.0096)), rrect(-0.088 + i * 0.034, -0.078, -0.080 + i * 0.034, -0.070, 0.002), [], 0.0006)
	# трёхспицевый руль с ручкой, рычаг поворотов слева
	var c := Vector3(0, 2.76, -1.505); var n := Vector3(0, 0.93, -0.36).normalized(); var u := Vector3.RIGHT; var w := n.cross(u); var R: Array = []; cyl("black", Vector3(0, 2.56, -1.36), c - n * 0.02, 0.028, 18)
	for i in 49: var a := TAU * i / 48.0; R.append(c + (u * cos(a) + w * sin(a)) * 0.205)
	tb("black", R, 0.0145, 12, false); for i in 3: var a := PI / 2.0 + TAU * i / 3.0; bar("black", c - n * 0.010, c + (u * cos(a) + w * sin(a)) * 0.198, 0.040, 0.014)
	turn("black", c - n * 0.030, c + n * 0.02, [Vector2(0.0, 0.0), Vector2(0.050, 0.0), Vector2(0.055, 0.025), Vector2(0.044, 0.045), Vector2(0.0, 0.050)], 24); var kn := c + (u * -0.72 + w * 0.70).normalized() * 0.200; turn("black", kn, kn + n, [Vector2(0.011, 0.0), Vector2(0.011, 0.02), Vector2(0.024, 0.03), Vector2(0.027, 0.05), Vector2(0.018, 0.064), Vector2(0.0, 0.068)], 18)
	tb("black", [Vector3(0.03, 2.66, -1.42), Vector3(0.13, 2.68, -1.44), Vector3(0.205, 2.695, -1.46)], 0.007, 8); cyl("black", Vector3(0.165, 2.688, -1.45), Vector3(0.232, 2.702, -1.468), 0.012, 12)
	# рычаги рабочих органов: по пять с каждой стороны колонки, на поперечном валу, у пола — гофры
	for sd: float in [-1.0, 1.0]:
		cyl("steel", Vector3(sd * 0.11, FL + 0.115, -1.195), Vector3(sd * 0.46, FL + 0.115, -1.195), 0.016, 14); rbx("liner2", Vector3(0.36, 0.09, 0.14), Vector3(sd * 0.285, FL + 0.055, -1.19), 0.02)
		for i in 5:
			var b := Vector3(sd * (0.135 + i * 0.070), FL + 0.10, -1.195); var t := Vector3(sd * (0.235 + i * 0.058), FL + 0.79 - i * 0.022, -1.50 + i * 0.010); tb("steel", bend([b, b + Vector3(sd * 0.004, 0.26, -0.05), t - Vector3(0, 0.22, -0.085), t], 0.10), 0.0075, 8)
			turn("rubber", b - Vector3(0, 0.01, 0), b + Vector3(0, 1, -0.10), [Vector2(0.032, 0.0), Vector2(0.034, 0.012), Vector2(0.024, 0.022), Vector2(0.027, 0.034), Vector2(0.018, 0.044), Vector2(0.020, 0.056), Vector2(0.009, 0.066)], 16); turn("black", t - Vector3(0, 0.012, 0), t + Vector3(0, 1, -0.4), [Vector2(0.0, 0.0), Vector2(0.012, 0.0), Vector2(0.021, 0.012), Vector2(0.0235, 0.026), Vector2(0.019, 0.041), Vector2(0.0, 0.049)], 16)
	# педали: слева — сцепление (замедлитель), справа — тормоз и подача топлива
	for q: Array in [[0.33, 0.075, 0.09], [-0.27, 0.085, 0.09], [-0.42, 0.070, 0.21]]: rbx("rubber", Vector3(q[1], 0.020, q[2]), Vector3(q[0], FL + 0.17, -1.36), 0.007, Vector3(-0.72, 0, 0)); tb("steel", [Vector3(q[0], FL + 0.165, -1.35), Vector3(q[0], FL + 0.10, -1.29), Vector3(q[0], FL + 0.01, -1.27)], 0.010, 8); for j in 4: bx("steel", Vector3(float(q[1]) * 0.9, 0.004, 0.006), Vector3(q[0], FL + 0.17, -1.36) + Basis(Vector3.RIGHT, -0.72) * Vector3(0, 0.011, (j - 1.5) * float(q[2]) * 0.23))
	seat(Vector3(0, FL + 0.01, -2.10), 0.0); rbx("liner", Vector3(0.46, 0.16, 0.46), Vector3(0, FL + 0.09, -2.12), 0.02)
	# откидное второе сиденье у правой стенки, стояночный тормоз, пульт хода справа
	F = Transform3D(Basis.IDENTITY, Vector3(-0.60, 0, -2.38)); _cushion(Vector3(0, FL + 0.56, -0.10), Vector3(0.36, 0.40, 0.08), Vector3(-0.08, 0, 0)); _cushion(Vector3(0, FL + 0.58, 0.02), Vector3(0.36, 0.36, 0.07), Vector3(-0.05, 0, 0)); bx("black", Vector3(0.30, 0.34, 0.03), Vector3(0, FL + 0.20, -0.06)); F = Transform3D.IDENTITY
	rbx("liner2", Vector3(0.15, 0.44, 0.40), Vector3(-0.42, FL + 0.22, -1.92), 0.025); pan("black", sheet(Vector3(-0.42, FL + 0.442, -1.92), Vector3.LEFT, Vector3.BACK), rrect(-0.055, -0.17, 0.055, 0.17, 0.012), [], 0.003); stick(Vector3(-0.42, FL + 0.443, -1.82), Vector3(-0.06, 0, 0), 0.20, false); for i in 4: switch_(sheet(Vector3(-0.42, FL + 0.443, -1.98), Vector3.LEFT, Vector3.BACK), Vector2(-0.036 + i * 0.024, -0.02), i % 2 == 0)
	tb("steel", [Vector3(0.36, FL + 0.03, -1.95), Vector3(0.36, FL + 0.30, -1.88), Vector3(0.36, FL + 0.46, -1.80)], 0.011, 8); cyl("red", Vector3(0.36, FL + 0.44, -1.812), Vector3(0.36, FL + 0.55, -1.755), 0.017, 14)
	# огнетушитель, бачок омывателя, задняя стенка, шторки, плафон, вентилятор
	turn("red", Vector3(0.70, FL + 0.03, -2.56), Vector3(0.70, 3.9, -2.56), [Vector2(0.0, 0.0), Vector2(0.060, 0.0), Vector2(0.066, 0.02), Vector2(0.066, 0.36), Vector2(0.040, 0.41), Vector2(0.018, 0.43), Vector2(0.018, 0.47), Vector2(0.0, 0.47)], 22); rbx("black", Vector3(0.03, 0.05, 0.12), Vector3(0.70, FL + 0.51, -2.53), 0.008); tb("hose", bend([Vector3(0.70, FL + 0.48, -2.52), Vector3(0.78, FL + 0.46, -2.46), Vector3(0.775, FL + 0.16, -2.48)], 0.05), 0.010, 6)
	rbx("blue", Vector3(0.20, 0.20, 0.09), Vector3(0.40, FL + 0.32, -2.58), 0.03); cyl("black", Vector3(0.40, FL + 0.42, -2.58), Vector3(0.40, FL + 0.445, -2.58), 0.025, 16); rbx("wood", Vector3(1.56, 0.70, 0.03), Vector3(0, FL + 0.37, -2.635), 0.006)
	for x: float in [-0.40, 0.40]: cyl("black", Vector3(x - 0.30, 3.50, -0.925), Vector3(x + 0.30, 3.50, -0.925), 0.022, 12); bx("black", Vector3(0.60, 0.10, 0.004), Vector3(x, 3.45, -0.93))
	rbx("white", Vector3(0.18, 0.022, 0.09), Vector3(0, 3.672, -1.70), 0.008); tb("black", [Vector3(0.62, 3.67, -1.05), Vector3(0.62, 3.52, -1.08)], 0.008, 6); turn("black", Vector3(0.62, 3.46, -1.04), Vector3(0.55, 3.45, -1.5), [Vector2(0.0, 0.0), Vector2(0.035, 0.0), Vector2(0.040, 0.05), Vector2(0.095, 0.055), Vector2(0.098, 0.085), Vector2(0.092, 0.085)], 24)
static func _ov(X: Transform3D, O: PackedVector2Array, s: float, z: float) -> PackedVector3Array:
	var P := PackedVector3Array(); for q in O: P.append(X * Vector3(q.x * s, q.y * s, z))
	return P

# ================= тяговая рама, круг, грейдерный отвал =================
func _drawbar() -> void:      # координаты — от середины режущей кромки поднятого отвала (z, y по рис. 1.11)
	var d := _node("circle", v, BALL); F = Transform3D(Basis.IDENTITY, Vector3(0, -0.80, -1.86)); k = Kit.new()
	for sd: float in [-1.0, 1.0]:
		var S: Array = []; for q: Array in [[0.42, -0.36, 1.09, 0.93], [0.41, 0.30, 1.09, 0.92], [0.375, 0.70, 1.09, 0.88], [0.355, 0.84, 0.985, 0.80], [0.17, 1.74, 0.92, 0.755]]:
			var x: float = q[0]; S.append(PackedVector3Array([Vector3(sd * (x - 0.03), q[2], q[1]), Vector3(sd * x, q[2], q[1]), Vector3(sd * x, q[3], q[1]), Vector3(sd * (x - 0.03), q[3], q[1])]))
		loft("body", S)
		var U: Array = []; for q: Array in S: U.append(PackedVector3Array([q[0] + Vector3(-sd * 0.03, 0.0, 0), q[1] + Vector3(sd * 0.02, 0.0, 0), q[1] + Vector3(sd * 0.02, 0.014, 0), q[0] + Vector3(-sd * 0.03, 0.014, 0)]))
		loft("body", U)
		# концы поперечной балки с шарами цилиндров подъёма
		rbx("body", Vector3(0.32, 0.19, 0.17), Vector3(sd * 0.56, 1.045, -0.27), 0.015); rbx("body", Vector3(0.24, 0.24, 0.025), Vector3(sd * 0.59, 1.035, -0.185), 0.01); cyl("steel", Vector3(sd * 0.588, 0.99, -0.18), Vector3(sd * 0.588, 0.99, -0.13), 0.036, 16); _ball(Vector3(sd * 0.588, 0.99, -0.14), 0.060); bx("body", Vector3(0.12, 0.10, 0.06), Vector3(sd * 0.23, 0.95, 0.90)); for e: float in [-0.075, 0.075]: rbx("body", Vector3(0.022, 0.16, 0.16), Vector3(sd * 0.23 + e, 0.93, 0.88), 0.03)
	loft("body", [PackedVector3Array([Vector3(-0.42, 1.14, -0.19), Vector3(0.42, 1.14, -0.19), Vector3(0.42, 0.95, -0.19), Vector3(-0.42, 0.95, -0.19)]), PackedVector3Array([Vector3(-0.42, 1.14, -0.35), Vector3(0.42, 1.14, -0.35), Vector3(0.42, 0.95, -0.35), Vector3(-0.42, 0.95, -0.35)])])
	pan("body", sheet(Vector3(0, 0.90, 0), Vector3.BACK, Vector3.RIGHT), PackedVector2Array([Vector2(-0.34, -0.42), Vector2(0.72, -0.37), Vector2(1.70, -0.17), Vector2(1.70, 0.17), Vector2(0.72, 0.37), Vector2(-0.34, 0.42)]), [_circ(Vector2(-0.07, 0), 0.30, 28), rrect(1.00, -0.13, 1.45, 0.13, 0.05)], 0.03); bar("body", Vector3(-0.35, 0.94, 0.90), Vector3(0.35, 0.94, 0.90), 0.05, 0.14)
	# направляющие круга под рамой, шар с полушарием на носу, шар увода сзади
	for i in 4: var a := PI / 4.0 + PI / 2.0 * i; rbx("body", Vector3(0.20, 0.12, 0.10), Vector3(cos(a) * 0.76, 0.835, -0.07 + sin(a) * 0.76), 0.012, Vector3(0, -a + PI / 2.0, 0)); bar("body", Vector3(cos(a) * 0.76, 0.885, -0.07 + sin(a) * 0.76), Vector3(cos(a) * 0.34, 0.885, -0.07 + sin(a) * 0.40), 0.16, 0.022)
	pan("body", sheet(Vector3(0, 0, 1.75), Vector3.RIGHT, Vector3.UP), rrect(-0.17, 0.755, 0.17, 0.92, 0.01), [], 0.03); cyl("steel", Vector3(0, 0.80, 1.74), Vector3(0, 0.80, 1.86), 0.046, 18); _ball(Vector3(0, 0.80, 1.86), 0.072); cyl("steel", Vector3(0.45, 1.05, -0.34), Vector3(0.45, 1.05, -0.50), 0.034, 16); _ball(Vector3(0.45, 1.05, -0.50), 0.056)
	for i in 3: tb("hose", bend([Vector3(-0.06 + i * 0.05, 0.94, 1.60), Vector3(-0.06 + i * 0.05, 1.02, 1.20), Vector3(-0.10 + i * 0.09, 1.10, 0.60), Vector3(-0.12 + i * 0.12, 1.13, 0.10)], 0.10), 0.011, 6)
	_flush(d, "sdm25_drawbar")
	# круг с коробом вала и щеками отвала
	var r := _node("ring", d, RING); F = Transform3D(Basis.IDENTITY, Vector3(0, -0.80, 0.07)); var o := Vector3(0, 0.765, -0.07)
	turn("steel", o, o + Vector3.UP, [Vector2(0.58, 0.0), Vector2(0.76, 0.0), Vector2(0.76, 0.045), Vector2(0.58, 0.045), Vector2(0.58, 0.0)], 56); turn("body", o + Vector3(0, -0.05, 0), o + Vector3.UP, [Vector2(0.50, 0.0), Vector2(0.72, 0.0), Vector2(0.72, 0.05), Vector2(0.50, 0.05), Vector2(0.50, 0.0)], 56)
	for i in 3: var a := PI / 3.0 * i; bar("body", o + Vector3(cos(a), -0.02, sin(a)) * Vector3(0.54, 1, 0.54), o + Vector3(-cos(a), -0.02, -sin(a)) * Vector3(0.54, 1, 0.54), 0.12, 0.05)
	turn("body", o, o + Vector3.UP, [Vector2(0.0, 0.0), Vector2(0.17, 0.0), Vector2(0.17, 0.16), Vector2(0.14, 0.18), Vector2(0.14, 0.235), Vector2(0.0, 0.235)], 32); pan("body", sheet(Vector3(0, 1.005, -0.07), Vector3.BACK, Vector3.RIGHT), rpoly([Vector2(-0.10, -0.34), Vector2(0.10, -0.31), Vector2(0.20, -0.16), Vector2(0.20, 0.16), Vector2(0.10, 0.31), Vector2(-0.10, 0.34), Vector2(-0.18, 0.18), Vector2(-0.18, -0.18)], 0.06), [], 0.035)
	for sd: float in [-1.0, 1.0]:
		var p := Vector3(sd * 0.25, 0, -0.14); cyl("steel", p + Vector3(0, 0.93, 0), p + Vector3(0, 1.030, 0), 0.036, 18); cyl("steel", p + Vector3(0, 1.005, 0), p + Vector3(0, 1.018, 0), 0.062, 20)
		var C: Array = [Vector2(-0.12, 0.72), Vector2(-0.74, 0.72), Vector2(-0.89, 0.31), Vector2(-0.77, 0.22), Vector2(-0.47, 0.22), Vector2(-0.44, 0.45), Vector2(-0.34, 0.58)]
		for x: float in [0.73, 0.44]: pan("body", _x(sd, x), _s(sd, C), [], 0.026)
		for q: Array in [[Vector2(-0.70, 0.72), Vector2(-0.85, 0.31)], [Vector2(-0.85, 0.31), Vector2(-0.76, 0.235)], [Vector2(-0.12, 0.70), Vector2(-0.72, 0.70)]]: var a: Vector2 = q[0]; var b: Vector2 = q[1]; bar("body", Vector3(sd * 0.575, a.y, a.x), Vector3(sd * 0.575, b.y, b.x), 0.28, 0.020)
		tb("steel", bend([Vector3(sd * 0.52, 0.60, -0.752), Vector3(sd * 0.52, 0.60, -0.80), Vector3(sd * 0.60, 0.48, -0.84), Vector3(sd * 0.60, 0.48, -0.795)], 0.03), 0.009, 6)
		for y: float in [0.29, 0.545]: rbx("steel", Vector3(0.30, 0.11, 0.10), Vector3(sd * 0.585, y, -0.44), 0.012)
	cyl("dark", Vector3(0.12, 0.60, -0.66), Vector3(0.12, 0.60, -0.98), 0.055, 20); for x: float in [0.02, 0.22]: rbx("body", Vector3(0.022, 0.30, 0.24), Vector3(x, 0.60, -0.62), 0.03)
	_flush(r, "sdm25_ring")
	# отвал: вогнутый лист, рёбра, две направляющие, ножи с болтами, боковые ножи, цилиндр выдвижения
	var b := _node("blade", r, EDGE); F = Transform3D.IDENTITY; var P: Array = [Vector2(-0.030, 0.015), Vector2(-0.12, 0.055), Vector2(-0.22, 0.125), Vector2(-0.305, 0.235), Vector2(-0.345, 0.38), Vector2(-0.342, 0.50), Vector2(-0.31, 0.60), Vector2(-0.26, 0.68)]
	strip("wear", P, -2.10, 2.10, 0.004); var Pb: Array = []; for q: Vector2 in P: Pb.append(q + Vector2(-0.004, 0.0))
	strip("body", Pb, -2.10, 2.10, -0.018); strip("steel", [Vector2(0.0, 0.0), Vector2(-0.105, 0.062), Vector2(-0.196, 0.128)], -1.68, 1.68, -0.016); bar("body", Vector3(-2.10, 0.675, -0.30), Vector3(2.10, 0.675, -0.30), 0.06, 0.012)
	for sd: float in [-1.0, 1.0]: strip("dark", [Vector2(0.012, 0.0), Vector2(-0.10, 0.075), Vector2(-0.19, 0.145), Vector2(-0.272, 0.25), Vector2(-0.312, 0.38), Vector2(-0.308, 0.52)], sd * 1.68, sd * 2.11, -0.018); for x: float in [1.80, 1.95]: for y: float in [0.33, 0.44]: cyl("steel", Vector3(sd * x, y, -0.292), Vector3(sd * x, y, -0.278), 0.016, 10)
	var kn := Vector3(0, 0.58, 0.815).normalized(); for i in 20: for e: float in [-0.022, 0.022]: var c := Vector3(-1.60 + i * 0.1684 + e, 0.098, -0.137) + kn * 0.010; cyl("steel", c, c + kn * 0.008, 0.013, 10)
	bar("black", Vector3(0, 0.002, 0.006), Vector3(0, 0.135, -0.176), 0.004, 0.006)
	for i in 13: var x := -1.98 + i * 0.33; if absf(absf(x) - 0.585) > 0.17: pan("body", _x(1.0, x), _s(1.0, [Vector2(-0.24, 0.12), Vector2(-0.35, 0.26), Vector2(-0.365, 0.40), Vector2(-0.33, 0.655), Vector2(-0.38, 0.62), Vector2(-0.43, 0.42), Vector2(-0.41, 0.24), Vector2(-0.30, 0.10)]), [], 0.014)
	for y: float in [0.29, 0.545]: bar("steel", Vector3(-1.62, y, -0.415), Vector3(1.62, y, -0.415), 0.045, 0.075); for i in 9: cyl("steel", Vector3(-1.52 + i * 0.38, y, -0.437), Vector3(-1.52 + i * 0.38, y, -0.458), 0.020, 6)
	cyl("dark", Vector3(-0.95, 0.42, -0.56), Vector3(0.40, 0.42, -0.56), 0.055, 22); cyl("chrome", Vector3(0.40, 0.42, -0.56), Vector3(1.48, 0.42, -0.56), 0.030, 18); for x: float in [-0.98, 1.50]: rbx("body", Vector3(0.09, 0.16, 0.20), Vector3(x, 0.42, -0.50), 0.02)
	_flush(b, "sdm25_blade"); F = Transform3D.IDENTITY
static func _circ(c: Vector2, r: float, n: int) -> PackedVector2Array:
	var P := PackedVector2Array(); for i in n: P.append(c + Vector2.from_angle(TAU * i / n) * r)
	return P
func _ball(p: Vector3, r: float) -> void:
	var P: Array = []; for i in 11: var a := PI * i / 10.0; P.append(Vector2(sin(a) * r, r - cos(a) * r))
	turn("bright", p - Vector3(0, 0, r), p, P, 22)

# ================= бульдозерный отвал =================
func _dozer() -> void:
	k = Kit.new(); var ps := _node("push", v, Vector3(0, PA.y, PA.x))      # толкающая рама: ось z — к отвалу
	for sd: float in [-1.0, 1.0]:
		cyl("dark", Vector3(sd * 0.285, 0, 0), Vector3(sd * 0.345, 0, 0), 0.080, 22); loft("dark", [PackedVector3Array([Vector3(sd * 0.29, 0.07, 0.0), Vector3(sd * 0.34, 0.07, 0.0), Vector3(sd * 0.34, -0.07, 0.0), Vector3(sd * 0.29, -0.07, 0.0)]), PackedVector3Array([Vector3(sd * 0.29, 0.09, 0.20), Vector3(sd * 0.34, 0.09, 0.20), Vector3(sd * 0.34, -0.09, 0.20), Vector3(sd * 0.29, -0.09, 0.20)]), PackedVector3Array([Vector3(sd * 0.56, 0.09, 0.58), Vector3(sd * 0.61, 0.09, 0.56), Vector3(sd * 0.61, -0.09, 0.56), Vector3(sd * 0.56, -0.09, 0.58)]), PackedVector3Array([Vector3(sd * 0.60, 0.07, PL), Vector3(sd * 0.65, 0.07, PL), Vector3(sd * 0.65, -0.07, PL), Vector3(sd * 0.60, -0.07, PL)])]); cyl("dark", Vector3(sd * 0.595, 0, PL), Vector3(sd * 0.655, 0, PL), 0.078, 22); cyl("steel", Vector3(sd * 0.57, 0, PL), Vector3(sd * 0.70, 0, PL), 0.036, 16)
	pan("dark", sheet(Vector3(0, 0.02, 0), Vector3.BACK, Vector3.RIGHT), PackedVector2Array([Vector2(0.18, -0.31), Vector2(0.57, -0.57), Vector2(0.70, -0.59), Vector2(0.70, 0.59), Vector2(0.57, 0.57), Vector2(0.18, 0.31)]), [], 0.05); for e: float in [-0.055, 0.055]: rbx("dark", Vector3(0.022, 0.20, 0.18), Vector3(e, 0.08, 0.62), 0.03)
	cyl("steel", Vector3(-0.09, 0.12, 0.62), Vector3(0.09, 0.12, 0.62), 0.030, 16); _flush(ps, "sdm25_push")
	var ts := _node("ties", v, Vector3(0, PB.y, PB.x)); for sd: float in [-1.0, 1.0]: cyl("dark", Vector3(sd * 0.36, 0, 0.06), Vector3(sd * 0.36, 0, TL - 0.06), 0.034, 18); for z: float in [0.0, TL]: turn("dark", Vector3(sd * 0.36 - 0.035, 0, z), Vector3(sd * 0.36 + 0.035, 0, z), [Vector2(0.045, 0.0), Vector2(0.072, 0.0), Vector2(0.072, 0.07), Vector2(0.045, 0.07)], 24); cyl("steel", Vector3(sd * 0.27, 0, z), Vector3(sd * 0.42, 0, z), 0.044, 16)
	_flush(ts, "sdm25_ties")
	var d := _node("dozer", v, Vector3(0, 0.94, 4.84)); var P: Array = [PE + Vector2(-0.03, 0.02), Vector2(0.20, -0.25), Vector2(0.11, -0.12), Vector2(0.055, 0.06), Vector2(0.040, 0.24), Vector2(0.060, 0.42), Vector2(0.12, 0.58), Vector2(0.20, 0.71)]
	strip("wear", P, -1.60, 1.60, 0.004); var Q: Array = []; for q: Vector2 in P: Q.append(q + Vector2(-0.004, 0))
	strip("dark", Q, -1.60, 1.60, -0.018)
	strip("steel", [PE, Vector2(0.215, -0.235), Vector2(0.155, -0.155)], -1.61, 1.61, -0.018); bar("dark", Vector3(-1.60, 0.705, 0.165), Vector3(1.60, 0.705, 0.165), 0.07, 0.014); bar("dark", Vector3(-1.58, 0.52, 0.03), Vector3(1.58, 0.52, 0.03), 0.09, 0.10); bar("dark", Vector3(-1.58, -0.02, 0.03), Vector3(1.58, -0.02, 0.03), 0.09, 0.14)
	var n := Vector3(0, 0.62, 0.78).normalized(); for i in 14: for e: float in [-0.022, 0.022]: var c := Vector3(-1.46 + i * 0.2246 + e, -0.215, 0.205) + n * 0.012; cyl("steel", c, c + n * 0.008, 0.013, 10)
	for sd: float in [-1.0, 1.0]:
		pan("dark", _x(sd, 1.615), _s(sd, [PE + Vector2(0.02, 0.0), Vector2(0.10, -0.20), Vector2(0.0, 0.0), Vector2(-0.01, 0.30), Vector2(0.03, 0.56), Vector2(0.16, 0.73), Vector2(0.24, 0.73), Vector2(0.17, 0.50), Vector2(0.15, 0.20), Vector2(0.20, -0.05)]), [], 0.020)
		for x: float in [0.575, 0.69]: rbx("dark", Vector3(0.024, 0.20, 0.18), Vector3(sd * x, 0.0, -0.01), 0.03)
		for x: float in [0.30, 0.42]: rbx("dark", Vector3(0.024, 0.20, 0.20), Vector3(sd * x, PD.y - 0.03, PD.x + 0.02), 0.03)
		for x: float in [0.95, 1.30]: pan("dark", _x(sd, x), _s(sd, [Vector2(0.16, -0.22), Vector2(0.03, 0.06), Vector2(0.02, 0.30), Vector2(0.10, 0.60), Vector2(0.02, 0.56), Vector2(-0.03, 0.30), Vector2(-0.02, -0.06), Vector2(0.10, -0.22)]), [], 0.014)
	_flush(d, "sdm25_dozer")

# ================= рыхлитель =================
func _ripper() -> void:
	k = Kit.new(); for sd: float in [-1.0, 1.0]: for x: float in [0.32, 0.47]: pan("body", _x(sd, x), _s(sd, [Vector2(-5.10, 1.30), Vector2(-5.12, 0.86), Vector2(-5.20, 0.77), Vector2(-5.31, 0.78), Vector2(-5.37, 0.88), Vector2(-5.40, 1.30)]), [], 0.022)
	for sd: float in [-1.0, 1.0]: cyl("steel", Vector3(sd * 0.28, RIP.y, RIP.z), Vector3(sd * 0.50, RIP.y, RIP.z), 0.040, 16)
	var fr: Node3D = v.parts["frame"]; _flush(fr, "sdm25_ripper_ears"); var n := _node("ripper", v, RIP)
	for sd: float in [-1.0, 1.0]:
		cyl("dark", Vector3(sd * 0.345, 0, 0), Vector3(sd * 0.445, 0, 0), 0.075, 22); pan("dark", _x(sd, 0.42), _s(sd, [Vector2(0.04, 0.07), Vector2(-0.28, 0.0), Vector2(-0.52, 0.02), Vector2(-0.70, 0.16), Vector2(-0.84, 0.30), Vector2(-0.96, 0.28), Vector2(-1.12, 0.10), Vector2(-1.36, -0.16), Vector2(-1.36, -0.46), Vector2(-1.12, -0.46), Vector2(-0.86, -0.28), Vector2(-0.52, -0.18), Vector2(-0.26, -0.16), Vector2(-0.02, -0.08)]), [], 0.045)
		cyl("steel", Vector3(sd * 0.34, 0.22, -0.86), Vector3(sd * 0.46, 0.22, -0.86), 0.034, 16); rbx("dark", Vector3(0.025, 0.34, 0.30), Vector3(sd * 1.10, -0.31, -1.36), 0.01)
	rbx("dark", Vector3(2.16, 0.26, 0.20), Vector3(0, -0.31, -1.36), 0.015); cyl("steel", Vector3(-0.38, -0.10, -0.42), Vector3(0.38, -0.10, -0.42), 0.040, 16)
	for i in 5:
		var x := -0.90 + i * 0.45; rbx("body", Vector3(0.18, 0.31, 0.25), Vector3(x + 0.12, -0.31, -1.36), 0.012); rbx("steel", Vector3(0.11, 0.06, 0.05), Vector3(x, -0.17, -1.25), 0.008)
		pan("steel", _x(1.0, x + 0.022), _s(1.0, [Vector2(-1.50, -0.12), Vector2(-1.54, -0.36), Vector2(-1.53, -0.58), Vector2(-1.42, -0.74), Vector2(-1.30, -0.83), Vector2(-1.33, -0.70), Vector2(-1.40, -0.56), Vector2(-1.43, -0.36), Vector2(-1.42, -0.12)]), [], 0.044); pan("wear", _x(1.0, x + 0.030), _s(1.0, [Vector2(-1.50, -0.64), Vector2(-1.38, -0.60), Vector2(-1.22, -0.88), Vector2(-1.25, -0.90)]), [], 0.060)
	_flush(n, "sdm25_ripper")

func _signs(f: Node3D) -> void:
	for sd: float in [-1.0, 1.0]: grt(f, Vector3(sd * 0.620, 1.705, -2.79), Vector3(0, 0, -sd), 0.42)      # знак владельца между задними колёсами под площадкой
	var D := "res://assets/models/sdm25n/"
	for sd: float in [-1.0, 1.0]:
		var u := Vector3(0, 0.285 * sd, -sd).normalized(); f.add_child(decal(D + "sdm25.png", Vector3(sd * 0.1915, 1.955, 1.90), u, Vector3(0, 1, 0.285), 0.86)); f.add_child(decal(D + "maker.png", Vector3(sd * 0.1915, 1.985, -0.02), Vector3(0, -0.25 * sd, -sd).normalized(), Vector3(0, 1, -0.25), 0.70))
		var e := decal(D + "stripe.png", Vector3(sd * 1.627, 0.12, 0.075), Vector3(0, 0, -sd), Vector3.UP, 0.10); (v.parts["dozer"] as Node3D).add_child(e); f.add_child(decal(D + "stripe.png", Vector3(sd * 0.51, 1.42, -5.561), Vector3.LEFT, Vector3.UP, 0.12))
	f.add_child(decal(D + "sdm25.png", Vector3(0, 1.43, -5.561), Vector3.LEFT, Vector3.UP, 0.62))
