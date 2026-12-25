class_name Zl50
extends MachineKit
## XCMG ZL50GN — наружная модель и кабина. Размеры — docs/measure/zl50gn.md (заводской каталог: чертёж габаритов, фото кабины).
## Подвижное: полурамы складываются в шарнире (z 0), стрела, коромысло, тяга и ковш — настоящий рычажный механизм, цилиндры подъёма, ковша и поворота.
const A := Vector2(0.87, 2.05)       # шарнир стрелы (z, y)
const E := Vector2(2.66, 1.29)       # коромысло на стреле
const G := Vector2(3.11, 0.24)       # ковш на стреле
const H := Vector2(3.01, 0.69)       # тяга на ковше
const FT := Vector2(2.69, 1.96)      # верх коромысла — цилиндр ковша
const D := Vector2(2.32, 0.484)      # низ коромысла — тяга
const C := Vector2(1.30, 2.05)       # опора цилиндра ковша на раме
const B := Vector2(0.74, 1.37)       # опора цилиндра подъёма на раме
const J := Vector2(2.093, 0.975)     # палец цилиндра подъёма на стреле
const WR := 0.805                    # радиус шины 23.5-25
const WY := 0.78
const FY := 1.82                     # пол кабины
var v: AuxVehicle

static func p3(q: Vector2, x := 0.0) -> Vector3: return Vector3(x, q.y, q.x)
func _at(q: Vector2) -> void: F = Transform3D(Basis.IDENTITY, -p3(q))
func _node(nm: String, par: Node3D, pos: Vector3) -> Node3D:
	var n := Node3D.new(); n.name = nm; n.position = pos; par.add_child(n); v.parts[nm] = n; return n
func _flush(n: Node3D, nm: String) -> MeshInstance3D: var mi := k.build(n); mi.name = nm; k = Kit.new(); return mi
static func _s(sd: float, P: Array) -> PackedVector2Array:      # (z, y) → оси листа борта
	var R := PackedVector2Array(); for q: Vector2 in P: R.append(Vector2(-sd * q.x, q.y))
	return R
static func _x(sd: float, x: float) -> Transform3D: return sheet(Vector3(sd * x, 0, 0), Vector3(0, 0, -sd), Vector3.UP)

static func build(a: AuxVehicle) -> void:
	var m := Zl50.new(); m.v = a; m.mats(Color(0.905, 0.585, 0.045), Color(0.235, 0.238, 0.248)); m.M["mat"] = plain(Color(0.045, 0.045, 0.045), 0.9); m.M["wear"] = plain(Color(0.36, 0.34, 0.32), 0.40, 0.8); m.M["seatc"] = plain(Color(0.30, 0.31, 0.34), 0.95, 0.0, 0.2); m.M["cloth"] = m.M["seatc"]; m.M["tyre"] = m.M["rubber"]
	var re := m._node("rear", a, Vector3.ZERO); var fr := m._node("front", a, Vector3.ZERO)
	m._rear(); m._hood(); m._cab(re); m._platforms(); m._flush(re, "zl50_rear"); m._cabin(); m._flush(re, "zl50_cabin").visibility_range_end = 60.0
	m._front(); m._flush(fr, "zl50_front"); m._arm(fr); m._signs(re)
	var ox := m._node("axle_1", re, Vector3.ZERO); m._axle(-1.65); m._flush(ox, "zl50_axle"); a.swing.append([ox, "a", Vector3(0, WY + 0.10, -1.65), 1, 3])      # задний мост качается на пальце
	for sd: float in [-1.0, 1.0]:
		for z: float in [1.65, -1.65]:
			var n := m._node("wheel_%s_%s" % [sd * 1.125, z], fr if z > 0.0 else ox, Vector3(sd * 1.125, WY, z)); m._wheel(); m._flush(n, "zl50_wheel"); if sd < 0.0: n.rotation.y = PI
			a.wheel_nodes.append([n, WR, false, n.rotation.y, 0.0, 3.3])
	for sd: float in [-1.0, 1.0]:
		a.cyls.append(Sd32.Ram.new(a, fr, p3(B, sd * 0.545), a.parts["boom"], Vector3(sd * 0.545, J.y - A.y, J.x - A.x), 0.085, 0.10, 1.20, 0.045, m, "dark", 1.14))
		a.cyls.append(Sd32.Ram.new(a, re, Vector3(sd * 0.40, 0.80, -0.72), fr, Vector3(sd * 0.44, 0.80, 0.30), 0.050, 0.06, 0.62, 0.026, m, "dark", 0.72))
	a.cyls.append(Sd32.Ram.new(a, fr, p3(C), a.parts["rocker"], Vector3(0, FT.y - E.y, FT.x - E.x), 0.105, 0.10, 0.92, 0.055, m, "dark", 0.95))
	pose(a, 7.0, 42.0); a.wheelbase = 3.3
	var eye := Marker3D.new(); eye.name = "Eye"; eye.position = Vector3(0, FY + 1.20, -0.50); eye.rotation.y = PI; re.add_child(eye)

## Рабочее оборудование: boom — подъём стрелы от земли, ° (0…83,5); buck — днище ковша к горизонту, ° (+ — запрокинут)
static func pose(a: AuxVehicle, boom: float, buck: float) -> void:
	var b := deg_to_rad(boom); var g := deg_to_rad(buck); var e := A + (E - A).rotated(b); var h := A + (G - A).rotated(b) + (H - G).rotated(g); var ed := E.distance_to(D); var lk := D.distance_to(H); var d := h - e; var L := clampf(d.length(), absf(ed - lk) + 0.001, ed + lk - 0.001)
	var an := d.angle() - acos(clampf((ed * ed + L * L - lk * lk) / (2.0 * ed * L), -1.0, 1.0)); var dd := e + Vector2.from_angle(an) * ed; var rk := an - (D - E).angle(); var tl := (h - dd).angle() - (H - D).angle(); var N: Dictionary = a.parts
	(N["boom"] as Node3D).rotation.x = -b; (N["rocker"] as Node3D).rotation.x = -(rk - b); (N["bucket"] as Node3D).rotation.x = -(g - b)
	var ld := (dd - A).rotated(-b); (N["link"] as Node3D).position = p3(ld); (N["link"] as Node3D).rotation.x = -(tl - b)
	for c in a.cyls: c.update()
## Складывание полурам: угол руля делится поровну между передней и задней
static func fold(a: AuxVehicle, st: float) -> void:
	var f := 2.0 * atan(tan(clampf(st, -0.6, 0.6)) * 0.5); (a.parts["front"] as Node3D).rotation.y = f * 0.5; (a.parts["rear"] as Node3D).rotation.y = -f * 0.5
	for c in a.cyls: c.update()

