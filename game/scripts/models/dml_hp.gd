class_name DmlHp
extends MachineKit
## Epiroc DML HP — наружная модель и кабина. Размеры — docs/measure/dml_hp.md (таблица и чертёж завода); внутри кабины — ОЦЕНКА по описанию завода:
## поворотное кресло, пульт бурильщика по всей ширине под лобовым стеклом, электрогидравлические джойстики, сенсорный экран RCS, две распашные двери.
const PIV := Vector3(0.0, 2.886, 2.44)      # шарнир мачты
const HOLE := 1.16                           # ось скважины от шарнира вперёд (z мачты)
const TOP := 8.85                            # шпиндель вращателя вверху (y мачты)
const LOW := -1.10                           # нижний упор: 1,79 м над землёй
const ROD := 9.10
const LIFT_A := Vector3(0.70, 1.74, 1.94)
const LIFT_B := Vector3(0.70, 1.59, 0.0)      # в осях мачты
const GRAPH := Color(0.050, 0.083, 0.112)
var rig: DrillRig

static func build(r: DrillRig) -> void:
	var m := DmlHp.new(); m.rig = r; m.mats(Color(0.955, 0.735, 0.12), Color(0.25, 0.275, 0.305))      # цвета сняты с фото брошюры: жёлтый 247/194/66 на солнце, графит 101/105/116
	m.M["rust"] = plain(Color(0.20, 0.105, 0.060), 0.82, 0.35); m.M["pipe"] = plain(Color(0.235, 0.225, 0.215), 0.55, 0.7); m.M["mat"] = plain(Color(0.045, 0.045, 0.045), 0.9); m.M["soot"] = plain(Color(0.10, 0.085, 0.075), 0.8, 0.4)
	m._under(); m._frame_(); m._cooler(); m._engine(); m._dust(); m._tank(); m._decks(); m._cab(); var mi := m.k.build(r); mi.name = "body"
	m._cabin(); var ci := m.k.build(r); ci.name = "cabin"; ci.visibility_range_end = 60.0
	m._jacks(); m._mast(); m._lifts(); m._signs(); r.lens = m.M.lens; r.beacon = m.M.amber

# ---------- ход ----------
func _under() -> void:
	for sd: float in [-1.0, 1.0]:
		var x := sd * 1.4545; var rp := 0.40; var P := PackedVector2Array(); for i in 13: P.append(Vector2(lerpf(-1.99, 2.08, i / 12.0), 0.07))
		for i in range(1, 15): var a := deg_to_rad(lerpf(-90.0, 80.0, i / 14.0)); P.append(Vector2(2.08 + rp * cos(a), 0.47 + rp * sin(a)))
		for i in range(1, 7): P.append(Vector2(lerpf(2.149, 1.05, i / 6.0), lerpf(0.864, 1.035, i / 6.0) - 0.018 * sin(PI * i / 6.0)))
		for i in range(1, 9): P.append(Vector2(lerpf(1.05, -0.52, i / 8.0), 1.035 - 0.030 * sin(PI * i / 8.0)))
		for i in range(1, 8): P.append(Vector2(lerpf(-0.52, -2.059, i / 7.0), lerpf(1.035, 0.864, i / 7.0) - 0.030 * sin(PI * i / 7.0)))
		for i in range(1, 14): var a := deg_to_rad(lerpf(100.0, 270.0, i / 14.0)); P.append(Vector2(-1.99 + rp * cos(a), 0.47 + rp * sin(a)))
		var t := MachineKit.Track.new(); t.name = "track"; rig.add_child(t); t.setup(P, x, 0.2159, MachineKit.shoe(0.851, 0.2159, M.track)); rig.tracks.append(t)
		# рама тележки: короб с наклонным верхом, направляющие щитки
		pan("dark", sheet(Vector3(x + 0.235, 0, 0), Vector3(0, 0, -1), Vector3.UP), PackedVector2Array([Vector2(-1.72, 0.29), Vector2(1.55, 0.29), Vector2(1.72, 0.40), Vector2(1.72, 0.52), Vector2(1.45, 0.64), Vector2(-1.45, 0.64), Vector2(-1.72, 0.58)]), [rrect(-0.72, 0.42, -0.56, 0.54, 0.02), rrect(0.50, 0.42, 0.66, 0.54, 0.02)], 0.47)
		for e: float in [-1.0, 1.0]: bar("dark", Vector3(x + e * 0.17, 0.27, 1.55), Vector3(x + e * 0.17, 0.27, -1.55), 0.020, 0.16)
		for i in 8:
			var z := 1.47 - i * 0.42; turn("steel", Vector3(x - 0.18, 0.225, z), Vector3(x + 0.18, 0.225, z), [Vector2(0.045, -0.02), Vector2(0.075, 0.0), Vector2(0.125, 0.03), Vector2(0.125, 0.05), Vector2(0.105, 0.055), Vector2(0.105, 0.305), Vector2(0.125, 0.31), Vector2(0.125, 0.33), Vector2(0.075, 0.36), Vector2(0.045, 0.38)], 18)
		for z: float in [1.05, -0.52]: turn("steel", Vector3(x - 0.16, 0.90, z), Vector3(x + 0.20, 0.90, z), [Vector2(0.0, 0.0), Vector2(0.10, 0.0), Vector2(0.10, 0.02), Vector2(0.085, 0.03), Vector2(0.085, 0.29), Vector2(0.10, 0.30), Vector2(0.10, 0.33), Vector2(0.06, 0.36), Vector2(0.0, 0.36)], 20); bx("dark", Vector3(0.10, 0.30, 0.14), Vector3(x - sd * 0.10, 0.76, z))
		# натяжное колесо
		turn("steel", Vector3(x - 0.14, 0.47, -1.99), Vector3(x + 0.14, 0.47, -1.99), [Vector2(0.0, -0.03), Vector2(0.09, -0.03), Vector2(0.10, 0.02), Vector2(0.29, 0.05), Vector2(0.352, 0.05), Vector2(0.352, 0.09), Vector2(0.38, 0.10), Vector2(0.38, 0.18), Vector2(0.352, 0.19), Vector2(0.352, 0.23), Vector2(0.29, 0.23), Vector2(0.10, 0.26), Vector2(0.09, 0.31), Vector2(0.0, 0.31)], 32); for e: float in [-1.0, 1.0]: bx("dark", Vector3(0.03, 0.16, 0.62), Vector3(x + e * 0.19, 0.47, -1.83))
		# ведущее колесо: вращается вместе с лентой
		var F0 := F; F = Transform3D.IDENTITY; var kb := k; k = Kit.new(); turn("steel", Vector3(-0.045, 0, 0), Vector3(0.045, 0, 0), [Vector2(0.0, 0.0), Vector2(0.345, 0.0), Vector2(0.345, 0.09), Vector2(0.0, 0.09)], 24)
		for i in 12: var a := TAU * i / 12.0; bx("steel", Vector3(0.075, 0.085, 0.085), Vector3(0, sin(a) * 0.365, cos(a) * 0.365), Vector3(-a, 0, 0))
		turn("dark", Vector3(0, 0, 0), Vector3(sd, 0, 0), [Vector2(0.275, 0.02), Vector2(0.275, 0.20), Vector2(0.255, 0.23), Vector2(0.20, 0.24), Vector2(0.19, 0.315), Vector2(0.165, 0.33), Vector2(0.0, 0.33)], 28); bolts(Vector3(sd * 0.235, 0, 0), Vector3(sd, 0, 0), 0.228, 16, 0.013, 0.016); bolts(Vector3(sd * 0.33, 0, 0), Vector3(sd, 0, 0), 0.13, 8, 0.010, 0.012)
		var w := Node3D.new(); w.name = "sprocket"; w.position = Vector3(x, 0.47, 2.08); rig.add_child(w); k.build(w); rig.sprockets.append(w); k = kb; F = F0
	# балансир и жёсткая ось
	rbx("dark", Vector3(2.15, 0.30, 0.44), Vector3(0, 0.76, 0.62), 0.03); rbx("dark", Vector3(2.15, 0.26, 0.40), Vector3(0, 0.74, -0.98), 0.03); cyl("steel", Vector3(0, 0.92, 0.36), Vector3(0, 0.92, 0.88), 0.085, 24)
	for x: float in [-0.52, 0.52]: rbx("dark", Vector3(0.26, 0.34, 0.50), Vector3(x, 0.95, -0.98), 0.02)
	for z: float in [0.34, 0.90]: bx("dark", Vector3(0.70, 0.34, 0.05), Vector3(0, 0.96, z))
	for i in 5: tb("hose", bend([Vector3(-0.30 + i * 0.13, 1.10, 0.2), Vector3(-0.25 + i * 0.12, 0.86, 1.2), Vector3(0.75, 0.70 + i * 0.03, 1.75), Vector3(1.15, 0.52, 1.98)], 0.25), 0.016, 6)