# ---------- задняя полурама ----------
func _rear() -> void:
	var P: Array = [Vector2(-0.10, 0.52), Vector2(-0.10, 1.44), Vector2(-0.70, 1.50), Vector2(-1.20, 1.56), Vector2(-2.05, 1.38), Vector2(-2.80, 1.28), Vector2(-2.80, 0.68), Vector2(-2.48, 0.68), Vector2(-2.40, 0.96), Vector2(-2.05, 1.02), Vector2(-1.25, 1.02), Vector2(-0.88, 0.52)]
	for sd: float in [-1.0, 1.0]:
		pan("dark", _x(sd, 0.46), _s(sd, P), [], 0.035); bar("dark", Vector3(sd * 0.40, 1.50, -0.12), Vector3(sd * 0.40, 1.56, -1.15), 0.15, 0.025); bar("dark", Vector3(sd * 0.40, 0.53, -0.12), Vector3(sd * 0.40, 0.53, -0.86), 0.15, 0.025)
	for y: Array in [[0.485, 0.05], [0.615, 0.04], [1.355, 0.04], [1.465, 0.05]]:      # проушины шарнира задней полурамы
		var pp := PackedVector2Array(); for i in 13: var a := PI * i / 12.0; pp.append(Vector2(cos(a) * 0.17, sin(a) * 0.17))
		pp.append(Vector2(-0.40, -0.16)); pp.append(Vector2(0.40, -0.16)); pan("dark", sheet(Vector3(0, y[0], 0), Vector3.LEFT, Vector3.BACK), pp, [], y[1])
	cyl("steel", Vector3(0, 0.41, 0), Vector3(0, 0.67, 0), 0.055, 20); cyl("steel", Vector3(0, 1.28, 0), Vector3(0, 1.50, 0), 0.055, 20); bolts(Vector3(0, 1.485, 0), Vector3.UP, 0.10, 6, 0.012); rbx("dark", Vector3(0.80, 0.92, 0.04), Vector3(0, 0.98, -0.14), 0.01)
	_axle_mount(-1.65)
	tb("hose", bend([Vector3(0.15, 1.20, -0.16), Vector3(0.22, 1.22, 0.06), Vector3(0.18, 1.16, 0.34)], 0.08), 0.022, 8); tb("hose", bend([Vector3(-0.15, 1.12, -0.16), Vector3(-0.24, 1.12, 0.06), Vector3(-0.18, 1.08, 0.34)], 0.08), 0.022, 8); tb("hose", bend([Vector3(-0.08, 1.24, -0.16), Vector3(-0.14, 1.27, 0.06), Vector3(-0.10, 1.22, 0.34)], 0.08), 0.018, 8)
	cyl("steel", Vector3(0, 0.80, -0.16), Vector3(0, 0.80, 0.34), 0.055, 18); for z: float in [-0.10, 0.28]: cyl("dark", Vector3(0, 0.80, z - 0.03), Vector3(0, 0.80, z + 0.03), 0.10, 18)      # карданный вал в шарнире
	# бак и ящик под площадками
	for sd: float in [-1.0, 1.0]:
		rbx("dark", Vector3(0.50, 0.76, 0.56), Vector3(sd * 0.78, 0.95, -0.38), 0.05); turn("dark", Vector3(sd * 1.02, 0.98, -0.30), Vector3(sd * 1.05, 0.98, -0.30), [Vector2(0.0, 0.0), Vector2(0.105, 0.0), Vector2(0.105, 0.03), Vector2(0.0, 0.03)], 22); bolts(Vector3(sd * 1.05, 0.98, -0.30), Vector3(sd, 0, 0), 0.085, 8, 0.008, 0.008)
		rbx("dark", Vector3(0.36, 0.52, 0.20), Vector3(sd * 0.72, 1.00, -0.76), 0.03); rbx("dark", Vector3(0.24, 0.075, 0.14), Vector3(sd * 0.95, 1.245, -2.71), 0.015)
	# противовес: в плане — скруглённые задние углы, снизу — скос назад
	loft("dark", [_cw(0.64, -3.10, 1.05), _cw(1.03, -3.745, 1.115), _cw(1.25, -3.77, 1.125), _cw(1.295, -3.75, 1.11), _cw(1.305, -3.72, 1.085)])
	for sd: float in [-1.0, 1.0]:
		tb("black", bend([Vector3(sd * 0.70, 1.29, -3.42), Vector3(sd * 0.70, 1.71, -3.42), Vector3(sd * 1.00, 1.71, -3.56), Vector3(sd * 1.00, 1.29, -3.56)], 0.08), 0.019, 10); tb("black", [Vector3(sd * 0.70, 1.50, -3.42), Vector3(sd * 1.00, 1.50, -3.56)], 0.016, 8)
		rbx("black", Vector3(0.24, 0.10, 0.03), Vector3(sd * 0.84, 1.16, -3.765), 0.01); cyl("red", Vector3(sd * 0.90, 1.16, -3.77), Vector3(sd * 0.90, 1.16, -3.792), 0.040, 18); cyl("amber", Vector3(sd * 0.79, 1.16, -3.77), Vector3(sd * 0.79, 1.16, -3.792), 0.040, 18)
		pan("black", _x(sd, 1.1005), _s(sd, [Vector2(-2.88, 0.72), Vector2(-3.06, 0.72), Vector2(-3.06, 0.86), Vector2(-3.02, 0.89), Vector2(-2.92, 0.89), Vector2(-2.88, 0.86)]), [], 0.03)
	rbx("steel", Vector3(0.10, 0.16, 0.10), Vector3(0, 0.90, -3.50), 0.02); cyl("steel", Vector3(0, 0.80, -3.56), Vector3(0, 1.12, -3.56), 0.025, 14)
static func _cw(y: float, z1: float, x: float) -> PackedVector3Array:
	var R := PackedVector3Array(); for q in rpoly([Vector2(-x, -2.79), Vector2(x, -2.79)], 0.0): R.append(Vector3(q.x, y, q.y))
	R = PackedVector3Array([Vector3(-x, y, -2.79)]); var r := minf(0.26, (-2.79 - z1) * 0.45)
	for i in 9: var a := PI + PI * 0.5 * i / 8.0; R.append(Vector3(-x + r + cos(a) * r, y, z1 + r + sin(a) * r))
	for i in 9: var a := PI * 1.5 + PI * 0.5 * i / 8.0; R.append(Vector3(x - r + cos(a) * r, y, z1 + r + sin(a) * r))
	R.append(Vector3(x, y, -2.79)); return R
func _axle(z: float) -> void:
	turn("dark", Vector3(-0.80, WY, z), Vector3(0.80, WY, z), [Vector2(0.0, 0.0), Vector2(0.17, 0.0), Vector2(0.17, 0.05), Vector2(0.105, 0.09), Vector2(0.115, 0.42), Vector2(0.20, 0.56), Vector2(0.255, 0.70), Vector2(0.262, 0.80), Vector2(0.255, 0.90), Vector2(0.20, 1.04), Vector2(0.115, 1.18), Vector2(0.105, 1.51), Vector2(0.17, 1.55), Vector2(0.17, 1.60), Vector2(0.0, 1.60)], 26)
	var s := signf(z); turn("dark", Vector3(0, WY, z - s * 0.20), Vector3(0, WY, z - s * 0.44), [Vector2(0.19, 0.0), Vector2(0.16, 0.08), Vector2(0.10, 0.16), Vector2(0.10, 0.24), Vector2(0.0, 0.24)], 22); turn("dark", Vector3(0, WY, z + s * 0.20), Vector3(0, WY, z + s * 0.30), [Vector2(0.20, 0.0), Vector2(0.18, 0.05), Vector2(0.10, 0.09), Vector2(0.0, 0.10)], 22); bolts(Vector3(0, WY, z + s * 0.215), Vector3(0, 0, s), 0.185, 12, 0.010, 0.012)
func _axle_mount(z: float) -> void:
	for sd: float in [-1.0, 1.0]: rbx("dark", Vector3(0.20, 0.20, 0.34), Vector3(sd * 0.44, 0.98, z), 0.02); bolts(Vector3(sd * 0.44, 1.08, z), Vector3.UP, 0.12, 4, 0.016, 0.02)