# ---------- рама и палуба ----------
func _frame_() -> void:
	for x: float in [-0.55, 0.55]: rbx("dark", Vector3(0.20, 0.32, 6.15), Vector3(x, 1.25, -0.30), 0.02)
	for z: float in [2.66, 1.75, 0.55, -0.75, -2.05, -3.28]: rbx("dark", Vector3(3.10, 0.18, 0.14), Vector3(0, 1.30, z), 0.015)
	pan("dark", sheet(Vector3(0, 1.44, 0), Vector3.BACK, Vector3.RIGHT), PackedVector2Array([Vector2(2.73, -1.65), Vector2(-3.30, -1.65), Vector2(-3.30, 1.636), Vector2(2.02, 1.636), Vector2(2.73, 0.95)]), [], 0.02)
	for q: Array in [[Vector3(-1.64, 1.375, 2.73), Vector3(-1.64, 1.375, -3.30)], [Vector3(1.626, 1.375, 2.02), Vector3(1.626, 1.375, -3.30)], [Vector3(-1.65, 1.375, 2.72), Vector3(0.95, 1.375, 2.72)], [Vector3(-1.65, 1.375, -3.29), Vector3(1.63, 1.375, -3.29)]]: bar("dark", q[0], q[1], 0.05, 0.13)
	for i in 9: var z := 2.4 - i * 0.68; for sd: float in [-1.0, 1.0]: bar("dark", Vector3(sd * 0.62, 1.16, z), Vector3(sd * 1.58, 1.33, z), 0.012, 0.10)
	# стойка мачты
	for sd: float in [-1.0, 1.0]:
		pan("dark", sheet(Vector3(sd * 0.86, 0, 0), Vector3(0, 0, -1), Vector3.UP), rpoly([Vector2(-2.68, 1.10), Vector2(-1.35, 1.10), Vector2(-1.45, 1.44), Vector2(-2.24, 2.80), Vector2(-2.30, 3.04), Vector2(-2.58, 3.04), Vector2(-2.66, 2.80)], 0.05), [rpoly([Vector2(-2.50, 1.62), Vector2(-1.82, 1.62), Vector2(-2.38, 2.55), Vector2(-2.50, 2.55)], 0.06)], 0.045)
		cyl("steel", Vector3(sd * 0.60, PIV.y, PIV.z), Vector3(sd * 0.90, PIV.y, PIV.z), 0.062, 24); cyl("dark", Vector3(sd * 0.86, PIV.y, PIV.z), Vector3(sd * 0.885, PIV.y, PIV.z), 0.13, 24); bolts(Vector3(sd * 0.885, PIV.y, PIV.z), Vector3(sd, 0, 0), 0.10, 6)
		rbx("dark", Vector3(0.12, 0.26, 0.20), Vector3(sd * 0.70, 1.62, 1.94), 0.03); cyl("steel", Vector3(sd * 0.60, LIFT_A.y, LIFT_A.z), Vector3(sd * 0.80, LIFT_A.y, LIFT_A.z), 0.045, 18)
	rbx("dark", Vector3(1.70, 0.16, 0.16), Vector3(0, 1.72, 2.52), 0.02)
	rbx("dark", Vector3(1.30, 0.12, 0.14), Vector3(0, 2.92, -3.12), 0.02); for sd: float in [-1.0, 1.0]: bar("dark", Vector3(sd * 0.55, 1.44, -3.12), Vector3(sd * 0.55, 2.90, -3.12), 0.12, 0.12)      # ложемент лежащей мачты
	bx("rubber", Vector3(1.22, 0.05, 0.13), Vector3(0, 2.98, -3.12))

# ---------- радиаторы: два блока за сетками ----------
func _cooler() -> void:
	var y0 := 1.44; var y1 := 3.40; var z0 := 0.80; var z1 := -1.79; var X := 1.60
	for z: float in [z0, (z0 + z1) * 0.5, z1]: rbx("body", Vector3(0.40, y1 - y0, 0.13), Vector3(X - 0.20, (y0 + y1) * 0.5, z), 0.012)
	rbx("body", Vector3(0.40, 0.17, z0 - z1 + 0.13), Vector3(X - 0.20, y1 + 0.03, (z0 + z1) * 0.5), 0.015); rbx("body", Vector3(0.40, 0.20, z0 - z1 + 0.13), Vector3(X - 0.20, y0 + 0.10, (z0 + z1) * 0.5), 0.015)
	rbx("body", Vector3(0.62, 0.22, 1.35), Vector3(1.22, y1 + 0.22, -0.55), 0.03)      # колпак с расширительным бачком
	turn("soot", Vector3(1.10, 3.68, -0.95), Vector3(1.10, 4.0, -0.95), [Vector2(0.075, 0.0), Vector2(0.075, 0.20), Vector2(0.11, 0.21), Vector2(0.11, 0.235), Vector2(0.0, 0.25)], 20)
	for b in 2:
		var za := (z0 - 0.07) if b == 0 else ((z0 + z1) * 0.5 - 0.07); var W := (z0 - z1) * 0.5 - 0.14; var S := sheet(Vector3(X + 0.012, y0 + 0.22, za), Vector3(0, 0, -1), Vector3.UP); var H := y1 - y0 - 0.28
		mesh_guard("galv", S, W, H, 0.058, 0.0030); for e: Array in [[Vector2(0, 0), Vector2(W, 0)], [Vector2(W, 0), Vector2(W, H)], [Vector2(W, H), Vector2(0, H)], [Vector2(0, H), Vector2(0, 0)]]: bar("body", S * Vector3(e[0].x, e[0].y, 0.004), S * Vector3(e[1].x, e[1].y, 0.004), 0.030, 0.034)
		if b == 1: bar("galv", S * Vector3(W * 0.5, 0, 0.012), S * Vector3(W * 0.5, H, 0.012), 0.022, 0.030)
		for i in 10: var q := Vector2((i % 5) * W / 4.0, 0.0 if i < 5 else H); cyl("steel", S * Vector3(q.x, q.y, 0.012), S * Vector3(q.x, q.y, 0.034), 0.012, 6)
		bx("core", Vector3(0.10, H, W), Vector3(X - 0.16, y0 + 0.22 + H * 0.5, za - W * 0.5))      # соты: пластины и трубки
		for i in int(H / 0.030): bar("core", Vector3(X - 0.105, y0 + 0.235 + i * 0.030, za), Vector3(X - 0.105, y0 + 0.235 + i * 0.030, za - W), 0.022, 0.004)
		for i in int(W / 0.075) + 1: bar("steel", Vector3(X - 0.100, y0 + 0.22, za - i * 0.075), Vector3(X - 0.100, y0 + 0.22 + H, za - i * 0.075), 0.018, 0.012)
		if b == 0: for y: float in [1.0, 1.55]: bar("steel", Vector3(X - 0.08, y0 + y, za), Vector3(X - 0.08, y0 + y, za - W), 0.03, 0.05)
	# кожух вентилятора и вентилятор
	var zc := (z0 + z1) * 0.5; var yc := (y0 + y1) * 0.5
	for i in 24: var a := TAU * i / 24.0; var b := TAU * (i + 1) / 24.0; _quad("dark", _sq(a, 1.20, zc, yc, 1.15, 0.90), _sq(b, 1.20, zc, yc, 1.15, 0.90), Vector3(0.93, yc + sin(b) * 0.72, zc + cos(b) * 0.72), Vector3(0.93, yc + sin(a) * 0.72, zc + cos(a) * 0.72))
	turn("dark", Vector3(0.93, yc, zc), Vector3(0.80, yc, zc), [Vector2(0.72, 0.0), Vector2(0.74, 0.02), Vector2(0.74, 0.16), Vector2(0.71, 0.16), Vector2(0.71, 0.0)], 32); cyl("black", Vector3(0.80, yc, zc), Vector3(0.95, yc, zc), 0.15, 20)
	for i in 8: bx("black", Vector3(0.012, 0.17, 0.52), Vector3(0.88, yc, zc) + Vector3(0, sin(TAU * i / 8.0), cos(TAU * i / 8.0)) * 0.42, Vector3(-TAU * i / 8.0, 0, 0.45))
	for r: float in [0.25, 0.42, 0.60, 0.72]: tb("galv", _ring(Transform3D(Basis(Vector3.BACK, Vector3.UP, Vector3.LEFT), Vector3(0.775, yc, zc)), r), 0.004, 5, false)
	for q: Array in [[Vector3(1.15, 3.25, 0.92), Vector3(0.95, 3.25, 1.12), Vector3(0.80, 2.45, 1.10), Vector3(0.40, 2.30, 0.55)], [Vector3(1.15, 1.72, 0.92), Vector3(0.95, 1.72, 1.10), Vector3(0.62, 1.75, 0.85)]]: tb("galv", bend(q, 0.22, 8), 0.055, 14)

func _ring(X: Transform3D, r: float, a0 := 0.0, a1 := 360.0, n := 32) -> Array:      # дуга в плоскости листа X, градусы
	var R := []
	for i in n + 1: var a := deg_to_rad(lerpf(a0, a1, float(i) / n)); R.append(X * Vector3(cos(a) * r, sin(a) * r, 0))
	return R
func _sq(a: float, x: float, zc: float, yc: float, w: float, h: float) -> Vector3:      # точка на прямоугольнике по углу
	var c := cos(a); var s := sin(a); var t := minf(w / maxf(absf(c), 1e-4), h / maxf(absf(s), 1e-4)); return Vector3(x, yc + s * t, zc + c * t)
func _quad(m: String, a: Vector3, b: Vector3, c: Vector3, d: Vector3) -> void:
	var n := (c - a).cross(d - b).normalized(); var V := PackedVector3Array([a, b, c, d, a, b, c, d]); var N := PackedVector3Array([n, n, n, n, -n, -n, -n, -n]); var U := PackedVector2Array(); U.resize(8); _put(m, V, N, U, PackedInt32Array([0, 2, 1, 0, 3, 2, 4, 5, 6, 4, 6, 7]), Transform3D.IDENTITY)

# ---------- дизель, компрессор, выхлоп ----------
func _engine() -> void:
	for x: float in [-0.34, 0.34]: rbx("dark", Vector3(0.10, 0.20, 4.10), Vector3(x, 1.54, -0.75), 0.01)      # подрамник силового блока
	rbx("body", Vector3(0.52, 0.62, 1.50), Vector3(0, 1.98, -0.72), 0.04); rbx("black", Vector3(0.40, 0.22, 1.30), Vector3(0, 1.62, -0.72), 0.03)
	for sd: float in [-1.0, 1.0]:
		var A := Transform3D(Basis(Vector3.BACK, -sd * 0.52), Vector3(sd * 0.27, 2.36, -0.72)); var F0 := F; F = A
		rbx("body", Vector3(0.34, 0.30, 1.42), Vector3.ZERO, 0.03)
		for i in 6: rbx("body", Vector3(0.24, 0.13, 0.205), Vector3(0, 0.20, -0.60 + i * 0.24), 0.03); for e: float in [-0.08, 0.08]: cyl("steel", Vector3(e, 0.26, -0.60 + i * 0.24), Vector3(e, 0.285, -0.60 + i * 0.24), 0.012, 6)
		tb("soot", [Vector3(sd * 0.23, 0.02, -0.66), Vector3(sd * 0.23, 0.02, 0.66)], 0.050, 12); for i in 6: tb("soot", [Vector3(sd * 0.15, 0.02, -0.60 + i * 0.24), Vector3(sd * 0.23, 0.02, -0.60 + i * 0.24)], 0.034, 10)
		F = F0
		turn("black", Vector3(sd * 0.36, 2.50, -1.62), Vector3(sd * 0.36, 2.50, -1.10), [Vector2(0.05, 0.0), Vector2(0.115, 0.01), Vector2(0.14, 0.07), Vector2(0.10, 0.13), Vector2(0.075, 0.16), Vector2(0.075, 0.20), Vector2(0.12, 0.24), Vector2(0.13, 0.30), Vector2(0.07, 0.36), Vector2(0.0, 0.36)], 24)      # турбокомпрессор
	turn("black", Vector3(0, 1.80, 0.06), Vector3(0, 1.80, 0.30), [Vector2(0.0, 0.0), Vector2(0.17, 0.0), Vector2(0.17, 0.02), Vector2(0.15, 0.03), Vector2(0.15, 0.07), Vector2(0.17, 0.08), Vector2(0.17, 0.10), Vector2(0.0, 0.10)], 28); cyl("steel", Vector3(-0.28, 2.02, -0.02), Vector3(-0.28, 2.02, 0.26), 0.085, 18); cyl("black", Vector3(0.24, 2.10, 0.02), Vector3(0.24, 2.10, 0.12), 0.09, 18)
	for i in 3: cyl("white", Vector3(-0.36, 1.66, -1.05 + i * 0.17), Vector3(-0.36, 1.92, -1.05 + i * 0.17), 0.058, 18)      # фильтры масла и топлива
	# винтовой компрессор за двигателем
	turn("galv", Vector3(0, 1.98, -1.50), Vector3(0, 1.98, -2.60), [Vector2(0.0, 0.0), Vector2(0.36, 0.0), Vector2(0.36, 0.05), Vector2(0.31, 0.06), Vector2(0.31, 0.24), Vector2(0.37, 0.25), Vector2(0.37, 0.30), Vector2(0.33, 0.31), Vector2(0.33, 0.78), Vector2(0.36, 0.79), Vector2(0.36, 0.83), Vector2(0.24, 0.88), Vector2(0.20, 1.02), Vector2(0.0, 1.03)], 28); bolts(Vector3(0, 1.98, -1.79), Vector3(0, 0, 1), 0.345, 14)
	turn("steel", Vector3(0.10, 2.30, -2.05), Vector3(0.10, 2.62, -2.05), [Vector2(0.15, 0.0), Vector2(0.15, 0.16), Vector2(0.20, 0.17), Vector2(0.20, 0.21), Vector2(0.0, 0.22)], 24); tb("galv", bend([Vector3(-0.12, 2.0, -2.45), Vector3(-0.50, 2.05, -2.62), Vector3(-0.95, 2.55, -2.70), Vector3(-1.10, 2.80, -2.86)], 0.2), 0.060, 14)
	# глушитель вдоль борта, выхлоп вверх
	turn("soot", Vector3(-0.78, 2.56, -0.10), Vector3(-0.78, 2.56, -1.78), [Vector2(0.0, 0.0), Vector2(0.10, 0.01), Vector2(0.175, 0.06), Vector2(0.185, 0.12), Vector2(0.185, 1.55), Vector2(0.175, 1.62), Vector2(0.10, 1.67), Vector2(0.0, 1.68)], 28); for z: float in [-0.45, -1.42]: bar("dark", Vector3(-0.78, 1.44, z), Vector3(-0.78, 2.40, z), 0.05, 0.10); turn("steel", Vector3(-0.78, 2.56, z + 0.03), Vector3(-0.78, 2.56, z - 0.03), [Vector2(0.186, 0.0), Vector2(0.194, 0.0), Vector2(0.194, 0.05), Vector2(0.186, 0.05)], 28)
	tb("soot", bend([Vector3(-0.78, 2.56, -1.74), Vector3(-0.78, 2.56, -2.10), Vector3(-0.78, 2.94, -2.16)], 0.14, 8), 0.072, 16); tb("soot", bend([Vector3(-0.36, 2.52, -1.10), Vector3(-0.58, 2.60, -0.35), Vector3(-0.78, 2.56, -0.12)], 0.2), 0.062, 14)
	# воздушные фильтры, шкаф управления и гидробак у заднего края
	for z: float in [0.35, 0.82]: turn("body", Vector3(-0.55, 2.28, z - 0.16), Vector3(-0.55, 2.28, z + 0.20), [Vector2(0.0, 0.0), Vector2(0.17, 0.0), Vector2(0.175, 0.03), Vector2(0.175, 0.30), Vector2(0.165, 0.33), Vector2(0.06, 0.36), Vector2(0.0, 0.36)], 24)
	rbx("body", Vector3(0.62, 1.12, 0.62), Vector3(1.20, 2.00, -2.32), 0.02); for i in 9: bx("dark", Vector3(0.008, 0.016, 0.34), Vector3(1.515, 1.62 + i * 0.045, -2.32)); bx("black", Vector3(0.012, 0.10, 0.03), Vector3(1.516, 2.20, -2.10))
	rbx("body", Vector3(0.70, 0.95, 0.52), Vector3(1.14, 1.93, 1.35), 0.03); turn("steel", Vector3(1.14, 2.40, 1.35), Vector3(1.14, 2.52, 1.35), [Vector2(0.06, 0.0), Vector2(0.06, 0.05), Vector2(0.075, 0.05), Vector2(0.075, 0.09), Vector2(0.0, 0.10)], 18); cyl("lens", Vector3(1.492, 1.80, 1.22), Vector3(1.497, 1.80, 1.22), 0.035, 16); cyl("lens", Vector3(1.492, 2.18, 1.22), Vector3(1.497, 2.18, 1.22), 0.035, 16)
	var r := RandomNumberGenerator.new(); r.seed = 7
	for i in 14:      # рукава по палубе
		var a := Vector3(r.randf_range(0.80, 1.35), 1.50 + 0.03 * (i % 4), r.randf_range(1.0, 1.6)); var b := Vector3(r.randf_range(-0.45, 0.45), r.randf_range(1.55, 1.9), r.randf_range(0.3, 1.9)); tb("hose", bend([a, (a + b) * 0.5 + Vector3(0.1, -0.05, r.randf_range(-0.2, 0.2)), b], 0.3), 0.014 + 0.007 * (i % 3), 7)
	for i in 6: tb("hose", bend([Vector3(0.70 + i * 0.05, 1.47, 1.5), Vector3(0.70 + i * 0.05, 1.47, -0.4), Vector3(0.62 + i * 0.05, 1.50, -2.2), Vector3(0.95, 1.70 + i * 0.05, -2.3)], 0.2), 0.015, 6)