func _hood() -> void:
	# средняя часть капота с аркой над колесом, задняя часть с решётками
	for sd: float in [-1.0, 1.0]:
		var P: Array = [Vector2(-1.12, 1.48), Vector2(-1.12, 2.42), Vector2(-2.385, 2.42), Vector2(-2.385, 1.31), Vector2(-2.10, 1.38), Vector2(-1.85, 1.52), Vector2(-1.45, 1.52)]; pan("body", _x(sd, 0.585), _s(sd, P), [], 0.03)
		tb("black", [Vector3(sd * 0.587, 1.48, -1.45), Vector3(sd * 0.587, 2.43, -1.45)], 0.005, 6, false); tb("black", [Vector3(sd * 0.587, 1.585, -1.45), Vector3(sd * 0.587, 1.585, -2.385)], 0.005, 6, false); tb("black", [Vector3(sd * 0.590, 1.32, -2.388), Vector3(sd * 0.590, 2.46, -2.388)], 0.006, 6, false)
		rbx("black", Vector3(0.010, 0.115, 0.17), Vector3(sd * 0.590, 1.665, -2.285), 0.004); rbx("steel", Vector3(0.018, 0.05, 0.05), Vector3(sd * 0.598, 1.665, -2.29), 0.006)
	var top: Array = []
	for z: float in [-1.12, -2.385]:
		var r := PackedVector3Array(); for q in rpoly([Vector2(-0.585, 2.40), Vector2(0.585, 2.40), Vector2(0.585, 2.475), Vector2(-0.585, 2.475)], 0.035): r.append(Vector3(q.x, q.y, z))
		top.append(r)
	loft("body", top); rbx("body", Vector3(1.17, 0.92, 0.03), Vector3(0, 1.95, -1.135), 0.005)
	loft("body", [_hr(1.31, -3.425, 0.655, 0.0), _hr(1.52, -3.425, 0.655, 0.0), _hr(2.36, -3.285, 0.655, 0.0), _hr(2.40, -3.255, 0.645, 0.0), _hr(2.455, -2.93, 0.615, 0.0), _hr(2.475, -2.87, 0.57, 0.0)])
	for sd: float in [-1.0, 1.0]:      # боковые решётки: рамка и ламели
		var X := _x(sd, 0.662); var o := rpoly(Array(_s(sd, [Vector2(-2.45, 1.42), Vector2(-2.76, 1.42), Vector2(-2.76, 2.34), Vector2(-2.60, 2.375), Vector2(-2.45, 2.38)])), 0.03); var h := rpoly(Array(_s(sd, [Vector2(-2.475, 1.445), Vector2(-2.735, 1.445), Vector2(-2.735, 2.32), Vector2(-2.60, 2.35), Vector2(-2.475, 2.355)])), 0.02)
		pan("body", X, o, [h], 0.02); pan("black", X.translated_local(Vector3(0, 0, -0.012)), h, [], 0.004)
		for i in 21: bar("black", Vector3(sd * 0.658, 1.465 + i * 0.042, -2.476), Vector3(sd * 0.658, 1.465 + i * 0.042, -2.734), 0.010, 0.016)
		tb("black", bend([Vector3(sd * 0.655, 2.25, -2.84), Vector3(sd * 0.70, 2.25, -2.84), Vector3(sd * 0.70, 1.945, -2.84), Vector3(sd * 0.655, 1.945, -2.84)], 0.03), 0.013, 8)
		lamp(Vector3(sd * 0.50, 1.80, -3.45), Vector3(0, -0.25, -1), 0.062)
	# задняя решётка радиатора
	var Y := sheet(Vector3(0, 1.36, -3.434), Vector3.LEFT, Vector3(0, 0.98, 0.0) + Vector3(0, 0, 0.09)); pan("body", Y.translated_local(Vector3(0, 0, 0.012)), rrect(-0.52, 0.0, 0.52, 0.86, 0.05), [rrect(-0.47, 0.05, 0.47, 0.81, 0.03)], 0.02); pan("black", Y.translated_local(Vector3(0, 0, 0.004)), rrect(-0.48, 0.04, 0.48, 0.82, 0.03), [], 0.004)
	for i in 19: var y := 0.075 + i * 0.040; bar("black", Y * Vector3(-0.47, y, 0.010), Y * Vector3(0.47, y, 0.010), 0.010, 0.016)
	# сверху: предочиститель, выхлоп, рымы, жалюзи, пробка радиатора
	turn("black", Vector3(0.065, 2.47, -1.70), Vector3(0.065, 2.80, -1.70), [Vector2(0.10, 0.0), Vector2(0.075, 0.02), Vector2(0.075, 0.07), Vector2(0.160, 0.075), Vector2(0.162, 0.11), Vector2(0.150, 0.115), Vector2(0.152, 0.285), Vector2(0.135, 0.31), Vector2(0.03, 0.325), Vector2(0.0, 0.325)], 30)
	turn("dark", Vector3(-0.03, 2.47, -2.05), Vector3(-0.03, 2.55, -2.05), [Vector2(0.12, 0.0), Vector2(0.075, 0.075), Vector2(0.072, 0.08)], 24); tb("dark", bend([Vector3(-0.03, 2.48, -2.05), Vector3(-0.03, 2.98, -2.05), Vector3(-0.03, 3.05, -2.21)], 0.07, 8), 0.071, 24, false); turn("black", Vector3(-0.03, 3.045, -2.20), Vector3(-0.03, 3.02, -2.143), [Vector2(0.066, 0.0), Vector2(0.066, 0.05), Vector2(0.0, 0.051)], 20)
	for q: Vector3 in [Vector3(0.40, 2.475, -1.89), Vector3(-0.40, 2.475, -1.89), Vector3(0.44, 2.45, -2.87), Vector3(-0.44, 2.45, -2.87)]: _eye(q)
	for i in 19:
		for z: float in [-2.52, -2.645]: rbx("black", Vector3(0.022, 0.006, 0.095), Vector3(-0.396 + i * 0.044, 2.477, z), 0.002)
	turn("black", Vector3(0.03, 2.473, -2.76), Vector3(0.03, 2.51, -2.76), [Vector2(0.095, 0.0), Vector2(0.095, 0.02), Vector2(0.08, 0.034), Vector2(0.0, 0.036)], 24)
static func _hr(y: float, z1: float, x: float, _q: float) -> PackedVector3Array:
	var R := PackedVector3Array([Vector3(-0.59 * x / 0.655, y, -2.39), Vector3(-x, y, -2.45)]); var r := 0.10
	for i in 7: var a := PI + PI * 0.5 * i / 6.0; R.append(Vector3(-x + r + cos(a) * r, y, z1 + r + sin(a) * r))
	for i in 7: var a := PI * 1.5 + PI * 0.5 * i / 6.0; R.append(Vector3(x - r + cos(a) * r, y, z1 + r + sin(a) * r))
	R.append(Vector3(x, y, -2.45)); R.append(Vector3(0.59 * x / 0.655, y, -2.39)); return R
func _eye(p: Vector3) -> void:
	var R: Array = []; for i in 17: R.append(p + Vector3(0, 0.035 + sin(TAU * i / 16.0) * 0.026, cos(TAU * i / 16.0) * 0.026))
	tb("black", R, 0.010, 8, false); cyl("black", p, p + Vector3(0, 0.012, 0), 0.026, 14)