# ---------- пылеуловитель ----------
func _dust() -> void:
	var c := Vector3(-1.26, 0, 1.585); rbx("body", Vector3(0.70, 1.30, 1.94), Vector3(c.x, 2.12, c.z), 0.02); rbx("body", Vector3(0.74, 0.42, 1.98), Vector3(c.x, 3.02, c.z), 0.02); bar("dark", Vector3(c.x - 0.375, 2.79, c.z - 0.99), Vector3(c.x - 0.375, 2.79, c.z + 0.99), 0.02, 0.04); bar("dark", Vector3(c.x + 0.375, 2.79, c.z - 0.99), Vector3(c.x + 0.375, 2.79, c.z + 0.99), 0.02, 0.04)
	for i in 8: for sd: float in [-1.0, 1.0]: cyl("steel", Vector3(c.x + sd * 0.372, 2.86, c.z - 0.88 + i * 0.25), Vector3(c.x + sd * 0.390, 2.86, c.z - 0.88 + i * 0.25), 0.012, 6)
	turn("dark", Vector3(c.x, 3.23, c.z), Vector3(c.x, 3.62, c.z), [Vector2(0.24, 0.0), Vector2(0.24, 0.07), Vector2(0.36, 0.08), Vector2(0.36, 0.30), Vector2(0.24, 0.31), Vector2(0.22, 0.24), Vector2(0.0, 0.24)], 32); rbx("dark", Vector3(0.34, 0.21, 0.42), Vector3(c.x - 0.30, 3.42, c.z + 0.30), 0.02); cyl("body", Vector3(c.x, 3.46, c.z), Vector3(c.x, 3.70, c.z), 0.11, 20)
	for z: float in [1.02, 1.86]: rbx("body", Vector3(0.10, 0.62, 0.62), Vector3(c.x - 0.38, 2.12, z + 0.05), 0.02); cyl("black", Vector3(c.x - 0.43, 2.12, z + 0.05), Vector3(c.x - 0.46, 2.12, z + 0.05), 0.022, 12)
	for i in 6: cyl("steel", Vector3(c.x + 0.36, 2.60, c.z - 0.80 + i * 0.31), Vector3(c.x + 0.45, 2.60, c.z - 0.80 + i * 0.31), 0.030, 14)      # импульсные клапаны продувки
	tb("galv", [Vector3(c.x + 0.47, 2.60, c.z - 0.90), Vector3(c.x + 0.47, 2.60, c.z + 0.90)], 0.055, 14)
	for z: float in [1.10, 2.05]: _hopper(Vector3(c.x - 0.10, 1.44, z)); tb("rubber", [Vector3(c.x - 0.10, 1.06, z), Vector3(c.x - 0.10, 0.62, z)], 0.115, 16)
	tb("hose", bend([Vector3(-0.98, 2.05, 2.56), Vector3(-0.92, 2.02, 2.95), Vector3(-0.90, 1.10, 3.05), Vector3(-0.72, 0.98, 3.25)], 0.30, 9), 0.125, 18)      # рукав отсоса от устья
	for i in 22: var u := i / 21.0; var p := Vector3(-0.91, lerpf(1.90, 1.20, u), 3.02); turn("black", p, p + Vector3.DOWN, [Vector2(0.125, 0.0), Vector2(0.133, 0.008), Vector2(0.125, 0.016)], 18)
func _hopper(p: Vector3) -> void:
	var A := [Vector3(-0.28, 0, -0.40), Vector3(0.28, 0, -0.40), Vector3(0.28, 0, 0.40), Vector3(-0.28, 0, 0.40)]; for i in 4: var a: Vector3 = A[i]; var b: Vector3 = A[(i + 1) % 4]; _quad("dark", p + a, p + b, p + b * 0.36 + Vector3(0, -0.40, 0), p + a * 0.36 + Vector3(0, -0.40, 0))

# ---------- ресивер-маслоотделитель ----------
func _tank() -> void:
	var c := Vector3(-1.24, 1.50, -2.92); turn("body", c, c + Vector3.UP, [Vector2(0.20, -0.06), Vector2(0.28, 0.0), Vector2(0.31, 0.06), Vector2(0.31, 1.05), Vector2(0.35, 1.06), Vector2(0.35, 1.13), Vector2(0.31, 1.135), Vector2(0.24, 1.20), Vector2(0.0, 1.235)], 36); bolts(c + Vector3(0, 1.13, 0), Vector3.UP, 0.33, 14, 0.016, 0.03)
	for i in 4: var a := TAU * (i + 0.5) / 4.0; bar("dark", c + Vector3(cos(a) * 0.29, -0.06, sin(a) * 0.29), c + Vector3(cos(a) * 0.29, 0.10, sin(a) * 0.29), 0.05, 0.05)
	tb("galv", bend([c + Vector3(0, 1.22, 0), c + Vector3(0, 1.40, 0), c + Vector3(0.05, 1.40, 0.42), c + Vector3(0.10, 0.9, 0.55)], 0.12, 8), 0.048, 14); turn("steel", c + Vector3(-0.14, 1.20, -0.10), c + Vector3(-0.14, 1.42, -0.10), [Vector2(0.03, 0.0), Vector2(0.03, 0.08), Vector2(0.045, 0.08), Vector2(0.045, 0.16), Vector2(0.02, 0.20), Vector2(0.0, 0.20)], 14)
	gauge(sheet(c + Vector3(-0.10, 0.80, -0.315), Vector3(-1, 0, 0), Vector3.UP), Vector2.ZERO, 0.045, 0.7); bx("white", Vector3(0.004, 0.22, 0.16), c + Vector3(-0.312, 0.55, 0.0))

# ---------- площадки, перила, трапы ----------
func _decks() -> void:
	var Y := 1.40; var P := PackedVector2Array([Vector2(4.99, 2.66), Vector2(4.99, 3.42), Vector2(2.32, 3.42), Vector2(1.67, 2.77), Vector2(1.67, 1.64), Vector2(2.95, 1.64), Vector2(2.95, 2.66)])
	pan("dark", sheet(Vector3(0, Y, 0), Vector3.BACK, Vector3.RIGHT), P, [], 0.03); for i in P.size(): var a := P[i]; var b := P[(i + 1) % P.size()]; if i != 6 and i != 5: bar("dark", Vector3(a.y, Y - 0.09, a.x), Vector3(b.y, Y - 0.09, b.x), 0.03, 0.18)
	for i in 5: var z := 4.80 - i * 0.62; pan("dark", sheet(Vector3(0, 0, z), Vector3.RIGHT, Vector3.UP), PackedVector2Array([Vector2(2.40, 1.05), Vector2(2.70, 1.05), Vector2(3.40, 1.28), Vector2(3.40, 1.37), Vector2(2.40, 1.37)]), [], 0.014)
	for q in 3: var z := 4.45 - q * 0.72; pan("galv", sheet(Vector3(3.405, 0, 0), Vector3(0, 0, -1), Vector3(-0.35, 1.0, 0)), PackedVector2Array([Vector2(-z, 0.92), Vector2(-z + 0.56, 0.92), Vector2(-z + 0.50, 1.22), Vector2(-z + 0.06, 1.22)]), [], 0.006)
	hoop(Vector3(3.38, Y, 4.20), Vector3(3.38, Y, 2.98), 1.02); hoop(Vector3(3.38, Y, 2.88), Vector3(3.38, Y, 2.36), 1.02); hoop(Vector3(3.33, Y, 2.26), Vector3(2.80, Y, 1.73), 1.02); hoop(Vector3(2.72, Y, 4.95), Vector3(3.36, Y, 4.95), 1.02)
	_ladder(Vector3(3.43, Y, 4.56), Vector3(1, 0, 0), 0.48, 1.0)
	P = PackedVector2Array([Vector2(-3.31, -1.65), Vector2(-3.31, 1.636), Vector2(-4.47, 0.98), Vector2(-4.47, -0.98)]); pan("dark", sheet(Vector3(0, Y, 0), Vector3.BACK, Vector3.RIGHT), P, [], 0.03); for i in range(1, 4): var a := P[i]; var b := P[(i + 1) % 4]; bar("dark", Vector3(a.y, Y - 0.07, a.x), Vector3(b.y, Y - 0.07, b.x), 0.03, 0.14)
	hoop(Vector3(1.55, Y, -3.42), Vector3(1.02, Y, -4.36), 1.02); hoop(Vector3(-1.55, Y, -3.42), Vector3(-1.02, Y, -4.36), 1.02); hoop(Vector3(0.94, Y, -4.43), Vector3(-0.30, Y, -4.43), 1.02); _ladder(Vector3(-0.66, Y, -4.48), Vector3(0, 0, -1), 0.46, 1.0)
	for z: float in [-0.35, -2.35]: hoop(Vector3(-1.60, 1.44, z + 0.75), Vector3(-1.60, 1.44, z - 0.45), 1.02)
func _ladder(p: Vector3, n: Vector3, w: float, h: float) -> void:
	var u := Vector3.UP.cross(n).normalized() * w * 0.5
	for sd: float in [-1.0, 1.0]: var o := p + u * sd; tb("body", bend([o - n * 0.02 + Vector3(0, 0.95, 0), o + n * 0.16 + Vector3(0, 0.95, 0), o + n * 0.12 - Vector3(0, h, 0)], 0.10), 0.021, 10); tb("body", [o - n * 0.02, o + n * 0.14], 0.018, 8); tb("body", [o - n * 0.02 + Vector3(0, 0.95, 0), o - n * 0.02], 0.021, 10)
	for i in 4: var y := -0.08 - i * (h - 0.12) / 3.0; bar("galv", p + n * 0.13 - u + Vector3(0, y, 0), p + n * 0.13 + u + Vector3(0, y, 0), 0.10, 0.03)

# ---------- кабина ----------
const CX0 := 1.01
const CX1 := 2.65
const FLOOR := 1.37
func _fz(sd: float, P: Array) -> PackedVector2Array:      # контур в осях (z, y) → в осях листа борта
	var o := PackedVector2Array()
	for p: Vector2 in P: o.append(Vector2(-sd * p.x, p.y))
	return o
func _cab() -> void:
	var W := [Vector2(3.02, 1.36), Vector2(4.94, 1.36), Vector2(4.94, 2.20), Vector2(5.235, 3.55), Vector2(3.02, 3.55)]; var dw := rrect(4.30, 2.32, 4.82, 3.41, 0.07); var sw := rpoly([Vector2(4.13, 2.44), Vector2(3.11, 2.62), Vector2(3.11, 3.45), Vector2(4.13, 3.45)], 0.07); var dr := rrect(4.215, 1.42, 4.905, 3.50, 0.05)
	for sd: float in [-1.0, 1.0]:
		var x := CX1 if sd > 0.0 else CX0; var X := sheet(Vector3(x, 0, 0), Vector3(0, 0, -sd), Vector3.UP)
		pan("body", X, _fz(sd, W), [_fz(sd, Array(dw)), _fz(sd, Array(sw))], 0.045, "liner"); var D := X.translated_local(Vector3(0, 0, 0.030)); pan("body", D, _fz(sd, Array(dr)), [_fz(sd, Array(dw))], 0.029); pane(D, _fz(sd, Array(dw))); pane(X, _fz(sd, Array(sw)))
		for y: float in [1.62, 2.55, 3.32]: cyl("dark", Vector3(x + sd * 0.035, y - 0.05, 4.915), Vector3(x + sd * 0.035, y + 0.05, 4.915), 0.016, 12)
		for y: float in [2.08, 1.52]: turn("black", Vector3(x + sd * 0.030, y, 4.285), Vector3(x + sd, y, 4.285), [Vector2(0.052, 0.0), Vector2(0.052, 0.006), Vector2(0.044, 0.012), Vector2(0.0, 0.010)], 20)
		bx("black", Vector3(0.020, 0.030, 0.10), Vector3(x + sd * 0.045, 2.08, 4.30)); tb("body", bend([Vector3(x + sd * 0.02, 3.20, 4.17), Vector3(x + sd * 0.09, 3.20, 4.17), Vector3(x + sd * 0.09, 1.75, 4.17), Vector3(x + sd * 0.02, 1.75, 4.17)], 0.05), 0.013, 8)
		tb("body", [Vector3(x - sd * 0.012, 1.36, 4.928), Vector3(x - sd * 0.012, 2.20, 4.928), Vector3(x - sd * 0.012, 3.55, 5.222)], 0.028, 12); tb("body", [Vector3(x - sd * 0.012, 1.36, 3.032), Vector3(x - sd * 0.012, 3.55, 3.032)], 0.028, 12)
	pan("body", sheet(Vector3(0, 0, 4.94), Vector3.RIGHT, Vector3.UP), PackedVector2Array([Vector2(CX0, 1.36), Vector2(CX1, 1.36), Vector2(CX1, 2.20), Vector2(CX0, 2.20)]), [], 0.045, "liner")
	var L := sheet(Vector3(0, 2.20, 4.94), Vector3.RIGHT, Vector3(0, 1.35, 0.295)); var ws := rrect(1.10, 0.05, 2.56, 1.29, 0.06); pan("body", L, PackedVector2Array([Vector2(CX0, 0), Vector2(CX1, 0), Vector2(CX1, 1.382), Vector2(CX0, 1.382)]), [ws], 0.045, "liner"); pane(L, ws)
	var B := sheet(Vector3(0, 0, 3.02), Vector3.LEFT, Vector3.UP); var bw := rrect(-2.35, 2.55, -1.55, 3.35, 0.06); pan("body", B, PackedVector2Array([Vector2(-CX1, 1.36), Vector2(-CX0, 1.36), Vector2(-CX0, 3.55), Vector2(-CX1, 3.55)]), [bw], 0.045, "liner"); pane(B, bw)
	rbx("body", Vector3(1.72, 0.075, 2.30), Vector3(1.83, 3.585, 4.135), 0.02); for sd: float in [-1.0, 1.0]: bar("body", Vector3(1.83 + sd * 0.85, 3.53, 5.27), Vector3(1.83 + sd * 0.85, 3.53, 3.0), 0.02, 0.05)
	rbx("dark", Vector3(1.66, 0.40, 1.98), Vector3(1.83, 1.165, 3.975), 0.02); bx("mat", Vector3(1.58, 0.012, 1.86), Vector3(1.83, FLOOR, 3.98))
	# стеклоочиститель, фары, маяк, антенны, кондиционер
	var q := func(a: float, b: float, c: float) -> Vector3: return L * Vector3(a, b, c)
	tb("black", [q.call(1.78, 1.33, 0.03), q.call(1.72, 0.62, 0.035)], 0.009, 8); bar("rubber", q.call(1.60, 0.98, 0.022), q.call(1.86, 0.28, 0.022), 0.012, 0.018); bx("black", Vector3(0.14, 0.07, 0.05), q.call(1.78, 1.35, 0.03))
	tb("body", [Vector3(1.10, 3.60, 5.12), Vector3(1.10, 3.86, 5.12)], 0.018, 8); lamp(Vector3(1.10, 3.80, 5.20), Vector3(-0.15, -0.35, 1.0)); lamp(Vector3(1.26, 3.76, 5.22), Vector3(0.12, -0.28, 1.0)); lamp(Vector3(1.00, 3.78, 5.04), Vector3(-1.0, -0.45, 0.10)); lamp(Vector3(2.50, 3.76, 5.20), Vector3(0.15, -0.30, 1.0)); lamp(Vector3(2.70, 3.70, 3.25), Vector3(1.0, -0.55, 0.0))
	turn("amber", Vector3(2.35, 3.625, 3.35), Vector3(2.35, 3.80, 3.35), [Vector2(0.065, 0.0), Vector2(0.062, 0.05), Vector2(0.052, 0.10), Vector2(0.0, 0.115)], 20); for z: float in [3.15, 3.62]: tb("black", [Vector3(1.12, 3.62, z), Vector3(1.12, 4.05 + z * 0.02, z)], 0.006, 6)
	rbx("body", Vector3(0.92, 0.70, 0.24), Vector3(2.12, 1.95, 2.89), 0.02); for i in 11: bx("dark", Vector3(0.70, 0.012, 0.012), Vector3(2.12, 1.72 + i * 0.042, 2.766), Vector3(0.6, 0, 0))