# ---------- кабина снаружи ----------
func _cab(re: Node3D) -> void:
	bx("dark", Vector3(1.46, 0.05, 1.20), Vector3(0, FY - 0.025, -0.50)); bx("dark", Vector3(0.90, 0.05, 0.42), Vector3(0, FY - 0.045, 0.28)); rbx("dark", Vector3(1.10, 0.24, 0.90), Vector3(0, 1.66, -0.55), 0.03)
	for sd: float in [-1.0, 1.0]:
		var X := _x(sd, 0.73); var W: Array = [Vector2(-0.645, FY), Vector2(-0.645, 3.38), Vector2(-1.02, 3.38), Vector2(-1.10, 2.48), Vector2(-1.10, FY)]; var win := rpoly(Array(_s(sd, [Vector2(-0.785, 2.52), Vector2(-0.785, 3.33), Vector2(-0.995, 3.33), Vector2(-1.065, 2.52)])), 0.05); pan("dark", X, _s(sd, W), [win], 0.045, "liner"); pane(X, win)
		bar("dark", Vector3(sd * 0.70, FY, 0.055), Vector3(sd * 0.70, 3.38, 0.055), 0.06, 0.065); bar("dark", Vector3(sd * 0.70, 3.355, 0.08), Vector3(sd * 0.70, 3.355, -1.02), 0.06, 0.06); bar("dark", Vector3(sd * 0.70, 3.36, 0.06), Vector3(sd * 0.42, 3.36, 0.265), 0.05, 0.05)
		bar("dark", Vector3(sd * 0.715, 1.94, 0.09), Vector3(sd * 0.42, 2.27, 0.548), 0.030, 0.055); bar("dark", Vector3(sd * 0.70, FY - 0.01, 0.06), Vector3(sd * 0.42, 1.745, 0.445), 0.04, 0.05)
		# гнутый фонарь: боковые стёкла верхнее и нижнее, шов по стойке стекла
		var f := [Vector3(sd * 0.42, 2.29, 0.552), Vector3(sd * 0.725, 1.965, 0.092), Vector3(sd * 0.725, 3.345, 0.092), Vector3(sd * 0.42, 3.345, 0.283)]; var g := [Vector3(sd * 0.42, 1.765, 0.452), Vector3(sd * 0.715, 1.84, 0.092), Vector3(sd * 0.715, 1.91, 0.092), Vector3(sd * 0.42, 2.23, 0.542)]
		if sd < 0.0: f.reverse(); g.reverse()
		quad("glass", f, 0.009); quad("glass", g, 0.009)
		# зеркало на дуге, поручень стойки
		tb("black", bend([Vector3(sd * 0.74, 3.20, 0.03), Vector3(sd * 0.98, 3.28, 0.10), Vector3(sd * 0.98, 2.86, 0.12)], 0.06), 0.013, 8); mir(Vector3(sd * 0.98, 3.00, 0.12), Vector3(0, FY + 1.20, -0.50), 0.21, 0.36, 0.05, Vector3(sd * 0.03, -0.10, -1))
		tb("black", bend([Vector3(sd * 0.735, 2.70, 0.075), Vector3(sd * 0.80, 2.70, 0.075), Vector3(sd * 0.80, 1.88, 0.075), Vector3(sd * 0.735, 1.88, 0.075)], 0.03), 0.014, 8)
		lamp(Vector3(sd * 0.58, 3.31, 0.40), Vector3(sd * 0.05, -0.18, 1), 0.062)
	quad("glass", [Vector3(0.42, 2.27, 0.556), Vector3(-0.42, 2.27, 0.556), Vector3(-0.42, 3.345, 0.283), Vector3(0.42, 3.345, 0.283)].duplicate(), 0.009); quad("glass", [Vector3(0.42, 1.765, 0.452), Vector3(-0.42, 1.765, 0.452), Vector3(-0.42, 2.25, 0.552), Vector3(0.42, 2.25, 0.552)], 0.009)
	bar("dark", Vector3(-0.44, 3.365, 0.265), Vector3(0.44, 3.365, 0.265), 0.05, 0.05); bar("dark", Vector3(-0.42, 1.75, 0.44), Vector3(0.42, 1.75, 0.44), 0.04, 0.04)
	# двери: левая — отдельный узел на петлях у задней стойки
	var dn := _node("door", re, Vector3(0.73, 0, -0.645)); var kk := k; k = Kit.new(); F = Transform3D(Basis.IDENTITY, -dn.position); _door(1.0); F = Transform3D.IDENTITY; _flush(dn, "zl50_door"); k = kk; _door(-1.0)
	# задняя стенка со стеклом
	var L := sheet(Vector3(0, FY, -1.10), Vector3.LEFT, Vector3.UP); pan("dark", L, rrect(-0.73, 0.0, 0.73, 0.66, 0.005), [], 0.04, "liner2"); var U := sheet(Vector3(0, 2.48, -1.10), Vector3.LEFT, Vector3(0, 0.90, 0.08)); var w := rrect(-0.62, 0.06, 0.62, 0.84, 0.05); pan("dark", U, rrect(-0.73, 0.0, 0.73, 0.905, 0.005), [w], 0.04, "liner"); pane(U, w)
	# крыша с козырьком, рымы, дворник
	loft("body", [ring(-0.735, -1.085, 0.735, 0.345, 0.10, 3.375), ring(-0.755, -1.105, 0.755, 0.375, 0.12, 3.40), ring(-0.75, -1.10, 0.75, 0.365, 0.12, 3.465), ring(-0.71, -1.06, 0.71, 0.325, 0.12, 3.49)])
	for x: float in [-0.62, 0.62]: _eye(Vector3(x, 3.455, -0.06)); _eye(Vector3(x, 3.455, -0.78))
	for i in 3: rbx("body", Vector3(0.02, 0.012, 0.95), Vector3(-0.22 + i * 0.22, 3.492, -0.38), 0.004)
	cyl("black", Vector3(-0.10, 2.20, 0.545), Vector3(-0.10, 2.21, 0.60), 0.022, 14); bar("black", Vector3(-0.10, 2.21, 0.592), Vector3(0.05, 2.80, 0.455), 0.016, 0.010); bar("black", Vector3(-0.02, 2.50, 0.520), Vector3(0.10, 3.10, 0.365), 0.012, 0.020)
	for sd: float in [-1.0, 1.0]: tb("hose", [Vector3(sd * 0.44, 1.70, 0.40), Vector3(sd * 0.44, 1.62, 0.20), Vector3(sd * 0.40, 1.55, -0.05)], 0.012, 6)
func _door(sd: float) -> void:
	var X := _x(sd, 0.735); var a := rpoly(Array(_s(sd, [Vector2(-0.085, 2.46), Vector2(-0.085, 3.335), Vector2(-0.56, 3.335), Vector2(-0.56, 3.09), Vector2(-0.59, 3.05), Vector2(-0.59, 2.525)])), 0.045); var b := rpoly(Array(_s(sd, [Vector2(-0.09, 1.905), Vector2(-0.09, 2.23), Vector2(-0.38, 2.28), Vector2(-0.455, 2.40), Vector2(-0.58, 2.42), Vector2(-0.58, 2.15), Vector2(-0.555, 2.11), Vector2(-0.555, 1.905)])), 0.035)
	pan("dark", X, _s(sd, [Vector2(0.018, FY + 0.01), Vector2(0.018, 3.375), Vector2(-0.640, 3.375), Vector2(-0.640, FY + 0.01)]), [a, b], 0.042, "liner"); pane(X, a); pane(X, b)
	rbx("black", Vector3(0.020, 0.040, 0.17), Vector3(sd * 0.742, 2.352, -0.175), 0.008, Vector3(-0.10, 0, 0)); cyl("steel", Vector3(sd * 0.735, 2.355, -0.365), Vector3(sd * 0.750, 2.355, -0.365), 0.028, 18)
	for y: float in [3.17, 2.085]: rbx("black", Vector3(0.035, 0.13, 0.11), Vector3(sd * 0.745, y, -0.665), 0.012); cyl("black", Vector3(sd * 0.758, y - 0.075, -0.640), Vector3(sd * 0.758, y + 0.075, -0.640), 0.014, 12); bolts(Vector3(sd * 0.763, y, -0.685), Vector3(sd, 0, 0), 0.035, 3, 0.008, 0.008)
	# внутри: замок-короб и поручень
	rbx("liner2", Vector3(0.05, 0.11, 0.16), Vector3(sd * 0.675, 2.35, -0.08), 0.015); tb("black", bend([Vector3(sd * 0.69, 2.95, -0.05), Vector3(sd * 0.62, 2.95, -0.08), Vector3(sd * 0.62, 2.62, -0.54), Vector3(sd * 0.69, 2.62, -0.57)], 0.04), 0.013, 8)

func _platforms() -> void:
	for sd: float in [-1.0, 1.0]:
		var P: Array = [Vector2(0.035, 1.50), Vector2(0.035, 1.80), Vector2(-1.325, 1.80), Vector2(-1.325, 1.775), Vector2(-0.90, 1.60), Vector2(-0.79, 1.505), Vector2(-0.70, 1.325), Vector2(-0.06, 1.325)]; pan("body", _x(sd, 1.18), _s(sd, P), [], 0.45)
		for i in 9:      # просечка площадки
			for j in 5: cyl("black", Vector3(sd * (0.80 + j * 0.075), 1.799, -0.08 - i * 0.14), Vector3(sd * (0.80 + j * 0.075), 1.8025, -0.08 - i * 0.14), 0.013, 8)
		# трап: две боковины, три ступени с просечкой
		for z: float in [-0.165, -0.545]: rbx("dark", Vector3(0.21, 0.82, 0.012), Vector3(sd * 1.295, 1.04, z), 0.004); rbx("dark", Vector3(0.10, 0.07, 0.04), Vector3(sd * 1.20, 1.40, z), 0.01)
		for y: float in [1.42, 1.03, 0.655]:
			rbx("dark", Vector3(0.20, 0.035, 0.37), Vector3(sd * 1.295, y, -0.355), 0.006); for i in 7: rbx("steel", Vector3(0.17, 0.006, 0.010), Vector3(sd * 1.295, y + 0.020, -0.355 + (i - 3) * 0.05), 0.002)
		bar("dark", Vector3(sd * 1.02, 0.86, -0.20), Vector3(sd * 1.20, 0.86, -0.20), 0.05, 0.05); bar("dark", Vector3(sd * 1.02, 0.86, -0.50), Vector3(sd * 1.20, 0.86, -0.50), 0.05, 0.05)
		# поручни
		var x := sd * 1.135; tb("black", bend([Vector3(x, 1.76, -0.04), Vector3(x, 2.03, -0.04), Vector3(sd * 0.95, 2.03, 0.05), Vector3(sd * 0.80, 2.03, 0.07)], 0.06), 0.017, 10); tb("black", bend([Vector3(x, 1.76, -0.66), Vector3(x, 2.03, -0.66), Vector3(x, 2.03, -0.87)], 0.06), 0.017, 10)
		tb("black", bend([Vector3(x, 1.76, -0.87), Vector3(x, 2.725, -0.87), Vector3(x, 2.725, -1.28), Vector3(x, 1.80, -1.28)], 0.07), 0.017, 10); tb("black", [Vector3(x, 2.27, -0.87), Vector3(x, 2.27, -1.28)], 0.015, 8)
		for z: float in [-0.04, -0.66, -0.87]: turn("black", Vector3(sd * 1.18, 1.755, z), Vector3(sd * 1.192, 1.755, z), [Vector2(0.0, 0.0), Vector2(0.045, 0.0), Vector2(0.045, 0.012), Vector2(0.0, 0.012)], 16); bar("black", Vector3(x, 1.765, z), Vector3(sd * 1.185, 1.755, z), 0.03, 0.03)