func _cabin() -> void:
	var c := Vector3(1.83, 0, 0)
	bx("liner2", Vector3(1.54, 0.006, 2.02), Vector3(c.x, 3.542, 4.08)); rbx("white", Vector3(0.34, 0.03, 0.16), Vector3(c.x, 3.528, 3.75), 0.012); for x: float in [1.35, 2.31]: turn("black", Vector3(x, 3.542, 4.62), Vector3(x, 3.50, 4.62), [Vector2(0.055, 0.0), Vector2(0.055, 0.018), Vector2(0.038, 0.026), Vector2(0.030, 0.012), Vector2(0.0, 0.012)], 20)
	# пульт под лобовым стеклом: стол, панель приборов во всю ширину
	rbx("liner2", Vector3(1.52, 0.62, 0.22), Vector3(c.x, 1.70, 4.775), 0.02); var T := sheet(Vector3(2.58, 2.02, 4.44), Vector3.LEFT, Vector3(0, 0.12, 0.42)); pan("liner", T, PackedVector2Array([Vector2(0, 0), Vector2(1.50, 0), Vector2(1.50, 0.40), Vector2(0, 0.40)]), [], 0.05); for x: float in [1.12, 2.54]: rbx("liner2", Vector3(0.07, 0.64, 0.40), Vector3(x, 1.69, 4.66), 0.015)
	var G_ := sheet(Vector3(2.58, 2.13, 4.835), Vector3.LEFT, Vector3(0, 1.0, 0.16)); pan("black", G_, rrect(0, 0, 1.50, 0.215, 0.015), [], 0.05)
	for i in 3: gauge(G_, Vector2(0.13 + i * 0.165, 0.112), 0.066, [0.62, 0.35, 0.48][i])
	for i in 6: gauge(G_, Vector2(0.60 + i * 0.085, 0.150), 0.034, [0.5, 0.72, 0.42, 0.55, 0.3, 0.66][i]); button(G_, Vector2(0.60 + i * 0.085, 0.070), ["green", "green", "amber", "red", "green", "amber"][i], 0.007); switch_(G_, Vector2(0.60 + i * 0.085, 0.036), i % 2 == 0)
	for i in 8: switch_(G_, Vector2(1.17 + (i % 4) * 0.05, 0.150 - (i / 4) * 0.075), i % 3 == 0)
	button(G_, Vector2(1.425, 0.110), "red", 0.022)      # аварийный стоп
	for i in 2: stick(T * Vector3(0.52 + i * 0.13, 0.17, 0), Vector3(-0.10, 0, 0), 0.20, false)      # ход левой и правой гусеницы
	for i in 4: stick(T * Vector3(1.02 + i * 0.085, 0.20, 0), Vector3(-0.10, 0, 0), 0.105, false)      # опоры и мачта
	for i in 10: switch_(T, Vector2(0.10 + (i % 5) * 0.06, 0.26 - (i / 5) * 0.09), i % 4 == 0)
	# боковой пульт бурения со стороны мачты: подача, вращение, продувка, кассета штанг
	rbx("liner2", Vector3(0.34, 0.60, 1.02), Vector3(1.255, 1.68, 3.92), 0.02); var K := sheet(Vector3(1.43, 1.985, 4.42), Vector3(0, 0, -1), Vector3(-1.0, 0.10, 0)); pan("liner", K, rrect(0, 0, 1.0, 0.36, 0.02), [], 0.04)
	for q: Array in [[0.20, 0.10], [0.42, 0.10], [0.64, 0.10]]: stick(K * Vector3(q[0], q[1], 0), Vector3(0, 0, -0.08), 0.175)
	for i in 14: switch_(K, Vector2(0.12 + (i % 7) * 0.065, 0.29 - (i / 7) * 0.075), i % 3 == 1)
	for i in 3: turn("black", K * Vector3(0.72 + i * 0.09, 0.26, 0), K * Vector3(0.72 + i * 0.09, 0.26, 1.0), [Vector2(0.021, 0.0), Vector2(0.019, 0.016), Vector2(0.0, 0.018)], 16)
	# экран RCS на кронштейне и экран камер
	for q: Array in [[Vector3(1.24, 2.46, 4.55), Vector3(0.62, -0.10, -0.78), 0.33, 0.25], [Vector3(2.44, 2.50, 4.72), Vector3(-0.45, -0.12, -0.88), 0.24, 0.17]]:
		var n: Vector3 = (q[1] as Vector3).normalized(); var u := Vector3.UP.cross(n).normalized(); var S := sheet(q[0], u, n.cross(u)); var w: float = q[2]; var h: float = q[3]; pan("black", S, rrect(-w * 0.5, -h * 0.5, w * 0.5, h * 0.5, 0.015), [], 0.045); pan("screen", S.translated_local(Vector3(0, 0, 0.002)), rrect(-w * 0.44, -h * 0.40, w * 0.44, h * 0.40, 0.004), [], 0.001); tb("black", [S * Vector3(0, 0, -0.04), S * Vector3(0, -h * 0.75, -0.09), (S * Vector3(0, -h * 0.75, -0.09)) + Vector3(0, -0.16, 0)], 0.014, 8)
		if w > 0.3:
			for i in 3: var o := S * Vector3(-0.095 + i * 0.095, 0.045, 0.004); tb("white", _ring(Transform3D(S.basis, o), 0.036, 225.0, -45.0, 20), 0.0016, 4, false); bar("red", o, o + S.basis * Vector3(cos(1.0 + i), sin(1.0 + i), 0) * 0.030, 0.002, 0.001)
			for i in 5: bx("green" if i % 2 == 0 else "amber", Vector3(0.036, 0.018, 0.001), S * Vector3(-0.104 + i * 0.052, -0.055, 0.004), S.basis.get_euler())
	seat(Vector3(1.95, FLOOR, 3.66), -0.35)
	# огнетушитель, радиостанция, аптечка, солнцезащитная штора
	turn("red", Vector3(2.50, FLOOR + 0.02, 3.18), Vector3(2.50, FLOOR + 0.6, 3.18), [Vector2(0.0, 0.0), Vector2(0.060, 0.0), Vector2(0.066, 0.02), Vector2(0.066, 0.34), Vector2(0.050, 0.39), Vector2(0.020, 0.42), Vector2(0.020, 0.45), Vector2(0.0, 0.45)], 20); bx("black", Vector3(0.03, 0.04, 0.11), Vector3(2.50, FLOOR + 0.49, 3.20)); tb("hose", bend([Vector3(2.50, FLOOR + 0.46, 3.23), Vector3(2.46, FLOOR + 0.40, 3.29), Vector3(2.44, FLOOR + 0.12, 3.27)], 0.05), 0.010, 8)
	rbx("black", Vector3(0.19, 0.055, 0.17), Vector3(2.28, 3.50, 4.90), 0.008); bx("screen", Vector3(0.06, 0.018, 0.002), Vector3(2.26, 3.50, 4.814)); var H := []
	for i in 60: H.append(Vector3(2.38 + 0.012 * cos(i * 1.3), 3.45 - i * 0.0045, 4.84 + 0.012 * sin(i * 1.3)))
	tb("hose", H, 0.0025, 5); rbx("black", Vector3(0.055, 0.085, 0.035), Vector3(2.38, 3.16, 4.84), 0.010)
	rbx("white", Vector3(0.26, 0.18, 0.09), Vector3(1.20, 2.25, 3.10), 0.012); bx("red", Vector3(0.07, 0.02, 0.004), Vector3(1.20, 2.25, 3.148)); bx("red", Vector3(0.02, 0.07, 0.004), Vector3(1.20, 2.25, 3.148)); cyl("black", Vector3(1.14, 3.38, 5.06), Vector3(2.52, 3.38, 5.06), 0.022, 12)
	tb("body", bend([Vector3(2.58, 2.05, 4.20), Vector3(2.50, 2.05, 4.20), Vector3(2.50, 2.75, 4.20), Vector3(2.58, 2.75, 4.20)], 0.05), 0.012, 8)
	var e := Marker3D.new(); e.name = "Eye"; e.position = Vector3(1.95, FLOOR + 1.24, 3.70); e.rotation.y = PI - 0.35; rig.add_child(e); rig.eye = e

# ---------- опоры ----------
func _jacks() -> void:
	for q: Array in [[Vector3(-1.55, 0, 2.83), 2.86, -0.12], [Vector3(1.40, 0, 2.83), 2.62, -0.12], [Vector3(0, 0, -3.37), 2.92, 0.12]]:
		var p: Vector3 = q[0]; var hi: float = q[1]; var kb := k; k = Kit.new(); F = Transform3D(Basis.IDENTITY, Vector3(p.x, 0, p.z))
		turn("dark", Vector3(0, 0.92, 0), Vector3(0, hi, 0), [Vector2(0.105, 0.0), Vector2(0.125, 0.0), Vector2(0.125, 0.10), Vector2(0.112, 0.11), Vector2(0.112, hi - 1.02), Vector2(0.15, hi - 1.01), Vector2(0.15, hi - 0.95), Vector2(0.09, hi - 0.94), Vector2(0.0, hi - 0.92)], 28); bolts(Vector3(0, hi - 0.03, 0), Vector3.UP, 0.132, 8); rbx("dark", Vector3(0.42, 0.34, 0.24), Vector3(-signf(p.x) * 0.18, 1.26, float(q[2])), 0.02); for i in 2: tb("hose", bend([Vector3(0.05 * (i * 2 - 1), hi - 0.10, 0.12), Vector3(0.05 * (i * 2 - 1), hi - 0.12, 0.20), Vector3(0.05 * (i * 2 - 1), 1.50, 0.18)], 0.08), 0.012, 6)
		k.build(rig); k = Kit.new(); F = Transform3D.IDENTITY; var j := Node3D.new(); j.name = "jack"; j.position = p; rig.add_child(j); rig.jacks.append(j)
		cyl("bright", Vector3(0, 0.60, 0), Vector3(0, 1.90, 0), 0.085, 24); turn("dark", Vector3(0, 0.47, 0), Vector3(0, 1.0, 0), [Vector2(0.0, 0.0), Vector2(0.33, 0.0), Vector2(0.33, 0.025), Vector2(0.18, 0.075), Vector2(0.13, 0.12), Vector2(0.13, 0.17), Vector2(0.09, 0.18)], 32)
		for i in 6: var a := TAU * i / 6.0; bar("dark", Vector3(cos(a) * 0.10, 0.545, sin(a) * 0.10), Vector3(cos(a) * 0.29, 0.505, sin(a) * 0.29), 0.012, 0.07)
		k.build(j); k = kb