# ---------- рабочее место ----------
func _cabin() -> void:
	bx("mat", Vector3(1.36, 0.012, 1.12), Vector3(0, FY + 0.006, -0.50)); bx("mat", Vector3(0.80, 0.012, 0.36), Vector3(0, FY - 0.012, 0.24)); quad("liner2", [Vector3(-0.69, 3.335, 0.04), Vector3(0.69, 3.335, 0.04), Vector3(0.69, 3.335, -1.00), Vector3(-0.69, 3.335, -1.00)]); quad("liner2", [Vector3(-0.40, 3.335, 0.25), Vector3(0.40, 3.335, 0.25), Vector3(0.69, 3.335, 0.04), Vector3(-0.69, 3.335, 0.04)])
	# панель приборов: серый короб с крыльями вдоль стёкол до пола, козырёк, пять приборов дугой, два круглых дефлектора
	var X := sheet(Vector3(0, 2.36, 0.285), Vector3.LEFT, Vector3(0, 0.80, 0.60)); var arch := PackedVector2Array(); for i in 15: var a := PI * i / 14.0; arch.append(Vector2(cos(a) * 0.235, 0.045 + sin(a) * 0.165))
	arch.append(Vector2(-0.235, -0.03)); arch.append(Vector2(0.235, -0.03)); pan("black", X, arch, [], 0.05); var rim := PackedVector2Array(); for i in 15: var a := PI * i / 14.0; rim.append(Vector2(cos(a) * 0.265, 0.045 + sin(a) * 0.195))
	rim.append(Vector2(-0.265, -0.05)); rim.append(Vector2(0.265, -0.05)); pan("liner2", X.translated_local(Vector3(0, 0, 0.030)), rim, [arch], 0.10)
	gauge(X.translated_local(Vector3(0, 0, 0.002)), Vector2(0, 0.105), 0.062, 0.08); for q: Array in [[-0.105, 0.10, 0.040, 0.55], [0.105, 0.10, 0.040, 0.45], [-0.175, 0.030, 0.034, 0.62], [0.175, 0.030, 0.034, 0.70]]: gauge(X.translated_local(Vector3(0, 0, 0.002)), Vector2(q[0], q[1]), q[2], q[3])
	for i in 9: button(X, Vector2(-0.10 + i * 0.025, 0.012), "red" if i % 4 == 0 else ("amber" if i % 2 == 0 else "green"), 0.0045)
	for sd: float in [-1.0, 1.0]:
		tb("liner2", bend([Vector3(sd * 0.24, 2.40, 0.36), Vector3(sd * 0.39, 2.33, 0.40), Vector3(sd * 0.60, 2.07, 0.12), Vector3(sd * 0.645, 1.95, 0.055), Vector3(sd * 0.645, 1.83, 0.045)], 0.08, 8), 0.062, 16); turn("black", Vector3(sd * 0.325, 2.40, 0.36), Vector3(sd * 0.310, 2.46, 0.31), [Vector2(0.050, 0.0), Vector2(0.056, 0.03), Vector2(0.052, 0.045), Vector2(0.040, 0.040), Vector2(0.0, 0.036)], 22)
	rbx("liner2", Vector3(0.46, 0.13, 0.12), Vector3(0, 2.29, 0.375), 0.04)
	# колонка, руль с ручкой, рычаг хода слева, переключатель справа
	var c := Vector3(0, 2.475, 0.045); var n := Vector3(0, 0.88, -0.47).normalized(); rbx("black", Vector3(0.15, 0.42, 0.13), Vector3(0, 2.04, 0.25), 0.03, Vector3(-0.28, 0, 0)); cyl("black", Vector3(0, 2.18, 0.20), c - n * 0.03, 0.042, 18); var R: Array = []; var u := Vector3.RIGHT; var w := n.cross(u)
	for i in 49: var a := TAU * i / 48.0; R.append(c + (u * cos(a) + w * sin(a)) * 0.20)
	tb("black", R, 0.0145, 12, false); for sd: float in [-1.0, 1.0]: bar("black", c - n * 0.012, c + u * sd * 0.195, 0.055, 0.018)
	turn("black", c - n * 0.035, c + n * 0.02, [Vector2(0.0, 0.0), Vector2(0.055, 0.0), Vector2(0.060, 0.03), Vector2(0.048, 0.050), Vector2(0.0, 0.054)], 24); var kn := c + (u * 0.9 + w * -0.42).normalized() * 0.195; turn("black", kn, kn + n, [Vector2(0.012, 0.0), Vector2(0.012, 0.02), Vector2(0.026, 0.03), Vector2(0.030, 0.05), Vector2(0.020, 0.066), Vector2(0.0, 0.07)], 18)
	tb("black", [Vector3(0.05, 2.36, 0.13), Vector3(0.17, 2.385, 0.11), Vector3(0.27, 2.41, 0.07)], 0.008, 8); cyl("black", Vector3(0.21, 2.395, 0.095), Vector3(0.295, 2.417, 0.055), 0.017, 14); tb("black", [Vector3(-0.05, 2.36, 0.13), Vector3(-0.17, 2.40, 0.11), Vector3(-0.27, 2.43, 0.07)], 0.008, 8); cyl("black", Vector3(-0.21, 2.41, 0.095), Vector3(-0.295, 2.437, 0.055), 0.015, 14)
	for q: Array in [[0.17, 0.075], [-0.19, 0.085]]: rbx("black", Vector3(q[1], 0.20, 0.018), Vector3(q[0], FY + 0.125, 0.24), 0.006, Vector3(-0.72, 0, 0)); bar("steel", Vector3(q[0], FY + 0.10, 0.27), Vector3(q[0], FY + 0.01, 0.30), 0.03, 0.02)      # педали: тормоз и подача топлива
	# пульт вдоль правого борта: круглый регулятор, клавиши (аварийная — красная), ручки климата, пепельница, подстаканник, лоток, дефлектор
	var K := sheet(Vector3(-0.585, 2.385, 0.0), Vector3(-1, 0.38, 0), Vector3.BACK); rbx("liner2", Vector3(0.20, 0.56, 1.02), Vector3(-0.60, 2.09, -0.46), 0.04); pan("liner2", K.translated_local(Vector3(0, -0.46, 0.012)), rrect(-0.095, -0.50, 0.095, 0.50, 0.03), [], 0.06)
	var Q := K.translated_local(Vector3(0, 0, 0.0125)); turn("black", Q * Vector3(0.0, -0.06, 0), Q * Vector3(0.0, -0.06, 1), [Vector2(0.044, 0.0), Vector2(0.042, 0.006), Vector2(0.024, 0.008), Vector2(0.022, 0.026), Vector2(0.0, 0.027)], 22); pan("black", Q.translated_local(Vector3(0, 0, 0.004)), rrect(-0.032, -0.36, 0.032, -0.13, 0.008), [], 0.004)
	for i in 6: pan("red" if i == 0 else "black", Q.translated_local(Vector3(0, 0, 0.011)), rrect(-0.024, -0.168 - i * 0.036, 0.024, -0.139 - i * 0.036, 0.004), [], 0.008); if i > 0: pan("white", Q.translated_local(Vector3(0, 0, 0.0116)), rrect(-0.006, -0.158 - i * 0.036, 0.006, -0.150 - i * 0.036, 0.002), [], 0.0006)
	pan("black", Q.translated_local(Vector3(0, 0, 0.004)), rrect(-0.040, -0.50, 0.040, -0.385, 0.008), [], 0.004); for y: float in [-0.415, -0.468]: turn("black", Q * Vector3(0, y, 0.004), Q * Vector3(0, y, 1), [Vector2(0.017, 0.0), Vector2(0.015, 0.016), Vector2(0.0, 0.017)], 16); bx("white", Vector3(0.002, 0.012, 0.001), Q * Vector3(0, y, 0.0225), K.basis.get_euler())
	pan("black", Q.translated_local(Vector3(0, 0, 0.006)), rrect(-0.040, -0.60, 0.040, -0.53, 0.006), [], 0.006); turn("black", Q * Vector3(0, -0.68, 0), Q * Vector3(0, -0.68, 1), [Vector2(0.050, 0.0), Vector2(0.050, 0.018), Vector2(0.042, 0.018), Vector2(0.040, 0.002), Vector2(0.0, 0.001)], 24); pan("liner2", Q.translated_local(Vector3(0, 0, 0.022)), rrect(-0.075, -0.93, 0.075, -0.76, 0.02), [rrect(-0.062, -0.917, 0.062, -0.773, 0.015)], 0.022); pan("liner", Q.translated_local(Vector3(0, 0, 0.002)), rrect(-0.064, -0.92, 0.064, -0.77, 0.015), [], 0.001)
	# джойстик рабочего оборудования на пульте у кресла
	rbx("liner2", Vector3(0.15, 0.22, 0.34), Vector3(-0.395, 2.12, -0.16), 0.025); pan("black", sheet(Vector3(-0.395, 2.232, -0.10), Vector3.LEFT, Vector3.BACK), rrect(-0.055, -0.07, 0.055, 0.07, 0.012), [], 0.004); stick(Vector3(-0.395, 2.233, -0.10), Vector3(-0.05, 0, 0), 0.24, false); rbx("black", Vector3(0.09, 0.05, 0.30), Vector3(-0.395, 2.335, -0.44), 0.02); bx("liner2", Vector3(0.05, 0.12, 0.16), Vector3(-0.395, 2.26, -0.42))
	seat(Vector3(0, FY + 0.01, -0.56), 0.0, false); rbx("black", Vector3(0.075, 0.05, 0.32), Vector3(0.315, FY + 0.585, -0.60), 0.018); bx("black", Vector3(0.03, 0.16, 0.05), Vector3(0.315, FY + 0.51, -0.74))
	# полусферическое зеркало под потолком, плафон, козырёк от солнца
	tb("black", [Vector3(-0.24, 3.33, 0.10), Vector3(-0.24, 3.27, 0.10)], 0.010, 8); turn("black", Vector3(-0.24, 3.20, 0.115), Vector3(-0.24, 3.19, 0.0), [Vector2(0.0, 0.0), Vector2(0.105, 0.004), Vector2(0.108, 0.020), Vector2(0.100, 0.022)], 26); turn("chrome", Vector3(-0.24, 3.199, 0.094), Vector3(-0.24, 3.189, -0.02), [Vector2(0.100, 0.0), Vector2(0.085, 0.012), Vector2(0.055, 0.021), Vector2(0.0, 0.026)], 26)
	rbx("screen", Vector3(0.20, 0.016, 0.07), Vector3(0, 3.325, -0.45), 0.006); rbx("black", Vector3(0.62, 0.012, 0.15), Vector3(0.02, 3.315, 0.155), 0.005, Vector3(0.18, 0, 0)); for i in 5: rbx("black", Vector3(0.020, 0.012, 0.06), Vector3(-0.30 + i * 0.15, 2.49, -1.02), 0.003)
	rbx("liner2", Vector3(1.30, 0.62, 0.06), Vector3(0, 2.17, -1.02), 0.02); bx("liner2", Vector3(0.04, 0.60, 1.00), Vector3(0.665, 0, 0) * 0.0 + Vector3(-0.695, 2.13, -0.55))

# ---------- передняя полурама ----------
func _front() -> void:
	var T: Array = [Vector2(0.28, 0.48), Vector2(0.28, 1.45), Vector2(0.42, 1.50), Vector2(0.54, 1.60), Vector2(0.60, 1.74), Vector2(0.66, 1.95), Vector2(0.72, 2.12), Vector2(0.80, 2.165), Vector2(0.93, 2.16), Vector2(1.01, 2.09), Vector2(1.06, 1.82), Vector2(1.12, 1.30), Vector2(1.12, 0.62), Vector2(0.78, 0.48)]
	for sd: float in [-1.0, 1.0]:
		for x: float in [0.655, 0.475]: pan("dark", _x(sd, x), _s(sd, T), [], 0.04)
		var cp := [Vector2(1.04, 1.845), Vector2(0.625, 1.97)]; bar("dark", Vector3(sd * 0.548, 1.845, 1.045), Vector3(sd * 0.548, 1.965, 0.625), 0.235, 0.05); assert(cp.size() == 2)
		cyl("steel", p3(A, sd * 0.40), p3(A, sd * 0.70), 0.050, 20); cyl("dark", p3(A, sd * 0.655), p3(A, sd * 0.685), 0.095, 24); rbx("steel", Vector3(0.012, 0.10, 0.05), Vector3(sd * 0.69, 2.05, 0.755), 0.004); cyl("steel", p3(B, sd * 0.41), p3(B, sd * 0.68), 0.040, 18); rbx("black", Vector3(0.018, 0.20, 0.095), Vector3(sd * 0.662, 1.415, 0.74), 0.008)
		pan("dark", _x(sd, 0.44), _s(sd, [Vector2(0.28, 0.48), Vector2(0.28, 1.24), Vector2(1.95, 1.24), Vector2(1.98, 1.10), Vector2(1.90, 0.98), Vector2(1.40, 0.98), Vector2(1.10, 0.55), Vector2(0.90, 0.48)]), [], 0.04)
		# крыло: лист над задней половиной колеса, отбортовка, рифление
		var W := [Vector2(1.46, 1.655), Vector2(1.36, 1.685), Vector2(1.12, 1.68), Vector2(1.02, 1.63), Vector2(0.74, 1.09)]
		for i in W.size() - 1: bar("body", Vector3(sd * 0.985, W[i].y, W[i].x), Vector3(sd * 0.985, W[i + 1].y, W[i + 1].x), 0.55, 0.010); bar("body", Vector3(sd * 1.255, W[i].y - 0.02, W[i].x), Vector3(sd * 1.255, W[i + 1].y - 0.02, W[i + 1].x), 0.012, 0.045)
		for i in 5: rbx("body", Vector3(0.045, 0.012, 0.22), Vector3(sd * (0.80 + i * 0.09), 1.690, 1.24), 0.005)
		bar("dark", Vector3(sd * 0.66, 1.58, 0.98), Vector3(sd * 1.10, 1.62, 1.02), 0.05, 0.05); bar("dark", Vector3(sd * 0.66, 1.25, 0.83), Vector3(sd * 1.10, 1.25, 0.83), 0.05, 0.05)
		# фара в клетке на кронштейне башни
		bar("dark", Vector3(sd * 0.66, 1.90, 0.76), Vector3(sd * 0.97, 2.02, 0.80), 0.06, 0.05); rbx("black", Vector3(0.27, 0.20, 0.14), Vector3(sd * 0.97, 2.15, 0.79), 0.025); rbx("lens", Vector3(0.22, 0.15, 0.012), Vector3(sd * 0.97, 2.15, 0.862), 0.004); for i in 4: bar("black", Vector3(sd * 0.97 - 0.12 + i * 0.08, 2.055, 0.885), Vector3(sd * 0.97 - 0.12 + i * 0.08, 2.245, 0.885), 0.008, 0.008)
		rbx("amber", Vector3(0.05, 0.11, 0.09), Vector3(sd * 1.125, 2.15, 0.80), 0.010); bar("black", Vector3(sd * 0.97 - 0.135, 2.15, 0.885), Vector3(sd * 0.97 + 0.135, 2.15, 0.885), 0.008, 0.008)
	rbx("dark", Vector3(0.88, 0.05, 1.68), Vector3(0, 1.225, 1.12), 0.01); rbx("dark", Vector3(0.96, 1.00, 0.04), Vector3(0, 0.98, 0.30), 0.01); rbx("dark", Vector3(0.92, 0.62, 0.05), Vector3(0, 1.62, 0.74), 0.01); rbx("dark", Vector3(0.88, 0.30, 0.05), Vector3(0, 1.10, 1.94), 0.01); rbx("dark", Vector3(0.96, 0.05, 0.86), Vector3(0, 0.50, 0.68), 0.01)
	for x: float in [-0.15, 0.15]: pan("dark", _x(1.0, x + 0.02), _s(1.0, [Vector2(0.72, 1.25), Vector2(0.72, 1.92), Vector2(1.20, 2.16), Vector2(1.38, 2.14), Vector2(1.42, 2.02), Vector2(1.36, 1.92), Vector2(1.10, 1.60), Vector2(1.08, 1.25)]), [], 0.04)      # щёки опоры цилиндра ковша
	cyl("steel", p3(C, -0.20), p3(C, 0.20), 0.045, 18)
	for y: Array in [[0.555, 0.055], [1.42, 0.055]]:
		var pp := PackedVector2Array(); for i in 13: var a := PI * i / 12.0; pp.append(Vector2(cos(a) * 0.17, sin(a) * 0.17))
		pp.append(Vector2(-0.42, -0.31)); pp.append(Vector2(0.42, -0.31)); pan("dark", sheet(Vector3(0, y[0], 0), Vector3.RIGHT, Vector3.FORWARD), pp, [], y[1])
	_axle(1.65); _axle_mount(1.65)
	for sd: float in [-1.0, 1.0]: tb("hose", bend([Vector3(sd * 0.10, 1.70, 0.80), Vector3(sd * 0.20, 2.10, 0.95), Vector3(sd * 0.20, 2.19, 1.40), Vector3(sd * 0.14, 2.17, 2.05)], 0.10), 0.020, 8)