# ---------- мачта ----------
func _mast() -> void:
	var kb := k; k = Kit.new(); F = Transform3D.IDENTITY; var mast := Node3D.new(); mast.name = "mast"; mast.position = PIV; rig.add_child(mast); rig.mast = mast; var x := 0.54; var za := 0.19; var zb := 1.02; var y0 := -1.78; var y1 := 10.40
	for sx: float in [-x, x]:
		for z: float in [za, zb]: rbx("dark", Vector3(0.12, y1 - y0, 0.12), Vector3(sx, (y0 + y1) * 0.5, z), 0.012)
		var n := 13; var h := (10.25 - (-1.65)) / n
		for i in n + 1: bar("dark", Vector3(sx, -1.65 + i * h, za), Vector3(sx, -1.65 + i * h, zb), 0.065, 0.065)
		for i in n: var a := -1.65 + i * h; var f := i % 2 == 0; bar("dark", Vector3(sx, a, za if f else zb), Vector3(sx, a + h, zb if f else za), 0.055, 0.055); if i in [1, 2, 3, 4]: bar("dark", Vector3(sx, a, zb if f else za), Vector3(sx, a + h, za if f else zb), 0.055, 0.055)
	for i in 14: var y := -1.65 + i * 0.915; bar("dark", Vector3(-x, y, za), Vector3(x, y, za), 0.065, 0.065); if i < 13: bar("dark", Vector3(-x if i % 2 == 0 else x, y, za), Vector3(x if i % 2 == 0 else -x, y + 0.915, za), 0.055, 0.055)
	for sx: float in [-1.0, 1.0]:
		rbx("dark", Vector3(0.06, 0.42, 0.34), Vector3(sx * 0.63, 0, 0.10), 0.03); rbx("dark", Vector3(0.05, 0.34, 0.30), Vector3(sx * 0.63, 1.59, 0.09), 0.03); cyl("steel", Vector3(sx * 0.60, 1.59, 0), Vector3(sx * 0.80, 1.59, 0), 0.040, 18)
		# цилиндры подачи, канаты и цепи
		cyl("dark", Vector3(sx * 0.29, -1.0, 0.50), Vector3(sx * 0.29, 4.30, 0.50), 0.078, 20); cyl("bright", Vector3(sx * 0.29, 4.30, 0.50), Vector3(sx * 0.29, 9.20, 0.50), 0.045, 16); turn("steel", Vector3(sx * 0.27, 9.95, 0.80), Vector3(sx * 0.33, 9.95, 0.80), [Vector2(0.0, 0.0), Vector2(0.19, 0.0), Vector2(0.17, 0.02), Vector2(0.17, 0.04), Vector2(0.19, 0.06), Vector2(0.0, 0.06)], 24); turn("steel", Vector3(sx * 0.27, -1.40, 0.80), Vector3(sx * 0.33, -1.40, 0.80), [Vector2(0.0, 0.0), Vector2(0.17, 0.0), Vector2(0.15, 0.02), Vector2(0.15, 0.04), Vector2(0.17, 0.06), Vector2(0.0, 0.06)], 24)
		for z: float in [0.63, 0.97]: tb("steel", [Vector3(sx * 0.30, -1.40, z), Vector3(sx * 0.30, 9.95, z)], 0.011, 6)
		for i in 60: bx("steel", Vector3(0.020 if i % 2 == 0 else 0.036, 0.075, 0.020), Vector3(sx * 0.36, 4.6 + i * 0.088, 0.97))
		bar("bright", Vector3(sx * 0.475, -1.6, zb + 0.066), Vector3(sx * 0.475, 10.2, zb + 0.066), 0.035, 0.012)      # направляющая каретки
	# кронблок, стрела лебёдки, фонарь
	rbx("dark", Vector3(1.24, 0.17, 1.02), Vector3(0, 10.40, 0.61), 0.02); for sx: float in [-0.30, 0.30]: rbx("dark", Vector3(0.05, 0.34, 0.40), Vector3(sx, 10.12, 0.80), 0.02)
	for sx: float in [-0.10, 0.10]: bar("dark", Vector3(-0.45 + sx, 10.46, 0.9), Vector3(-0.62 + sx, 10.86, 1.95), 0.07, 0.07); bar("dark", Vector3(-0.45 + sx, 9.85, 1.05), Vector3(-0.60 + sx, 10.72, 1.70), 0.05, 0.05)
	rbx("dark", Vector3(0.34, 0.16, 0.42), Vector3(-0.62, 10.88, 2.0), 0.02); turn("steel", Vector3(-0.65, 10.76, 2.08), Vector3(-0.59, 10.76, 2.08), [Vector2(0.0, 0.0), Vector2(0.11, 0.0), Vector2(0.095, 0.02), Vector2(0.095, 0.04), Vector2(0.11, 0.06), Vector2(0.0, 0.06)], 20); tb("steel", [Vector3(-0.62, 10.76, 2.19), Vector3(-0.62, -0.35, 2.19)], 0.006, 6); turn("steel", Vector3(-0.62, -0.60, 2.19), Vector3(-0.62, -0.33, 2.19), [Vector2(0.0, 0.0), Vector2(0.03, 0.02), Vector2(0.045, 0.10), Vector2(0.045, 0.18), Vector2(0.012, 0.25)], 14)
	tb("dark", [Vector3(0.50, 10.45, 0.25), Vector3(0.62, 10.72, 0.20)], 0.022, 8); lamp(Vector3(0.62, 10.80, 0.26), Vector3(0.1, -0.8, 0.6), 0.10); lamp(Vector3(0.66, 6.1, 1.0), Vector3(0.25, -1.0, 0.35), 0.08); lamp(Vector3(-0.66, 4.2, 1.0), Vector3(-0.2, -1.0, 0.35), 0.08)
	# щит с логотипом, рукава вдоль мачты
	pan("dark", sheet(Vector3(0.625, 0, 0), Vector3(0, 0, -1), Vector3.UP), rrect(-1.13, 8.42, -0.12, 9.02, 0.03), [], 0.012)
	for i in 7: var o := i * 0.034; tb("hose", bend([Vector3(0.40 - o, -1.55, 0.05), Vector3(0.44 - o, -0.6, 0.06), Vector3(0.44 - o, 3.6, 0.07), Vector3(0.44 - o, 4.35, 0.16), Vector3(0.40 - o * 0.8, 4.40, 0.42)], 0.16), 0.013 + 0.004 * (i % 3), 7); 
	for y: float in [0.2, 1.4, 2.6, 3.6]: rbx("steel", Vector3(0.30, 0.05, 0.06), Vector3(0.34, y, 0.07), 0.01)
	pan("dark", sheet(Vector3(0.50, 0, 0), Vector3(0, 0, -1), Vector3.UP), PackedVector2Array([Vector2(-0.72, 4.4), Vector2(-0.40, 4.4), Vector2(-0.30, 9.6), Vector2(-0.55, 9.6)]), [], 0.01)
	# стол: настил, кольцо устья, гидроключ, ударник на подставке
	var hole := PackedVector2Array(); for i in 28: hole.append(Vector2(HOLE, 0) + Vector2.from_angle(TAU * i / 28.0) * 0.20)
	pan("dark", sheet(Vector3(0, -1.78, 0), Vector3.BACK, Vector3.RIGHT), PackedVector2Array([Vector2(0.37, -0.76), Vector2(2.40, -0.76), Vector2(2.76, -0.50), Vector2(2.76, 0.50), Vector2(2.40, 0.76), Vector2(0.37, 0.76)]), [hole], 0.03)
	for q: Array in [[Vector2(0.37, -0.76), Vector2(2.40, -0.76)], [Vector2(2.40, -0.76), Vector2(2.76, -0.50)], [Vector2(2.76, -0.50), Vector2(2.76, 0.50)], [Vector2(2.76, 0.50), Vector2(2.40, 0.76)], [Vector2(2.40, 0.76), Vector2(0.37, 0.76)], [Vector2(0.37, 0.76), Vector2(0.37, -0.76)]]: bar("dark", Vector3(q[0].y, -1.935, q[0].x), Vector3(q[1].y, -1.935, q[1].x), 0.035, 0.31)
	turn("steel", Vector3(0, -1.78, HOLE), Vector3(0, -1.6, HOLE), [Vector2(0.13, 0.0), Vector2(0.26, 0.0), Vector2(0.26, 0.05), Vector2(0.17, 0.07), Vector2(0.17, 0.13), Vector2(0.13, 0.13), Vector2(0.13, 0.0)], 32); bolts(Vector3(0, -1.73, HOLE), Vector3.UP, 0.225, 10)
	rbx("body", Vector3(0.24, 0.16, 0.30), Vector3(0.44, -1.62, HOLE + 0.10), 0.02); cyl("bright", Vector3(0.44, -1.62, HOLE + 0.25), Vector3(0.44, -1.62, HOLE + 0.72), 0.028, 14); cyl("dark", Vector3(0.44, -1.62, HOLE + 0.60), Vector3(0.44, -1.62, HOLE + 1.10), 0.050, 18); rbx("steel", Vector3(0.24, 0.09, 0.16), Vector3(0.26, -1.60, HOLE), 0.02)
	turn("rust", Vector3(-0.60, -1.75, 2.30), Vector3(-0.60, 0.0, 2.30), [Vector2(0.0, 0.0), Vector2(0.105, 0.0), Vector2(0.105, 0.14), Vector2(0.085, 0.16), Vector2(0.085, 0.95), Vector2(0.070, 0.98), Vector2(0.070, 1.10), Vector2(0.045, 1.14), Vector2(0.040, 1.24), Vector2(0.0, 1.25)], 22); turn("dark", Vector3(-0.60, -1.76, 2.30), Vector3(-0.60, -1.0, 2.30), [Vector2(0.125, 0.0), Vector2(0.125, 0.55), Vector2(0.115, 0.55), Vector2(0.115, 0.0)], 22)
	hoop(Vector3(-0.72, -1.78, 0.75), Vector3(-0.72, -1.78, 1.75), 1.0)
	for y: float in [-0.55, 7.60]: bar("dark", Vector3(-0.54, y, 1.05), Vector3(-0.66, y, 1.62), 0.10, 0.07)
	k.build(mast)
	# фартук вокруг устья: резиновые полотнища
	k = Kit.new(); var cu := Node3D.new(); cu.name = "curtain"; cu.position = Vector3(0, -2.08, 0); mast.add_child(cu); rig.curtain = cu; var C := [Vector2(0.40, -0.74), Vector2(2.40, -0.74), Vector2(2.73, -0.49), Vector2(2.73, 0.49), Vector2(2.40, 0.74), Vector2(0.40, 0.74)]; var rr := RandomNumberGenerator.new(); rr.seed = 5
	for i in 6:
		var a: Vector2 = C[i]; var b: Vector2 = C[(i + 1) % 6]; var L := a.distance_to(b); var nq := maxi(1, roundi(L / 0.5)); var nn := (b - a).orthogonal().normalized() * -1.0
		for q in nq:
			var p := a.lerp(b, float(q) / nq); var s := a.lerp(b, (q + 1.04) / nq); var fl := nn * rr.randf_range(0.02, 0.10); var N := 5
			for e in N:
				var t0 := float(e) / N; var t1 := float(e + 1) / N; var w0 := fl * t0 * t0; var w1 := fl * t1 * t1; var o0 := nn * 0.012 * (q % 2)
				_quad("soot", Vector3((p + w0 + o0).y, -0.77 * t0, (p + w0 + o0).x), Vector3((s + w0 + o0).y, -0.77 * t0, (s + w0 + o0).x), Vector3((s + w1 + o0).y, -0.77 * t1, (s + w1 + o0).x), Vector3((p + w1 + o0).y, -0.77 * t1, (p + w1 + o0).x))
	k.build(cu)
	# вращатель на каретке
	k = Kit.new(); var hd := Node3D.new(); hd.name = "head"; hd.position = Vector3(0, TOP, 0); mast.add_child(hd); rig.head = hd
	rbx("body", Vector3(0.62, 0.42, 0.56), Vector3(0, 0.46, HOLE - 0.02), 0.05); rbx("body", Vector3(0.44, 0.16, 0.44), Vector3(0, 0.74, HOLE - 0.02), 0.04); turn("steel", Vector3(0, 0.27, HOLE), Vector3(0, -0.2, HOLE), [Vector2(0.17, 0.0), Vector2(0.17, 0.05), Vector2(0.10, 0.07), Vector2(0.10, 0.20), Vector2(0.085, 0.21), Vector2(0.085, 0.27), Vector2(0.0, 0.27)], 24)
	for sx: float in [-0.17, 0.17]: turn("black", Vector3(sx, 0.82, HOLE + 0.02), Vector3(sx, 1.3, HOLE + 0.02), [Vector2(0.10, 0.0), Vector2(0.10, 0.04), Vector2(0.080, 0.06), Vector2(0.080, 0.26), Vector2(0.095, 0.27), Vector2(0.095, 0.34), Vector2(0.0, 0.36)], 20)      # два гидромотора
	tb("galv", bend([Vector3(0, 0.80, HOLE - 0.14), Vector3(0, 1.28, HOLE - 0.14), Vector3(0.20, 1.28, HOLE - 0.46), Vector3(0.28, 0.95, HOLE - 0.50)], 0.12, 8), 0.042, 14); for sx: float in [-1.0, 1.0]: rbx("dark", Vector3(0.10, 0.86, 0.26), Vector3(sx * 0.42, 0.42, 1.02), 0.02); bx("dark", Vector3(0.16, 0.10, 0.20), Vector3(sx * 0.32, 0.30, HOLE - 0.02)); bx("dark", Vector3(0.16, 0.10, 0.20), Vector3(sx * 0.32, 0.60, HOLE - 0.02))
	bolts(Vector3(0, 0.67, HOLE - 0.02), Vector3.UP, 0.255, 12); k.build(hd)
	k = Kit.new(); var rd := Node3D.new(); rd.name = "rod"; rd.position = Vector3(0, 0, HOLE); hd.add_child(rd); rig.rod = rd; _rod("pipe", Vector3.ZERO); k.build(rd)
	k = Kit.new(); var st := Node3D.new(); st.name = "stub"; st.position = Vector3(0, LOW, HOLE); st.visible = false; mast.add_child(st); rig.stub = st; _rod("pipe", Vector3.ZERO, 2.0); k.build(st)
	# кассета: пять штанг на поворотной стойке
	var cs := Node3D.new(); cs.name = "carousel"; cs.position = Vector3(-0.66, 0, 1.62); mast.add_child(cs); rig.carousel = cs; k = Kit.new(); cyl("dark", Vector3(0, -0.70, 0), Vector3(0, 8.95, 0), 0.048, 18); var d0 := (Vector2(0, HOLE) - Vector2(-0.66, 1.62)).angle()
	for y: float in [-0.42, 8.55]: cyl("dark", Vector3(0, y, 0), Vector3(0, y + 0.05, 0), 0.30, 28)
	for i in 5: var a := d0 + TAU * i / 5.0; cyl("steel", Vector3(cos(a) * 0.21, -0.37, sin(a) * 0.21), Vector3(cos(a) * 0.21, -0.26, sin(a) * 0.21), 0.092, 20)
	k.build(cs)
	for i in 5: var a := d0 + TAU * i / 5.0; k = Kit.new(); var n := Node3D.new(); n.position = Vector3(cos(a) * 0.21, TOP, sin(a) * 0.21); cs.add_child(n); _rod("rust" if i == 2 else "pipe", Vector3.ZERO); k.build(n); rig.spare.append(n)
	var hm := MeshInstance3D.new(); hm.name = "hoses"; hm.material_override = M.hose; mast.add_child(hm); rig.hoses = hm; k = kb
func _rod(m: String, p: Vector3, L := ROD) -> void:      # штанга Ø140 с замками, верх в p
	turn(m, p, p + Vector3.DOWN, [Vector2(0.0, 0.0), Vector2(0.052, 0.0), Vector2(0.060, 0.05), Vector2(0.083, 0.06), Vector2(0.083, 0.42), Vector2(0.070, 0.46), Vector2(0.070, L - 0.42), Vector2(0.083, L - 0.38), Vector2(0.083, L), Vector2(0.0, L)], 20); for a in 2: bx("steel", Vector3(0.02, 0.10, 0.09), p + Vector3(0.075 * (a * 2 - 1), -0.24, 0))

# ---------- гидроцилиндры подъёма мачты ----------
func _lifts() -> void:
	for sd: float in [-1.0, 1.0]:
		k = Kit.new(); var a := Node3D.new(); a.name = "lift_barrel"; a.position = Vector3(LIFT_A.x * sd, LIFT_A.y, LIFT_A.z); rig.add_child(a); turn("dark", Vector3.ZERO, Vector3(0, 0, 1), [Vector2(0.0, -0.06), Vector2(0.075, -0.06), Vector2(0.075, 0.06), Vector2(0.088, 0.08), Vector2(0.088, 1.36), Vector2(0.10, 1.37), Vector2(0.10, 1.45), Vector2(0.05, 1.46)], 24); tb("steel", [Vector3(0, 0.105, 0.14), Vector3(0, 0.105, 1.38)], 0.011, 8); k.build(a)
		k = Kit.new(); var b := Node3D.new(); b.name = "lift_rod"; b.position = Vector3(LIFT_B.x * sd, LIFT_B.y, LIFT_B.z); rig.mast.add_child(b); cyl("bright", Vector3(0, 0, 0.04), Vector3(0, 0, 1.36), 0.050, 20); turn("dark", Vector3(-0.05, 0, 0), Vector3(0.05, 0, 0), [Vector2(0.0, 0.0), Vector2(0.075, 0.0), Vector2(0.075, 0.10), Vector2(0.0, 0.10)], 20); k.build(b); rig.lifts.append([a, b])

func _signs() -> void:
	var E := "res://assets/models/dml/epiroc.png"; var D := "res://assets/models/dml/dml_hp.png"
	rig.add_child(decal(E, Vector3(1.72, 1.84, 4.94), Vector3.RIGHT, Vector3.UP, 0.86, Color(0.050, 0.086, 0.121).linear_to_srgb()))
	# полоса «DML HP»: на двери и дальше по борту
	for q: Array in [[4.905, 4.215, 0.031], [4.215, 3.12, 0.001]]:
		var w: float = q[0] - q[1]; var mi := decal(D, Vector3(CX1 + q[2], 1.84, (q[0] + q[1]) * 0.5), Vector3(0, 0, -1), Vector3.UP, w); var Q := QuadMesh.new(); Q.size = Vector2(w, 0.297); mi.mesh = Q; var m: StandardMaterial3D = mi.material_override; var u0: float = (4.905 - q[0]) / 1.785; m.uv1_offset = Vector3(u0, 0, 0); m.uv1_scale = Vector3(w / 1.785, 1, 1); m.texture_repeat = false; rig.add_child(mi)
	rig.mast.add_child(decal(E, Vector3(0.627, 8.72, 0.625), Vector3(0, 0, -1), Vector3.UP, 0.84))
	for q: Array in [[Vector3(1.24, 3.02, 5.15), 0.0], [Vector3(-1.645, 3.02, 1.0), -PI / 2.0]]:      # бортовой номер
		if q[1] == 0.0: continue
		var L := Label3D.new(); L.text = rig.number; L.font_size = 96; L.pixel_size = 0.0021; L.outline_size = 0; L.modulate = Color(0.16, 0.20, 0.24); L.position = q[0]; L.rotation.y = q[1]; L.double_sided = false; rig.add_child(L)
	var num := Label3D.new(); num.text = rig.number; num.font_size = 96; num.pixel_size = 0.0018; num.outline_size = 0; num.modulate = Color(0.16, 0.20, 0.24); num.position = Vector3(2.44, 1.52, 4.945); num.double_sided = false; rig.add_child(num)
	if ResourceLoader.exists("res://assets/logos/ken.png"): rig.add_child(decal("res://assets/logos/ken.png", Vector3(-1.632, 3.00, 2.02), Vector3.BACK, Vector3.UP, 0.62))      # подрядчик ТОО «Ken Group»