# ---------- рабочее оборудование ----------
func _arm(fr: Node3D) -> void:
	var bo := _node("boom", fr, p3(A)); _at(A)
	var P: Array = []; for q: Vector2 in [Vector2(-0.02, 0.115), Vector2(0.10, 0.075), Vector2(0.62, -0.13), Vector2(1.139, -0.335), Vector2(1.371, -0.470), Vector2(1.60, -0.590), Vector2(1.80, -0.625), Vector2(1.90, -0.70), Vector2(1.93, -0.86), Vector2(1.955, -1.02), Vector2(1.995, -1.20), Vector2(2.065, -1.45), Vector2(2.185, -1.635), Vector2(2.310, -1.72), Vector2(2.350, -1.84), Vector2(2.32, -1.94), Vector2(2.21, -1.955), Vector2(2.04, -1.877), Vector2(1.634, -1.497), Vector2(1.416, -1.266), Vector2(1.31, -1.17), Vector2(1.223, -1.185), Vector2(1.13, -1.12), Vector2(1.12, -1.02), Vector2(1.16, -0.93), Vector2(0.86, -0.72), Vector2(0.42, -0.40), Vector2(-0.03, -0.11), Vector2(-0.11, 0.0)]: P.append(q + A)
	for sd: float in [-1.0, 1.0]:
		pan("dark", _x(sd, 0.58), rpoly(Array(_s(sd, P)), 0.05), [], 0.06); cyl("dark", p3(A, sd * 0.49), p3(A, sd * 0.61), 0.10, 26); cyl("dark", p3(G, sd * 0.49), p3(G, sd * 0.61), 0.115, 26)
		for x: float in [0.44, 0.62]: pan("dark", _x(sd, x + 0.02), rpoly(Array(_s(sd, [J + Vector2(-0.12, -0.10), J + Vector2(0.12, -0.10), J + Vector2(0.16, 0.24), J + Vector2(-0.10, 0.24)])), 0.05), [], 0.022)
		cyl("steel", p3(J, sd * 0.42), p3(J, sd * 0.66), 0.038, 18); rbx("black", Vector3(0.012, 0.15, 0.09), Vector3(sd * 0.585, 0.50, 2.745), 0.004, Vector3(0.75, 0, 0))
		pan("dark", _x(sd, 0.17), rpoly(Array(_s(sd, [E + Vector2(-0.52, -0.10), E + Vector2(-0.10, -0.15), E + Vector2(0.10, -0.12), E + Vector2(0.15, 0.03), E + Vector2(0.06, 0.15), E + Vector2(-0.10, 0.16), E + Vector2(-0.52, 0.14)])), 0.05), [], 0.045)
	rbx("dark", Vector3(1.05, 0.24, 0.25), Vector3(0, 1.35, 2.245), 0.03); cyl("steel", p3(E, -0.20), p3(E, 0.20), 0.050, 20); turn("dark", p3(E, 0.17), p3(E, 0.20), [Vector2(0.10, 0.0), Vector2(0.10, 0.03), Vector2(0.0, 0.03)], 24); turn("dark", p3(E, -0.17), p3(E, -0.20), [Vector2(0.10, 0.0), Vector2(0.10, 0.03), Vector2(0.0, 0.03)], 24); F = Transform3D.IDENTITY; _flush(bo, "zl50_boom")
	var ro := _node("rocker", bo, p3(E - A)); _at(E); var u := Vector2(0, 0)
	var Q: Array = [Vector2(2.61, 2.05), Vector2(2.68, 2.085), Vector2(2.76, 2.05), Vector2(2.785, 1.96), Vector2(2.75, 1.78), Vector2(2.765, 1.56), Vector2(2.82, 1.34), Vector2(2.80, 1.18), Vector2(2.70, 0.96), Vector2(2.52, 0.66), Vector2(2.42, 0.43), Vector2(2.35, 0.375), Vector2(2.26, 0.385), Vector2(2.21, 0.46), Vector2(2.22, 0.55), Vector2(2.34, 0.78), Vector2(2.44, 1.02), Vector2(2.50, 1.24), Vector2(2.52, 1.42), Vector2(2.55, 1.72), Vector2(2.58, 1.90)]
	for x: float in [0.115, -0.065]: pan("dark", _x(1.0, x), rpoly(Array(_s(1.0, Q)), 0.03), [], 0.05)
	for q: Vector2 in [FT, D]: cyl("steel", p3(q, -0.15), p3(q, 0.15), 0.042, 18); cyl("dark", p3(q, 0.115), p3(q, 0.135), 0.075, 22); cyl("dark", p3(q, -0.115), p3(q, -0.135), 0.075, 22)
	cyl("dark", p3(E, -0.115), p3(E, 0.115), 0.125, 28); bar("dark", p3(Vector2(2.655, 1.80)), p3(Vector2(2.64, 1.46)), 0.14, 0.12); bar("dark", p3(Vector2(2.60, 1.12)), p3(Vector2(2.40, 0.72)), 0.14, 0.12); assert(u == Vector2.ZERO); F = Transform3D.IDENTITY; _flush(ro, "zl50_rocker")
	var ln := _node("link", bo, p3(D - A)); _at(D); bar("dark", p3(D), p3(H), 0.075, 0.115); for q: Vector2 in [D, H]: cyl("dark", p3(q, -0.055), p3(q, 0.055), 0.092, 24)
	F = Transform3D.IDENTITY; _flush(ln, "zl50_link")
	var bk := _node("bucket", bo, p3(G - A)); _at(G); _bucket(); F = Transform3D.IDENTITY; _flush(bk, "zl50_bucket")
func _bucket() -> void:
	# обечайка: днище, дуга, верхний лист — по профилю чертежа
	var S: Array = [Vector2(4.16, 0.012), Vector2(3.62, 0.035)]; for i in range(1, 12): var a := deg_to_rad(lerpf(-84.0, -202.0, i / 11.0)); S.append(Vector2(3.60, 0.47) + Vector2(cos(a), sin(a)) * Vector2(0.425, 0.435))
	S.append(Vector2(3.33, 0.86)); S.append(Vector2(3.36, 1.035)); S.append(Vector2(3.65, 1.105))
	strip("body", S, -1.45, 1.45, 0.022)
	var W: Array = [Vector2(4.14, 0.03)]; W.append_array(S.slice(1)); W.append(Vector2(3.67, 1.09))
	for sd: float in [-1.0, 1.0]:
		pan("body", _x(sd, 1.462), _s(sd, W), [], 0.022); pan("body", _x(sd, 1.478), _s(sd, [Vector2(4.17, 0.02), Vector2(4.00, 0.02), Vector2(3.60, 1.075), Vector2(3.675, 1.115), Vector2(3.98, 0.50)]), [], 0.018)
	rbx("wear", Vector3(2.96, 0.030, 0.24), Vector3(0, 0.005, 4.10), 0.006); for x: float in [-1.0, -0.33, 0.33, 1.0]: rbx("wear", Vector3(0.10, 0.02, 0.42), Vector3(x, -0.012, 3.60), 0.004)
	for i in 8:      # адаптер с двумя болтами и коронка
		var x := (i - 3.5) * 0.415; rbx("wear", Vector3(0.105, 0.075, 0.25), Vector3(x, 0.052, 4.12), 0.012); for z: float in [4.045, 4.145]: cyl("steel", Vector3(x, 0.088, z), Vector3(x, 0.106, z), 0.021, 6)
		var R: Array = []; for q: Array in [[4.20, 0.056, 0.050, 0.030], [4.30, 0.050, 0.042, 0.022], [4.455, 0.040, 0.012, -0.012]]: R.append(PackedVector3Array([Vector3(x - q[1], q[3] - q[2], q[0]), Vector3(x + q[1], q[3] - q[2], q[0]), Vector3(x + q[1], q[3] + q[2], q[0]), Vector3(x - q[1], q[3] + q[2], q[0])]))
		loft("wear", R)
	# козырёк против просыпания, проушины
	var X := sheet(Vector3(0, 1.10, 3.655), Vector3.LEFT, Vector3(0, 0.14, 0.125)); pan("body", X, PackedVector2Array([Vector2(-0.62, -0.01), Vector2(0.62, -0.01), Vector2(0.36, 0.185), Vector2(-0.36, 0.185)]), [], 0.016); for x: float in [-0.30, 0.30]: pan("body", _x(1.0, x), _s(1.0, [Vector2(3.46, 1.055), Vector2(3.65, 1.10), Vector2(3.775, 1.235)]), [], 0.012)
	var U: Array = [Vector2(3.36, 1.0), Vector2(3.24, 0.955), Vector2(2.95, 0.80), Vector2(2.895, 0.71), Vector2(2.92, 0.62), Vector2(3.08, 0.44), Vector2(3.19, 0.40), Vector2(3.20, 0.60), Vector2(3.30, 0.84)]; var V: Array = [Vector2(3.20, 0.62), Vector2(3.08, 0.42), Vector2(3.005, 0.26), Vector2(3.01, 0.17), Vector2(3.07, 0.125), Vector2(3.25, 0.075)]; for i in 8: var e := deg_to_rad(-110.0 - i * 12.0); V.append(Vector2(3.60 + cos(e) * 0.419, 0.47 + sin(e) * 0.429))
	for x: float in [0.105, -0.075]: pan("body", _x(1.0, x), rpoly(Array(_s(1.0, U)), 0.02), [], 0.030)
	cyl("steel", p3(H, -0.13), p3(H, 0.13), 0.045, 18); rbx("body", Vector3(0.018, 0.16, 0.085), Vector3(0.112, 0.725, 3.045), 0.006, Vector3(0.65, 0, 0))
	for sd: float in [-1.0, 1.0]:
		for x: float in [0.485, 0.655]: pan("body", _x(sd, x), rpoly(Array(_s(sd, V)), 0.02), [], 0.032)
		cyl("steel", p3(G, sd * 0.44), p3(G, sd * 0.68), 0.045, 18); rbx("body", Vector3(0.016, 0.17, 0.10), Vector3(sd * 0.664, 0.29, 3.12), 0.006)
		var W2: Array = [Vector2(3.335, 0.875), Vector2(3.27, 0.885), Vector2(3.135, 0.66), Vector2(3.11, 0.47), Vector2(3.13, 0.31)]; for i in 4: var e := deg_to_rad(-160.0 - i * 12.0); W2.append(Vector2(3.60 + cos(e) * 0.419, 0.47 + sin(e) * 0.429))
		pan("body", _x(sd, 1.0), _s(sd, W2), [], 0.022)
	rbx("body", Vector3(2.86, 0.10, 0.07), Vector3(0, 0.975, 3.315), 0.02)

# ---------- колесо 23.5-25, рисунок L-3 ----------
func _wheel() -> void:
	var w := 0.30; turn("tyre", Vector3(-w, 0, 0), Vector3(w, 0, 0), [Vector2(0.330, 0.06), Vector2(0.40, 0.030), Vector2(0.52, 0.006), Vector2(0.62, 0.0), Vector2(0.70, 0.016), Vector2(0.745, 0.050), Vector2(0.765, 0.12), Vector2(0.772, 0.30), Vector2(0.765, 0.48), Vector2(0.745, 0.55), Vector2(0.70, 0.584), Vector2(0.62, 0.60), Vector2(0.52, 0.594), Vector2(0.40, 0.570), Vector2(0.330, 0.54)], 56)
	for i in 22:
		for sd: float in [-1.0, 1.0]:
			var a0 := TAU * (i + (0.5 if sd > 0.0 else 0.0)) / 22.0; var R: Array = []      # грунтозацеп: от середины беговой к плечу с изломом, по боковине вниз
			for q: Array in [[0.020, 0.0, 0.806, 0.062], [0.11, 0.055, 0.806, 0.066], [0.20, 0.075, 0.804, 0.070], [0.272, 0.080, 0.786, 0.072], [0.302, 0.080, 0.745, 0.066], [0.312, 0.080, 0.655, 0.046]]:
				var r: float = q[2]; var ri := (0.745 if r > 0.79 else r - 0.055); var x: float = sd * q[0]; var xi: float = sd * (q[0] if r > 0.79 else q[0] - 0.045); var h: float = q[3] / r; var c := a0 + float(q[1]) * 1.6; R.append(PackedVector3Array([Vector3(xi, cos(c - h) * ri, sin(c - h) * ri), Vector3(x, cos(c - h * 0.86) * r, sin(c - h * 0.86) * r), Vector3(x, cos(c + h * 0.86) * r, sin(c + h * 0.86) * r), Vector3(xi, cos(c + h) * ri, sin(c + h) * ri)]))
			loft("tyre", R)
	for sd: float in [-1.0, 1.0]: turn("body", Vector3(sd * 0.27, 0, 0), Vector3(sd * 0.02, 0, 0), [Vector2(0.335, 0.0), Vector2(0.372, 0.0), Vector2(0.380, 0.012), Vector2(0.372, 0.028), Vector2(0.345, 0.034), Vector2(0.318, 0.036), Vector2(0.305, 0.060), Vector2(0.300, 0.25), Vector2(0.290, 0.25), Vector2(0.293, 0.06), Vector2(0.312, 0.03), Vector2(0.335, 0.0)], 44)
	turn("body", Vector3(0.06, 0, 0), Vector3(0.24, 0, 0), [Vector2(0.302, 0.0), Vector2(0.302, 0.02), Vector2(0.285, 0.035), Vector2(0.200, 0.045), Vector2(0.185, 0.060)], 40); bolts(Vector3(0.107, 0, 0), Vector3.RIGHT, 0.240, 12, 0.017, 0.030)
	turn("dark", Vector3(0.10, 0, 0), Vector3(0.30, 0, 0), [Vector2(0.186, 0.0), Vector2(0.186, 0.07), Vector2(0.170, 0.10), Vector2(0.125, 0.125), Vector2(0.115, 0.145), Vector2(0.0, 0.150)], 32); bolts(Vector3(0.222, 0, 0), Vector3.RIGHT, 0.095, 6, 0.010, 0.030); turn("dark", Vector3(-0.30, 0, 0), Vector3(-0.02, 0, 0), [Vector2(0.17, 0.0), Vector2(0.23, 0.04), Vector2(0.23, 0.12), Vector2(0.19, 0.20), Vector2(0.19, 0.28)], 30)
	cyl("bright", Vector3(0.12, 0.275, 0.05), Vector3(0.20, 0.30, 0.055), 0.008, 8)

func _signs(re: Node3D) -> void:
	for sd: float in [-1.0, 1.0]: grt(re, Vector3(sd * 0.585, 1.86, -1.857), Vector3(0, 0, -sd), 0.55)      # знак владельца на капоте под маркой
	for sd: float in [-1.0, 1.0]:
		var u := Vector3(0, 0, -sd); re.add_child(decal("res://assets/models/zl50n/xcmg.png", Vector3(sd * 0.5885, 2.325, -1.845), u, Vector3.UP, 0.68)); re.add_child(decal("res://assets/models/zl50n/strip.png", Vector3(sd * 0.5885, 2.188, -1.90), u, Vector3.UP, 0.89))
		var e := Vector2(1.039, -0.41).normalized(); var c := Vector2(0.78, -0.193) + Vector2(e.y, -e.x) * 0.17      # вдоль верхней кромки листа стрелы, на 0,17 м ниже неё (как на фото zl50gn_2)
		var n := decal("res://assets/models/zl50n/zl50gn.png", Vector3(sd * 0.5835, c.y, c.x), Vector3(0, e.y, e.x) * -sd, Vector3(0, e.x, -e.y), 0.74); (v.parts["boom"] as Node3D).add_child(n)
	re.add_child(decal("res://assets/models/zl50n/xcmg.png", Vector3(0, 3.435, 0.3775), Vector3.RIGHT, Vector3.UP, 0.26))
