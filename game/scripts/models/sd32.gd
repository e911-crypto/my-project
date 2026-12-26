class_name Sd32
extends MachineKit
## Shantui SD32 — наружная модель и кабина. Размеры — docs/measure/sd32.md (заводской лист, чертёж, фото); устройство кабины — ОЦЕНКА.
## Подвижное: гусеницы с ведущими колёсами, отвал на толкающих брусьях, рыхлитель-параллелограмм, цилиндры подъёма и перекоса.
const TRUN := Vector3(0.0, 0.55, -0.34)      # цапфа толкающих брусьев
const LIFT_A := Vector3(0.96, 2.17, 1.91)    # вилка цилиндра подъёма на облицовке радиатора
const LIFT_B := Vector3(0.96, 0.50, 3.30)    # палец на раме отвала
const RIP_L := Vector3(0.0, 0.72, -1.95)     # нижний шарнир рыхлителя
const RIP_B := Vector3(0.0, 1.10, -3.45)     # палец балки
const GX := 1.07                             # половина колеи
const RP := 0.49                             # радиус цепи на колёсах
const IDL := Vector2(1.575, 0.64)            # (z, y)
const SPR := Vector2(-1.575, 0.66)
var v: AuxVehicle

static func build(a: AuxVehicle) -> void:
	var m := Sd32.new(); m.v = a; m.mats(Color(0.905, 0.565, 0.055), Color(0.110, 0.108, 0.110))      # жёлтый и чёрный — с фото обложки
	m.M["eng"] = plain(Color(0.60, 0.36, 0.05), 0.5, 0.1); m.M["soot"] = plain(Color(0.085, 0.075, 0.070), 0.8, 0.4); m.M["edge"] = plain(Color(0.33, 0.30, 0.27), 0.42, 0.8); m.M["mat"] = plain(Color(0.045, 0.045, 0.045), 0.9)
	CabSkin.all(m.M, {"liner": "hard", "liner2": "satin", "cloth": "weave", "mat": "rubber"})
	var bn := Node3D.new(); bn.name = "body"; a.add_child(bn); a.parts["body"] = bn
	m._under(); m._hull(); m._hood(); m._engine(); m._deck(); m._cab(); m.k.build(bn).name = "sd32_body"; m.k = Kit.new()
	m._cabin(); var ci := m.k.build(bn); ci.name = "sd32_cabin"; ci.visibility_range_end = 60.0; m.k = Kit.new()
	m._blade(); m._ripper(); m._signs(bn)
	var eye := Marker3D.new(); eye.name = "Eye"; eye.position = Vector3(0, 3.08, -0.66); eye.rotation.y = PI; a.add_child(eye)

## Цилиндр: гильза на опоре a (может выступать назад на back), шток на пальце b. Узлы a и b — любые, цилиндр живёт в осях машины
class Ram extends RefCounted:
	var root: Node3D; var pa: Node3D; var pb: Node3D; var a: Vector3; var b: Vector3; var bar: Node3D; var rod: Node3D; var ax := Vector3.RIGHT      # ось пальца
	func _init(rt: Node3D, na: Node3D, qa: Vector3, nb: Node3D, qb: Vector3, r: float, back: float, fwd_: float, rr: float, S: MachineKit, m := "body", rl := -1.0, ax_ := Vector3.RIGHT) -> void:
		root = rt; ax = ax_; pa = na; a = qa; pb = nb; b = qb; var k0 := S.k; var F0 := S.F; S.F = Transform3D.IDENTITY
		# у цилиндра на пальце гильза начинается выше проушины: донышко, шейка, проушина с втулками и пресс-маслёнкой
		var z0 := -back if back > 0.1 else r * 1.22; var Lg := fwd_ - z0
		S.k = Kit.new(); S.turn(m, Vector3(0, 0, z0), Vector3(0, 0, z0 + 1.0), [Vector2(0.0, 0.0), Vector2(r * 0.80, 0.0), Vector2(r * 0.96, 0.012), Vector2(r * 1.02, 0.030), Vector2(r * 1.02, 0.075), Vector2(r * 1.045, 0.080), Vector2(r * 1.045, 0.092), Vector2(r, 0.098), Vector2(r, Lg - 0.13), Vector2(r * 1.045, Lg - 0.124), Vector2(r * 1.045, Lg - 0.110), Vector2(r * 1.02, Lg - 0.106), Vector2(r * 1.02, Lg - 0.090), Vector2(r * 1.16, Lg - 0.085), Vector2(r * 1.16, Lg - 0.02), Vector2(r * 0.95, Lg), Vector2(rr * 1.30, Lg), Vector2(rr * 1.25, Lg + 0.012), Vector2(rr * 1.02, Lg + 0.014)], 40)
		S.bolts(Vector3(0, 0, fwd_ - 0.02), Vector3(0, 0, 1), r * 1.02, 12, 0.011, 0.012)
		var y0 := r + 0.034; var za := z0 + 0.14; var zb := fwd_ - 0.10; S.tb("steel", MachineKit.bend([Vector3(0, r * 0.9, za), Vector3(0, y0, za), Vector3(0, y0, zb), Vector3(0, r * 0.9, zb)], 0.035), 0.015, 12, false)      # маслопровод к штоковой полости
		for z: float in [za, zb]: S.rbx(m, Vector3(0.075, 0.035, 0.085), Vector3(0, r + 0.008, z), 0.008); S.cyl("steel", Vector3(0, r + 0.02, z), Vector3(0, r + 0.040, z), 0.024, 6)
		for i in maxi(1, int(Lg / 0.9)): var zc := lerpf(za, zb, (i + 1.0) / (int(Lg / 0.9) + 1.0)); S.rbx("steel", Vector3(0.060, 0.012, 0.030), Vector3(0, y0 + 0.014, zc), 0.003); S.rbx(m, Vector3(0.055, y0 - r + 0.006, 0.026), Vector3(0, (y0 + r) * 0.5 - 0.004, zc), 0.004); S.cyl("steel", Vector3(0.021, y0 + 0.018, zc), Vector3(0.021, y0 + 0.028, zc), 0.008, 6)      # хомуты на приварных лапках
		if back > 0.1: S.cyl(m, Vector3(-r - 0.07, 0, 0), Vector3(r + 0.07, 0, 0), 0.045, 18); S.turn(m, Vector3(0, 0, -0.07), Vector3(0, 0, 0.07), [Vector2(r, 0.0), Vector2(r + 0.03, 0.01), Vector2(r + 0.03, 0.13), Vector2(r, 0.14)], 24)
		else:
			var w := r * 0.94; var er := r * 1.02
			S.turn(m, Vector3(-w, 0, 0), Vector3(w, 0, 0), [Vector2(0.0, 0.0), Vector2(er * 0.90, 0.0), Vector2(er, 0.010), Vector2(er, w * 2.0 - 0.010), Vector2(er * 0.90, w * 2.0), Vector2(0.0, w * 2.0)], 36)
			S.loft(m, [MachineKit.rrect_z(w * 0.97, er * 0.94, 0.03, r * 0.30), MachineKit.rrect_z(w * 0.92, er * 0.86, 0.03, r * 0.95), MachineKit.rrect_z(w * 0.86, er * 0.80, 0.03, z0 + 0.012)]); S.tb(m, MachineKit.hoop_z(r * 0.86, z0 + 0.002), 0.0075, 6, false)      # шейка и сварной шов у донышка
			for sd: float in [-1.0, 1.0]: S.turn("black", Vector3(sd * w, 0, 0), Vector3(sd * (w + 1.0), 0, 0), [Vector2(er * 0.80, 0.0), Vector2(er * 0.78, 0.010), Vector2(er * 0.60, 0.014), Vector2(0.0, 0.014)], 28)      # уплотнения пальца
			S.cyl("steel", Vector3(0, er * 0.7, -er * 0.72), Vector3(0, er * 0.7, -er * 0.72) * 1.045, 0.010, 6)
		bar = Node3D.new(); rt.add_child(bar); S.k.build(bar)
		S.k = Kit.new(); S.cyl("chrome", Vector3(0, 0, 0.04), Vector3(0, 0, rl if rl > 0.0 else (1.75 if back > 0.4 else 0.95)), rr, 28); S.turn(m, Vector3(-0.07, 0, 0), Vector3(0.07, 0, 0), [Vector2(0.0, 0.0), Vector2(rr * 1.64, 0.0), Vector2(rr * 1.78, 0.008), Vector2(rr * 1.78, 0.132), Vector2(rr * 1.64, 0.14), Vector2(0.0, 0.14)], 32); S.turn(m, Vector3(0, 0, rr * 1.2), Vector3(0, 0, rr * 1.2 + 1.0), [Vector2(rr * 1.45, 0.0), Vector2(rr * 1.20, rr * 1.1), Vector2(rr * 1.02, rr * 1.2)], 28); S.cyl("steel", Vector3(-0.10, 0, 0), Vector3(0.10, 0, 0), rr * 0.8, 20)
		rod = Node3D.new(); rt.add_child(rod); S.k.build(rod); S.k = k0; S.F = F0; update()
	func update() -> void:
		if not is_instance_valid(pa) or not is_instance_valid(pb): return
		var A := _at(pa, a); var B := _at(pb, b); var d := (B - A); var L := d.length(); if L < 0.01: return
		d /= L; bar.transform = Transform3D(_aim(d, ax), A); rod.transform = Transform3D(_aim(-d, ax), B)
	func _at(n: Node3D, p: Vector3) -> Vector3:
		while n != root and n != null: p = n.transform * p; n = n.get_parent() as Node3D
		return p
	static func _aim(z: Vector3, ax_ := Vector3.RIGHT) -> Basis: var x := ax_ if absf(z.dot(ax_)) < 0.95 else (Vector3.BACK if absf(ax_.z) < 0.5 else Vector3.RIGHT); var y := z.cross(x).normalized(); return Basis(y.cross(z), y, z)

# ---------- ход ----------
## Башмак с одним высоким грунтозацепом (бульдозерный) и парой звеньев; y — внутрь ленты
static func _shoe(w: float, p: float, mat: Material, tip: Material) -> ArrayMesh:
	var g := Kit.new(); g.box(mat, Vector3(w, 0.018, p * 0.97), Vector3(0, -0.062, 0)); g.box(mat, Vector3(w, 0.050, 0.030), Vector3(0, -0.090, p * 0.36)); g.box(tip, Vector3(w, 0.030, 0.022), Vector3(0, -0.129, p * 0.36)); g.box(mat, Vector3(w, 0.020, 0.030), Vector3(0, -0.075, -p * 0.45))
	for sd: float in [-1.0, 1.0]:
		g.box(mat, Vector3(0.050, 0.105, p * 0.98), Vector3(sd * 0.110, 0.0, 0)); g.cyl(mat, 0.036, 0.036, 0.055, Vector3(sd * 0.110, 0.0, p * 0.5), Vector3(0, 0, PI / 2), 12)
		for z: float in [-0.060, 0.030]: g.cyl(mat, 0.017, 0.017, 0.016, Vector3(sd * 0.175, -0.048, z), Vector3.ZERO, 6)
	g.cyl(mat, 0.033, 0.033, 0.23, Vector3(0, 0, p * 0.5), Vector3(0, 0, PI / 2), 12); var mi := g.build(); var m: ArrayMesh = mi.mesh; mi.free(); return m
func _under() -> void:
	var sh := _shoe(0.56, 0.2286, M.track, M.edge)
	for sd: float in [-1.0, 1.0]:
		var x := sd * GX; var P := PackedVector2Array()
		for i in 12: P.append(Vector2(lerpf(SPR.x, IDL.x, i / 11.0), 0.15 + 0.004 * sin(i * 1.9)))
		for i in range(1, 15): var a := deg_to_rad(lerpf(-90.0, 78.0, i / 14.0)); P.append(IDL + Vector2(cos(a), sin(a)) * RP)
		var p0 := P[-1]; var c1 := Vector2(0.557, 1.285); var c2 := Vector2(-0.71, 1.285); var p3 := SPR + Vector2(cos(deg_to_rad(101.0)), sin(deg_to_rad(101.0))) * RP
		for q: Array in [[p0, c1, 6, 0.030], [c1, c2, 7, 0.045], [c2, p3, 5, 0.022]]:
			for i in range(1, int(q[2]) + 1): var u: float = i / float(q[2]); var w: Vector2 = (q[0] as Vector2).lerp(q[1], u); P.append(w - Vector2(0, float(q[3]) * sin(PI * u)))
		for i in range(1, 14): var a := deg_to_rad(lerpf(101.0, 270.0, i / 14.0)); P.append(SPR + Vector2(cos(a), sin(a)) * RP)
		var t := MachineKit.Track.new(); t.name = "track"; v.add_child(t); t.setup(P, x, 0.2286, sh); v.tracks.append(t)
		# рама тележки: короб, труба натяжного механизма с крышкой, щитки катков
		var X := sheet(Vector3(x + sd * 0.215, 0, 0), Vector3(0, 0, -sd), Vector3.UP)
		var C := PackedVector2Array(); for q: Vector2 in [Vector2(-1.22, 0.42), Vector2(1.12, 0.42), Vector2(1.30, 0.52), Vector2(1.30, 0.74), Vector2(1.05, 0.86), Vector2(-0.95, 0.88), Vector2(-1.22, 0.78)]: C.append(Vector2(-sd * q.x, q.y))
		pan("body", X, C, [], 0.43); turn("body", Vector3(x, 0.80, 1.24), Vector3(x, 0.80, -0.55), [Vector2(0.0, 0.0), Vector2(0.13, 0.0), Vector2(0.175, 0.03), Vector2(0.175, 1.70), Vector2(0.14, 1.79), Vector2(0.0, 1.79)], 26); bolts(Vector3(x, 0.80, 1.235), Vector3(0, 0, 1), 0.145, 8, 0.013, 0.02)
		for e: float in [-1.0, 1.0]: bar("body", Vector3(x + e * 0.205, 0.315, 1.18), Vector3(x + e * 0.205, 0.315, -1.18), 0.020, 0.17)
		for i in 7:
			var z := 1.13 - i * 0.377; turn("steel", Vector3(x - 0.18, 0.325, z), Vector3(x + 0.18, 0.325, z), [Vector2(0.05, 0.0), Vector2(0.135, 0.02), Vector2(0.135, 0.045), Vector2(0.115, 0.05), Vector2(0.115, 0.31), Vector2(0.135, 0.315), Vector2(0.135, 0.34), Vector2(0.05, 0.36)], 20)
			for e: float in [-1.0, 1.0]: rbx("body", Vector3(0.05, 0.12, 0.17), Vector3(x + e * 0.19, 0.37, z), 0.012); cyl("steel", Vector3(x + e * 0.215, 0.325, z), Vector3(x + e * 0.232, 0.325, z), 0.030, 14)
		for z: float in [0.557, -0.71]:
			turn("body", Vector3(x - 0.15, 1.10, z), Vector3(x + 0.15, 1.10, z), [Vector2(0.0, 0.0), Vector2(0.155, 0.0), Vector2(0.155, 0.03), Vector2(0.125, 0.04), Vector2(0.125, 0.26), Vector2(0.155, 0.27), Vector2(0.155, 0.30), Vector2(0.0, 0.30)], 24)
			rbx("body", Vector3(0.10, 0.34, 0.20), Vector3(x - sd * 0.24, 0.98, z), 0.02); rbx("body", Vector3(0.26, 0.10, 0.24), Vector3(x - sd * 0.20, 0.88, z), 0.02); cyl("body", Vector3(x + sd * 0.15, 1.10, z), Vector3(x + sd * 0.175, 1.10, z), 0.075, 20); bolts(Vector3(x + sd * 0.175, 1.10, z), Vector3(sd, 0, 0), 0.05, 6, 0.008, 0.01)
		# натяжное колесо с вилкой
		turn("body", Vector3(x - 0.10, IDL.y, IDL.x), Vector3(x + 0.10, IDL.y, IDL.x), [Vector2(0.0, -0.03), Vector2(0.13, -0.03), Vector2(0.15, 0.02), Vector2(0.32, 0.045), Vector2(0.385, 0.02), Vector2(0.43, 0.02), Vector2(0.43, 0.055), Vector2(0.455, 0.06), Vector2(0.455, 0.14), Vector2(0.43, 0.145), Vector2(0.43, 0.18), Vector2(0.385, 0.18), Vector2(0.32, 0.155), Vector2(0.15, 0.18), Vector2(0.13, 0.23), Vector2(0.0, 0.23)], 40)
		for e: float in [-1.0, 1.0]: rbx("body", Vector3(0.055, 0.20, 0.72), Vector3(x + e * 0.185, IDL.y, 1.36), 0.02); cyl("steel", Vector3(x + e * 0.21, IDL.y, IDL.x), Vector3(x + e * 0.235, IDL.y, IDL.x), 0.06, 18); bolts(Vector3(x + e * 0.212, IDL.y, IDL.x), Vector3(e, 0, 0), 0.10, 4, 0.012, 0.014)
		# бортовой редуктор: корпус неподвижен, ведущее колесо крутится с лентой
		turn("body", Vector3(sd * 0.56, SPR.y, SPR.x), Vector3(sd * 0.90, SPR.y, SPR.x), [Vector2(0.0, 0.0), Vector2(0.40, 0.0), Vector2(0.42, 0.03), Vector2(0.42, 0.22), Vector2(0.36, 0.33), Vector2(0.0, 0.33)], 36); bolts(Vector3(sd * 0.60, SPR.y, SPR.x), Vector3(sd, 0, 0), 0.435, 20, 0.014, 0.02)
		var F0 := F; F = Transform3D.IDENTITY; var kb := k; k = Kit.new()
		turn("body", Vector3(-0.05, 0, 0), Vector3(0.05, 0, 0), [Vector2(0.0, 0.0), Vector2(0.415, 0.0), Vector2(0.415, 0.10), Vector2(0.0, 0.10)], 36)
		for i in 13: var a := TAU * i / 13.0; rbx("edge", Vector3(0.085, 0.115, 0.095), Vector3(0, sin(a) * 0.435, cos(a) * 0.435), 0.02, Vector3(-a, 0, 0))
		turn("body", Vector3.ZERO, Vector3(sd, 0, 0), [Vector2(0.34, 0.03), Vector2(0.34, 0.16), Vector2(0.325, 0.19), Vector2(0.27, 0.205), Vector2(0.255, 0.26), Vector2(0.20, 0.285), Vector2(0.0, 0.29)], 36); bolts(Vector3(sd * 0.19, 0, 0), Vector3(sd, 0, 0), 0.30, 18, 0.013, 0.022); bolts(Vector3(sd * 0.265, 0, 0), Vector3(sd, 0, 0), 0.225, 10, 0.012, 0.02); cyl("steel", Vector3(sd * 0.28, 0.11, 0), Vector3(sd * 0.305, 0.11, 0), 0.030, 6)
		var w := Node3D.new(); w.name = "sprocket"; w.position = Vector3(x, SPR.y, SPR.x); v.add_child(w); k.build(w); v.sprockets.append(w); k = kb; F = F0
		# цапфа толкающего бруса на раме тележки
		rbx("body", Vector3(0.10, 0.34, 0.46), Vector3(x + sd * 0.25, 0.58, TRUN.z), 0.03); turn("body", Vector3(sd * 1.34, TRUN.y, TRUN.z), Vector3(sd * 1.62, TRUN.y, TRUN.z), [Vector2(0.15, 0.0), Vector2(0.12, 0.04), Vector2(0.10, 0.10), Vector2(0.10, 0.27), Vector2(0.0, 0.28)], 24)

# ---------- корпус ----------
func _hull() -> void:
	pan("body", sheet(Vector3(0.55, 0, 0), Vector3(0, 0, -1), Vector3.UP), PackedVector2Array([Vector2(-2.60, 0.98), Vector2(-2.05, 0.60), Vector2(-1.50, 0.52), Vector2(1.90, 0.52), Vector2(2.02, 0.70), Vector2(2.02, 1.62), Vector2(1.40, 1.72), Vector2(-0.60, 1.62), Vector2(-0.60, 1.30), Vector2(-2.60, 1.30)]), [], 1.10)
	rbx("body", Vector3(1.90, 0.24, 0.24), Vector3(0, 0.92, 1.0), 0.04); for sd: float in [-1.0, 1.0]: rbx("body", Vector3(0.24, 0.20, 0.34), Vector3(sd * GX, 0.98, 1.0), 0.04)      # балансирная балка
	for i in 5: for sd: float in [-1.0, 1.0]: cyl("steel", Vector3(sd * 0.40, 0.522, 1.2 - i * 0.62), Vector3(sd * 0.40, 0.505, 1.2 - i * 0.62), 0.020, 6)      # болты поддонных листов
	for sd: float in [-1.0, 1.0]:      # полки над гусеницами, кронштейны палубы
		pan("body", sheet(Vector3(sd * 1.22, 0, 0), Vector3(0, 0, -sd), Vector3.UP), _sd(sd, [Vector2(0.55, 1.70), Vector2(0.55, 1.46), Vector2(0.10, 1.50), Vector2(-1.55, 1.50), Vector2(-2.05, 1.58), Vector2(-2.05, 1.70)]), [], 0.03)
		for z: float in [0.40, -0.50, -1.40, -1.95]: pan("body", sheet(Vector3(0, 0, z), Vector3.RIGHT, Vector3.UP), PackedVector2Array([Vector2(sd * 0.54, 1.20), Vector2(sd * 0.70, 1.40), Vector2(sd * 1.20, 1.52), Vector2(sd * 1.20, 1.70), Vector2(sd * 0.54, 1.70)]), [], 0.025)
	rbx("body", Vector3(1.10, 0.90, 0.12), Vector3(0, 1.15, -2.02), 0.03)      # картер заднего моста, площадка рыхлителя
func _sd(sd: float, P: Array) -> PackedVector2Array:      # (z, y) → оси листа борта
	var o := PackedVector2Array()
	for p: Vector2 in P: o.append(Vector2(-sd * p.x, p.y))
	return o

# ---------- облицовка радиатора и капот ----------
func _hood() -> void:
	var W := 0.64
	for sd: float in [-1.0, 1.0]:
		pan("body", sheet(Vector3(sd * W, 0, 0), Vector3(0, 0, -sd), Vector3.UP), rpoly(Array(_sd(sd, [Vector2(2.87, 1.03), Vector2(2.87, 2.55), Vector2(2.80, 2.62), Vector2(2.02, 2.62), Vector2(2.02, 2.17), Vector2(1.40, 1.54), Vector2(1.40, 1.34), Vector2(2.25, 1.03)])), 0.02), [], 0.035)
		rbx("body", Vector3(0.10, 1.50, 0.16), Vector3(sd * 0.585, 1.80, 2.80), 0.02)
		# вилка цилиндра подъёма отвала
		pan("body", sheet(Vector3(0, 0, LIFT_A.z + 0.06), Vector3.RIGHT, Vector3.UP), rpoly([Vector2(sd * 0.62, 1.86), Vector2(sd * 0.80, 2.02), Vector2(sd * 0.80, 2.32), Vector2(sd * 0.62, 2.48)], 0.02), [], 0.12)
		for x: float in [0.80, 1.12]: rbx("body", Vector3(0.05, 0.26, 0.26), Vector3(sd * x, LIFT_A.y, LIFT_A.z), 0.03); cyl("steel", Vector3(sd * (x - 0.035), LIFT_A.y, LIFT_A.z), Vector3(sd * (x + 0.035), LIFT_A.y, LIFT_A.z), 0.07, 18)
		rbx("body", Vector3(0.40, 0.06, 0.24), Vector3(sd * 0.96, LIFT_A.y - 0.15, LIFT_A.z - 0.03), 0.02)
		pan("dark", sheet(Vector3(sd * 0.60, 0, 0), Vector3(-sd * 0.17, 0, -1) * sd, Vector3.UP), PackedVector2Array([Vector2(-sd * 2.02, 2.24), Vector2(-sd * 0.50, 2.36), Vector2(-sd * 0.50, 2.66), Vector2(-sd * 2.02, 2.62)]), [], 0.012)      # свес капота
		tb("body", bend([Vector3(sd * 0.70, 1.70, 2.70), Vector3(sd * 0.76, 1.70, 2.70), Vector3(sd * 0.76, 2.25, 2.70), Vector3(sd * 0.66, 2.25, 2.70)], 0.05), 0.014, 8)
		# фары в коробах на капоте
		var L := Vector3(sd * 0.42, 2.79, 2.60); rbx("body", Vector3(0.30, 0.26, 0.05), L + Vector3(0, 0.02, -0.12), 0.02); for e: float in [-1.0, 1.0]: pan("body", sheet(L + Vector3(e * 0.15, 0, 0), Vector3(0, 0, -e), Vector3.UP), PackedVector2Array([Vector2(e * 0.14, -0.16), Vector2(e * 0.14, 0.15), Vector2(-e * 0.16, 0.13), Vector2(-e * 0.10, -0.16)]), [], 0.015)
		bx("body", Vector3(0.31, 0.015, 0.31), L + Vector3(0, 0.145, 0.01), Vector3(0.05, 0, 0)); bx("body", Vector3(0.31, 0.015, 0.26), L + Vector3(0, -0.16, -0.01)); rbx("black", Vector3(0.23, 0.20, 0.08), L + Vector3(0, -0.01, 0.02), 0.02); bx("lens", Vector3(0.19, 0.16, 0.012), L + Vector3(0, -0.01, 0.064)); for e: float in [-0.05, 0.05]: bx("chrome", Vector3(0.004, 0.15, 0.004), L + Vector3(e, -0.01, 0.071))
	# лицо: чёрная решётка с сотами, шапка под надпись
	pan("body", sheet(Vector3(0, 0, 2.87), Vector3.RIGHT, Vector3.UP), rrect(-W, 1.03, W, 2.60, 0.03), [rpoly([Vector2(-0.50, 1.10), Vector2(0.50, 1.10), Vector2(0.50, 2.30), Vector2(0.56, 2.54), Vector2(-0.56, 2.54), Vector2(-0.50, 2.30)], 0.03)], 0.05)
	pan("dark", sheet(Vector3(0, 0, 2.862), Vector3.RIGHT, Vector3.UP), rpoly([Vector2(-0.51, 2.27), Vector2(0.51, 2.27), Vector2(0.57, 2.55), Vector2(-0.57, 2.55)], 0.02), [], 0.02)
	bx("core", Vector3(1.02, 1.20, 0.05), Vector3(0, 1.69, 2.70)); for i in 44: bar("core", Vector3(-0.50, 1.11 + i * 0.0265, 2.735), Vector3(0.50, 1.11 + i * 0.0265, 2.735), 0.018, 0.003)
	var H := Kit.new(); var hx := 0.030      # шестигранная сетка решётки
	for r in 27:
		for c in 21:
			var p := Vector3((c - 10) * hx * 1.62 + (hx * 0.81 if r % 2 == 1 else 0.0), 1.13 + r * hx * 1.42, 2.835); if absf(p.x) > 0.495: continue
			for q in 3: var a := PI / 6.0 + q * TAU / 3.0; H.box(M.dark, Vector3(hx * 0.98, 0.0065, 0.012), p + Vector3(cos(a), sin(a), 0) * hx * 0.47, Vector3(0, 0, a))
	for q in H._surf: add("dark", _raw(H._surf[q]), Transform3D.IDENTITY)
	for y: float in [1.50, 1.90]: bar("dark", Vector3(-0.51, y, 2.845), Vector3(0.51, y, 2.845), 0.02, 0.035)
	# крышка капота: сужается к кабине
	var T := [Vector3(-W, 2.62, 2.80), Vector3(W, 2.62, 2.80), Vector3(0.60, 2.63, 2.02), Vector3(0.38, 2.67, 0.50), Vector3(-0.38, 2.67, 0.50), Vector3(-0.60, 2.63, 2.02)]
	_poly("body", [T[0], T[1], T[2], T[5]]); _poly("dark", [T[5], T[2], T[3], T[4]]); bar("body", Vector3(-0.64, 2.585, 2.84), Vector3(0.64, 2.585, 2.84), 0.075, 0.06); bar("dark", Vector3(-0.60, 2.645, 1.30), Vector3(0.60, 2.645, 1.30), 0.05, 0.02)
	rbx("body", Vector3(1.24, 0.10, 0.60), Vector3(0, 1.06, 2.50), 0.02)
func _poly(m: String, P: Array) -> void:      # плоский многоугольник, лицо вверх и вниз
	var n: Vector3 = (P[1] - P[0]).cross(P[2] - P[0]).normalized(); if n.y < 0.0: n = -n
	var V := PackedVector3Array(); var N := PackedVector3Array(); var U := PackedVector2Array(); var I := PackedInt32Array(); var c := P.size()
	for s in 2: for p: Vector3 in P: V.append(p - n * 0.012 * s); N.append(n * (1 - 2 * s)); U.append(Vector2(p.x, p.z))
	for i in range(1, c - 1):
		var up: bool = ((P[i] - P[0]) as Vector3).cross(P[i + 1] - P[0]).dot(n) > 0.0
		I.append_array([0, i + 1, i] if up else [0, i, i + 1]); I.append_array([c, c + i, c + i + 1] if up else [c, c + i + 1, c + i])
	_put(m, V, N, U, I, Transform3D.IDENTITY)

# ---------- дизель Cummins NTA855: виден с обоих бортов ----------
func _engine() -> void:
	rbx("eng", Vector3(0.46, 0.62, 1.36), Vector3(0, 1.72, 1.06), 0.03); rbx("dark", Vector3(0.42, 0.24, 1.30), Vector3(0, 1.36, 1.06), 0.04); rbx("eng", Vector3(0.58, 0.66, 0.20), Vector3(0, 1.72, 0.32), 0.04)
	for i in 3:
		var z := 1.50 - i * 0.44; rbx("eng", Vector3(0.36, 0.14, 0.41), Vector3(0, 2.10, z), 0.02); rbx("eng", Vector3(0.30, 0.12, 0.38), Vector3(0, 2.23, z), 0.04)
		for e: float in [-0.14, 0.14]: for q: float in [-0.15, 0.0, 0.15]: cyl("steel", Vector3(e, 2.28, z + q), Vector3(e, 2.305, z + q), 0.012, 6)
	for i in 6:
		var z := 1.61 - i * 0.22; tb("soot", bend([Vector3(-0.17, 2.10, z), Vector3(-0.30, 2.10, z), Vector3(-0.34, 2.16, z)], 0.05), 0.038, 10); tb("eng", [Vector3(0.17, 2.10, z), Vector3(0.30, 2.10, z)], 0.040, 10); rbx("eng", Vector3(0.03, 0.12, 0.15), Vector3(0.245, 1.72, z), 0.01)
	tb("soot", [Vector3(-0.35, 2.18, 1.68), Vector3(-0.35, 2.18, 0.42)], 0.058, 14); rbx("eng", Vector3(0.12, 0.14, 1.26), Vector3(0.34, 2.10, 1.06), 0.03)
	turn("soot", Vector3(-0.44, 2.22, 1.30), Vector3(-0.44, 2.22, 1.02), [Vector2(0.05, 0.0), Vector2(0.115, 0.01), Vector2(0.14, 0.06), Vector2(0.10, 0.12), Vector2(0.07, 0.15), Vector2(0.07, 0.18)], 24); turn("bright", Vector3(-0.44, 2.22, 1.12), Vector3(-0.44, 2.22, 0.92), [Vector2(0.07, 0.0), Vector2(0.13, 0.03), Vector2(0.14, 0.09), Vector2(0.09, 0.14), Vector2(0.07, 0.20)], 24)
	turn("bright", Vector3(0.38, 2.30, 1.00), Vector3(0.66, 2.30, 1.00), [Vector2(0.0, 0.0), Vector2(0.165, 0.0), Vector2(0.172, 0.02), Vector2(0.172, 0.21), Vector2(0.18, 0.215), Vector2(0.18, 0.235), Vector2(0.16, 0.25), Vector2(0.07, 0.262), Vector2(0.0, 0.265)], 32); cyl("black", Vector3(0.645, 2.30, 1.00), Vector3(0.665, 2.30, 1.00), 0.022, 12); tb("hose", bend([Vector3(0.40, 2.30, 1.00), Vector3(0.10, 2.40, 1.00), Vector3(-0.30, 2.42, 0.90), Vector3(-0.44, 2.22, 0.84)], 0.12), 0.070, 14)      # торец воздушного фильтра — слева
	for i in 3: cyl("white" if i < 2 else "body", Vector3(0.33, 1.44, 0.70 + i * 0.16), Vector3(0.33, 1.72, 0.70 + i * 0.16), 0.056, 18); cyl("black", Vector3(0.33, 1.72, 0.70 + i * 0.16), Vector3(0.33, 1.76, 0.70 + i * 0.16), 0.060, 18)
	rbx("eng", Vector3(0.18, 0.24, 0.34), Vector3(0.33, 1.78, 1.36), 0.03); for i in 5: tb("steel", bend([Vector3(0.38, 1.90, 1.25 + i * 0.05), Vector3(0.42, 1.98, 1.2 + i * 0.03), Vector3(0.40, 2.03, 0.62 + i * 0.22), Vector3(0.24, 2.18, 0.60 + i * 0.22)], 0.05), 0.007, 6)
	turn("black", Vector3(-0.36, 1.62, 1.35), Vector3(-0.36, 1.62, 1.62), [Vector2(0.0, 0.0), Vector2(0.09, 0.01), Vector2(0.095, 0.04), Vector2(0.095, 0.22), Vector2(0.05, 0.26), Vector2(0.0, 0.27)], 22); turn("black", Vector3(-0.33, 1.44, 0.75), Vector3(-0.33, 1.44, 0.42), [Vector2(0.0, 0.0), Vector2(0.075, 0.01), Vector2(0.075, 0.30), Vector2(0.0, 0.33)], 20)
	for q: Array in [[Vector3(0, 1.98, 1.84), 0.17], [Vector3(0, 1.48, 1.84), 0.13], [Vector3(-0.36, 1.62, 1.66), 0.05]]: turn("steel", q[0], q[0] + Vector3(0, 0, 0.07), [Vector2(0.0, 0.0), Vector2(q[1], 0.0), Vector2(float(q[1]) * 0.90, 0.02), Vector2(float(q[1]) * 0.90, 0.05), Vector2(q[1], 0.07), Vector2(0.0, 0.07)], 26)
	tb("rubber", [Vector3(0.165, 1.98, 1.875), Vector3(0.12, 1.48, 1.875)], 0.012, 6); tb("rubber", [Vector3(-0.165, 1.98, 1.875), Vector3(-0.12, 1.48, 1.875)], 0.012, 6)
	for i in 6: bx("black", Vector3(0.17, 0.42, 0.014), Vector3(0, 1.90, 2.08) + Vector3(cos(TAU * i / 6.0), sin(TAU * i / 6.0), 0) * 0.34, Vector3(0.40, 0, TAU * i / 6.0 - PI / 2))
	cyl("steel", Vector3(0, 1.90, 1.90), Vector3(0, 1.90, 2.12), 0.10, 20); turn("dark", Vector3(0, 1.90, 1.98), Vector3(0, 1.90, 2.30), [Vector2(0.58, 0.0), Vector2(0.60, 0.0), Vector2(0.60, 0.32), Vector2(0.58, 0.32)], 40)
	tb("hose", bend([Vector3(-0.20, 2.32, 1.72), Vector3(-0.20, 2.44, 1.90), Vector3(-0.20, 2.48, 2.45)], 0.10), 0.042, 14); tb("hose", bend([Vector3(-0.30, 1.42, 1.72), Vector3(-0.38, 1.30, 1.95), Vector3(-0.38, 1.24, 2.45)], 0.10), 0.046, 14)
	# выхлоп и циклон воздухозаборника над капотом
	var e := Vector3(-0.23, 2.62, 1.285); turn("soot", e, e + Vector3.UP, [Vector2(0.11, 0.0), Vector2(0.11, 0.03), Vector2(0.095, 0.035), Vector2(0.095, 0.74), Vector2(0.105, 0.745), Vector2(0.105, 0.77), Vector2(0.062, 0.80), Vector2(0.060, 0.98)], 28); tb("soot", bend([e + Vector3(0, 0.96, 0), e + Vector3(0, 1.05, 0), e + Vector3(0, 1.06, -0.13)], 0.06), 0.060, 16, false); for y: float in [0.16, 0.60]: turn("steel", e + Vector3(0, y, 0), e + Vector3(0, 1 + y, 0), [Vector2(0.097, 0.0), Vector2(0.101, 0.0), Vector2(0.101, 0.02), Vector2(0.097, 0.02)], 24)
	turn("dark", Vector3(-0.05, 2.63, 0.76), Vector3(-0.05, 3.63, 0.76), [Vector2(0.085, 0.0), Vector2(0.085, 0.08), Vector2(0.155, 0.09), Vector2(0.17, 0.12), Vector2(0.17, 0.23), Vector2(0.15, 0.27), Vector2(0.0, 0.29)], 28)
	rbx("body", Vector3(0.12, 0.10, 0.08), Vector3(0.24, 2.72, 1.90), 0.02); cyl("steel", Vector3(0.0, 2.60, 2.35), Vector3(0.0, 2.68, 2.35), 0.055, 18)

# ---------- палуба, баки, лестницы ----------
func _deck() -> void:
	for sd: float in [-1.0, 1.0]:
		pan("dark", sheet(Vector3(sd * 1.23, 0, 0), Vector3(0, 0, -sd), Vector3.UP), _sd(sd, [Vector2(0.55, 1.70), Vector2(0.55, 1.90), Vector2(0.35, 1.98), Vector2(-0.45, 1.98), Vector2(-2.05, 1.98), Vector2(-2.05, 1.70)]), [], 0.02)
		pan("dark", sheet(Vector3(0, 1.82, 0), Vector3.BACK, Vector3.RIGHT), PackedVector2Array([Vector2(0.55, sd * 0.40), Vector2(0.55, sd * 1.22), Vector2(-0.48, sd * 1.22), Vector2(-0.48, sd * 0.70), Vector2(0.20, sd * 0.40)]), [], 0.02)
		for i in 9: for q in 5: bx("dark", Vector3(0.05, 0.006, 0.012), Vector3(sd * (0.74 + q * 0.11), 1.823, 0.47 - i * 0.105), Vector3(0, (0.6 if (i + q) % 2 == 0 else -0.6), 0))      # рифление площадки
		# баки за кабиной: топливный слева, гидравлический справа
		pan("dark", sheet(Vector3(sd * 1.22, 0, 0), Vector3(0, 0, -sd), Vector3.UP), rpoly(Array(_sd(sd, [Vector2(-0.50, 1.82), Vector2(-0.50, 2.56), Vector2(-0.56, 2.60), Vector2(-1.56, 2.60), Vector2(-2.00, 2.07), Vector2(-2.00, 1.82)])), 0.03), [], 0.49)
		cyl("black", Vector3(sd * 0.98, 2.59, -0.80), Vector3(sd * 0.98, 2.66, -0.80), 0.075, 22); cyl("dark", Vector3(sd * 0.98, 2.655, -0.80), Vector3(sd * 0.98, 2.68, -0.80), 0.085, 22)
		tb("dark", bend([Vector3(sd * 1.16, 2.58, -0.62), Vector3(sd * 1.16, 2.84, -0.62), Vector3(sd * 1.16, 2.84, -1.42), Vector3(sd * 1.16, 2.58, -1.42)], 0.09), 0.016, 10)
		# подножка сзади и лестница спереди
		tb("body", bend([Vector3(sd * 1.02, 1.55, -2.04), Vector3(sd * 1.02, 1.36, -2.16), Vector3(sd * 0.72, 1.36, -2.16), Vector3(sd * 0.72, 1.55, -2.04)], 0.05), 0.016, 8); rbx("body", Vector3(0.10, 0.05, 0.30), Vector3(sd * 1.27, 1.46, 0.28), 0.012)
		for i in 5: bx("bright" if i == 0 else "dark", Vector3(0.006, 0.05, 0.035), Vector3(sd * 1.243, 1.84, 0.30 - i * 0.05))
		rbx("dark", Vector3(0.30, 0.34, 0.50), Vector3(sd * 0.98, 1.99, 0.22), 0.02); bx("black", Vector3(0.05, 0.03, 0.10), Vector3(sd * 1.14, 2.05, 0.22))      # ящики АКБ и инструмента
	pan("dark", sheet(Vector3(0, 0, -1.50), Vector3.LEFT, Vector3.UP), rrect(-0.74, 1.82, 0.74, 2.50, 0.03), [], 0.40); rbx("dark", Vector3(2.44, 0.10, 0.10), Vector3(0, 1.80, -2.00), 0.015)
	for x: float in [-0.95, 0.95]: lamp(Vector3(x, 2.72, -1.66), Vector3(0, -0.45, -1.0), 0.075)

# ---------- кабина ----------
const FL := 1.86
const TOPY := 3.66
func _cab() -> void:
	var A := [Vector2(0.25, 0.24), Vector2(0.71, -0.33), Vector2(0.71, -1.35), Vector2(-0.71, -1.35), Vector2(-0.71, -0.33), Vector2(-0.25, 0.24)]      # (x, z)
	for i in 6:
		var a: Vector2 = A[i]; var b: Vector2 = A[(i + 1) % 6]; var L := a.distance_to(b); var n := Vector3(-(b - a).y, 0, (b - a).x).normalized(); var mid := Vector3((a.x + b.x) * 0.5, 0, (a.y + b.y) * 0.5)
		if n.dot(mid - Vector3(0, 0, -0.62)) < 0.0: n = -n
		var u := Vector3.UP.cross(n).normalized(); var o := Vector3(a.x, 0, a.y) if u.dot(Vector3(b.x - a.x, 0, b.y - a.y)) > 0.0 else Vector3(b.x, 0, b.y); var X := sheet(o, u, Vector3.UP); var h: PackedVector2Array
		match i:
			0, 4: h = rrect(0.075, 2.07, L - 0.075, 3.53, 0.06)      # двери — косые передние грани
			2: h = rrect(0.10, 2.62, L - 0.10, 3.53, 0.06)
			5: h = rrect(0.05, 2.30, L - 0.05, 3.53, 0.05)
			_: h = rrect(0.08, 2.77, L - 0.08, 3.55, 0.06)
		pan("dark", X, PackedVector2Array([Vector2(0, 1.80), Vector2(L, 1.80), Vector2(L, TOPY), Vector2(0, TOPY)]), [h], 0.045, "liner"); pane(X, h)
		tb("dark", [Vector3(a.x, 1.80, a.y), Vector3(a.x, TOPY, a.y)], 0.034, 10)
		if i == 0 or i == 4:      # дверь: рамка, петли у заднего края, ручка, поручень
			var P := []; for p in rrect(0.035, 1.86, L - 0.035, 3.60, 0.05): P.append(X * Vector3(p.x, p.y, 0.004))
			P.append(P[0]); tb("rubber", P, 0.007, 6, false); var hx := L - 0.03 if i == 4 else 0.03; if (X * Vector3(hx, 0, 0)).z > -0.1: hx = L - hx
			for y: float in [2.05, 2.75, 3.45]: cyl("black", X * Vector3(hx, y - 0.05, 0.018), X * Vector3(hx, y + 0.05, 0.018), 0.016, 12)
			var fx := L - hx; var s := signf(hx - fx); rbx("black", Vector3(0.05, 0.12, 0.03), X * Vector3(fx + s * 0.05, 2.02, 0.012), 0.008); tb("black", bend([X * Vector3(hx - s * 0.02, 2.30, 0.03), X * Vector3(hx - s * 0.02, 2.30, 0.10), X * Vector3(hx - s * 0.02, 3.10, 0.10), X * Vector3(hx - s * 0.02, 3.10, 0.03)], 0.05), 0.013, 10)
			tb("black", [X * Vector3(L * 0.45, 2.12, 0.012), X * Vector3(L * 0.62, 2.62, 0.014)], 0.006, 6); tb("black", [X * Vector3(L * 0.52, 2.38, 0.012), X * Vector3(L * 0.72, 2.85, 0.010)], 0.005, 6)
		if i == 5 or i == 2: tb("black", [X * Vector3(L * 0.5, h[0].y + 0.05, 0.012), X * Vector3(L * 0.60, h[0].y + 0.42, 0.014)], 0.006, 6)
		if i == 1 or i == 3: tb("black", [X * Vector3(L * 0.5, 2.79, 0.002), X * Vector3(L * 0.5, 3.53, 0.002)], 0.012, 6)      # сдвижное окно
	var R := [Vector2(0.31, 0.33), Vector2(0.78, -0.29), Vector2(0.78, -1.42), Vector2(-0.78, -1.42), Vector2(-0.78, -0.29), Vector2(-0.31, 0.33)]
	for q: Array in [[3.70, 0.0, 0.06], [3.76, 0.05, 0.05]]:
		var P := []; for p: Vector2 in R: var c := Vector2(0, -0.62); var w := p + (c - p).normalized() * float(q[1]); P.append(Vector2(w.y, w.x))
		pan("dark", sheet(Vector3(0, q[0], 0), Vector3.BACK, Vector3.RIGHT), rpoly(P, 0.05), [], q[2])
	turn("black", Vector3(0.42, 3.76, -1.10), Vector3(0.42, 4.76, -1.10), [Vector2(0.055, 0.0), Vector2(0.055, 0.03), Vector2(0.0, 0.03)], 18); turn("amber", Vector3(0.42, 3.79, -1.10), Vector3(0.42, 4.79, -1.10), [Vector2(0.048, 0.0), Vector2(0.048, 0.09), Vector2(0.035, 0.12), Vector2(0.0, 0.13)], 20)
	for sd: float in [-1.0, 1.0]:
		lamp(Vector3(sd * 0.55, 3.60, 0.10), Vector3(sd * 0.35, -0.30, 1.0), 0.07); tb("black", bend([Vector3(sd * 0.72, 3.30, -0.35), Vector3(sd * 0.95, 3.32, -0.18), Vector3(sd * 0.95, 3.10, -0.18)], 0.05), 0.012, 8); rbx("black", Vector3(0.17, 0.27, 0.035), Vector3(sd * 0.95, 3.08, -0.17), 0.012, Vector3(0, sd * 0.25, 0)); bx("chrome", Vector3(0.15, 0.25, 0.004), Vector3(sd * 0.95, 3.08, -0.19), Vector3(0, sd * 0.25, 0))

func _cabin() -> void:
	pan("mat", sheet(Vector3(0, FL, 0), Vector3.BACK, Vector3.RIGHT), PackedVector2Array([Vector2(0.20, 0.22), Vector2(-0.34, 0.66), Vector2(-1.31, 0.66), Vector2(-1.31, -0.66), Vector2(-0.34, -0.66), Vector2(0.20, -0.22)]), [], 0.03)
	pan("liner2", sheet(Vector3(0, 3.60, 0), Vector3.FORWARD, Vector3.RIGHT), PackedVector2Array([Vector2(-0.20, 0.24), Vector2(0.34, 0.67), Vector2(1.31, 0.67), Vector2(1.31, -0.67), Vector2(0.34, -0.67), Vector2(-0.20, -0.24)]), [], 0.03)
	seat(Vector3(0, FL, -0.72), 0.0); rbx("liner", Vector3(1.26, 0.70, 0.16), Vector3(0, 2.22, -1.23), 0.03); for x: float in [-0.42, 0.42]: rbx("black", Vector3(0.16, 0.09, 0.02), Vector3(x, 2.46, -1.145), 0.01)
	# пульты по бокам кресла
	for sd: float in [-1.0, 1.0]: rbx("liner", Vector3(0.21, 0.52, 0.74), Vector3(sd * 0.50, 2.12, -0.70), 0.03); rbx("liner2", Vector3(0.19, 0.02, 0.70), Vector3(sd * 0.50, 2.39, -0.70), 0.008); rbx("cloth", Vector3(0.12, 0.06, 0.30), Vector3(sd * 0.42, 2.47, -0.86), 0.025)
	stick(Vector3(0.50, 2.40, -0.50), Vector3(0.10, 0, 0)); stick(Vector3(-0.50, 2.40, -0.50), Vector3(0.10, 0, 0)); stick(Vector3(-0.56, 2.40, -0.70), Vector3(0.05, 0, 0), 0.13, false)      # слева — ход и поворот, справа — отвал; рычаг рыхлителя
	tb("steel", [Vector3(0.58, 2.40, -0.66), Vector3(0.58, 2.52, -0.60)], 0.008, 8); cyl("red", Vector3(0.58, 2.50, -0.61), Vector3(0.58, 2.57, -0.575), 0.018, 14)      # рычаг газа
	tb("steel", bend([Vector3(0.36, FL + 0.18, -0.42), Vector3(0.36, FL + 0.40, -0.40), Vector3(0.36, FL + 0.46, -0.50)], 0.05), 0.010, 8); cyl("red", Vector3(0.36, FL + 0.45, -0.49), Vector3(0.36, FL + 0.48, -0.60), 0.016, 12)      # блокировка хода
	var S := sheet(Vector3(-0.50, 2.402, -0.86), Vector3.RIGHT, Vector3.FORWARD); for i in 3: for j in 2: switch_(S, Vector2(-0.05 + i * 0.05, -0.04 + j * 0.07), (i + j) % 2 == 0)
	# узкая панель приборов под передним окном
	rbx("liner", Vector3(0.44, 0.34, 0.16), Vector3(0, 2.20, 0.10), 0.03); rbx("liner", Vector3(0.30, 0.44, 0.10), Vector3(0, 1.98, 0.14), 0.02); var D := sheet(Vector3(0, 2.335, 0.045), Vector3.LEFT, Vector3(0, 0.80, 0.60)); pan("black", D, rrect(-0.23, -0.13, 0.23, 0.11, 0.03), [], 0.02)
	gauge(D, Vector2(-0.145, 0.035), 0.050, 0.55, "temp"); gauge(D, Vector2(0.0, 0.035), 0.056, 0.42, "rpm"); gauge(D, Vector2(0.145, 0.035), 0.050, 0.62, "fuel"); for i in 3: gauge(D, Vector2(-0.10 + i * 0.10, -0.075), 0.032, 0.5 + 0.1 * i, ["oil", "gear", "volt"][i])
	for i in 6: cyl(["red", "amber", "green", "red", "amber", "green"][i], D * Vector3(-0.17 + i * 0.068, 0.098, 0.0), D * Vector3(-0.17 + i * 0.068, 0.098, 0.004), 0.007, 12)
	button(D, Vector2(0.195, -0.08), "black", 0.012)
	# педали: два тормоза бортов и деселератор
	for q: Array in [[0.15, 0.10], [-0.02, 0.10], [-0.19, 0.08]]: tb("steel", [Vector3(q[0], FL + 0.02, 0.02), Vector3(q[0], FL + 0.17, -0.08)], 0.011, 8); rbx("rubber", Vector3(q[1], 0.02, 0.13), Vector3(q[0], FL + 0.18, -0.09), 0.008, Vector3(-0.75, 0, 0)); for i in 4: bx("steel", Vector3(float(q[1]) * 0.9, 0.004, 0.008), Vector3(q[0], FL + 0.155 + i * 0.022, -0.105 + i * 0.022), Vector3(-0.75, 0, 0))
	# потолок: плафон, радио, обдув; огнетушитель у задней стенки
	rbx("liner", Vector3(0.50, 0.06, 0.20), Vector3(0, 3.55, -0.02), 0.02); bx("black", Vector3(0.18, 0.045, 0.01), Vector3(0, 3.55, -0.125)); display(sheet(Vector3(-0.02, 3.555, -0.1312), Vector3.LEFT, Vector3.UP), 0.070, 0.020, "radio"); rbx("white", Vector3(0.16, 0.02, 0.09), Vector3(0, 3.565, -0.70), 0.008)
	for sd: float in [-1.0, 1.0]: cyl("black", Vector3(sd * 0.18, 3.548, -0.12), Vector3(sd * 0.18, 3.548, -0.14), 0.030, 16); tb("black", bend([Vector3(sd * 0.60, 2.55, -1.28), Vector3(sd * 0.60, 3.25, -1.28)], 0.02), 0.012, 8)
	turn("red", Vector3(0.52, 2.62, -1.20), Vector3(0.52, 3.62, -1.20), [Vector2(0.0, 0.0), Vector2(0.05, 0.0), Vector2(0.055, 0.02), Vector2(0.055, 0.26), Vector2(0.03, 0.30), Vector2(0.018, 0.33), Vector2(0.0, 0.33)], 20); rbx("black", Vector3(0.03, 0.05, 0.09), Vector3(0.52, 2.96, -1.17), 0.008)
	tb("black", [Vector3(0, 3.40, 0.17), Vector3(0, 3.52, 0.17)], 0.006, 6); mir(Vector3(0, 3.38, 0.15), Vector3(0, 3.08, -0.66), 0.22, 0.07, 0.022, Vector3(0, -0.10, -1))

# ---------- отвал с толкающими брусьями ----------
func _blade() -> void:
	var n := Node3D.new(); n.name = "blade"; n.position = TRUN; v.add_child(n); v.parts["blade"] = n; F = Transform3D(Basis.IDENTITY, -TRUN); var kb := k; k = Kit.new()
	var Q := [Vector2(4.30, 0.02), Vector2(4.16, 0.22), Vector2(4.06, 0.40), Vector2(3.98, 0.70), Vector2(3.97, 1.0), Vector2(4.01, 1.30), Vector2(4.08, 1.54), Vector2(4.14, 1.70)]      # лобовой лист (z, y)
	var nx := 24; var V := PackedVector3Array(); var N := PackedVector3Array(); var U := PackedVector2Array(); var I := PackedInt32Array()
	for s in 2:
		var o := V.size()
		for j in Q.size():
			var t: Vector2 = (Q[mini(j + 1, Q.size() - 1)] - Q[maxi(j - 1, 0)]).normalized(); var nn := Vector3(0, -t.x, t.y) * (1.0 - 2.0 * s)      # нормаль вперёд — внутрь дуги
			for i in nx + 1:
				var x := lerpf(-2.03, 2.03, i / float(nx)); var y: float = Q[j].y; if j == Q.size() - 1: y = lerpf(1.72, 1.56, smoothstep(0.95, 1.55, absf(x)))      # гребень: середина выше краёв
				var z: float = Q[j].x - (1.70 - y) * 0.35 * (1.0 if j == Q.size() - 1 else 0.0); V.append(Vector3(x, y, z - 0.028 * s)); N.append(nn); U.append(Vector2(x, y))
		for j in Q.size() - 1:
			for i in nx: var a := o + j * (nx + 1) + i; var b := a + nx + 1; I.append_array([a, b, a + 1, a + 1, b, b + 1] if s == 0 else [a, a + 1, b, a + 1, b + 1, b])
	_put("body", V, N, U, I, Transform3D.IDENTITY)
	var P := []; for i in 25: var x := lerpf(-2.03, 2.03, i / 24.0); var y := lerpf(1.72, 1.56, smoothstep(0.95, 1.55, absf(x))); P.append(Vector3(x, y, 4.126 - (1.70 - y) * 0.35))
	tb("body", P, 0.024, 8)
	# режущие ножи на болтах: три секции и угловые
	var E := sheet(Vector3(0, 0.02, 4.335), Vector3.RIGHT, Vector3(0, 0.80, -0.60)); for q: Array in [[-1.55, -0.52], [-0.515, 0.515], [0.52, 1.55]]: pan("edge", E, rrect(q[0], -0.03, q[1], 0.27, 0.008), [], 0.032)
	for sd: float in [-1.0, 1.0]:
		pan("edge", E.translated_local(Vector3(0, 0, 0.006)), PackedVector2Array([Vector2(sd * 1.555, -0.03), Vector2(sd * 2.10, -0.06), Vector2(sd * 2.085, 0.13), Vector2(sd * 2.05, 0.30), Vector2(sd * 1.555, 0.27)]), [], 0.036); for i in 7: cyl("steel", E * Vector3(sd * (1.66 + (i % 4) * 0.095), 0.10 + 0.085 * int(i / 4.0), 0.004), E * Vector3(sd * (1.66 + (i % 4) * 0.095), 0.10 + 0.085 * int(i / 4.0), 0.016), 0.019, 12)
		# щека, косынка у верхнего угла, коробка сзади
		pan("body", sheet(Vector3(sd * 2.045, 0, 0), Vector3(0, 0, -sd), Vector3.UP), rpoly(Array(_sd(sd, [Vector2(4.30, 0.05), Vector2(4.20, 0.22), Vector2(4.10, 0.45), Vector2(4.06, 1.0), Vector2(4.10, 1.57), Vector2(3.86, 1.57), Vector2(3.52, 1.10), Vector2(3.42, 0.30), Vector2(3.60, 0.10)])), 0.02), [], 0.035)
		pan("body", sheet(Vector3(0, 1.50, 0), Vector3.BACK, Vector3.RIGHT), PackedVector2Array([Vector2(4.05, sd * 2.03), Vector2(4.05, sd * 1.60), Vector2(4.22, sd * 1.78), Vector2(4.27, sd * 2.00), Vector2(4.20, sd * 2.03)]), [], 0.022)
	rbx("body", Vector3(4.02, 0.24, 0.30), Vector3(0, 1.36, 3.86), 0.02); rbx("body", Vector3(4.02, 0.34, 0.40), Vector3(0, 0.36, 3.84), 0.02)
	for i in 9: var x := -1.80 + i * 0.45; pan("body", sheet(Vector3(x, 0, 0), Vector3(0, 0, -1), Vector3.UP), PackedVector2Array([Vector2(-3.98, 0.50), Vector2(-3.72, 0.50), Vector2(-3.80, 0.90), Vector2(-3.74, 1.26), Vector2(-3.98, 1.26)]), [], 0.025)
	for sd: float in [-1.0, 1.0]:
		# проушина цилиндра подъёма
		for e: float in [-0.085, 0.085]: pan("body", sheet(Vector3(sd * 0.96 + e, 0, 0), Vector3(0, 0, -1), Vector3.UP), rpoly([Vector2(-3.70, 0.22), Vector2(-3.70, 0.90), Vector2(-3.34, 0.60), Vector2(-3.20, 0.56), Vector2(-3.20, 0.42), Vector2(-3.36, 0.34)], 0.05), [], 0.04)
		cyl("steel", Vector3(sd * 0.96 - 0.15, LIFT_B.y, LIFT_B.z), Vector3(sd * 0.96 + 0.15, LIFT_B.y, LIFT_B.z), 0.045, 18)
		# толкающий брус: короб от цапфы к щеке отвала
		var a := Vector3(sd * 1.50, TRUN.y, TRUN.z); var b := Vector3(sd * 1.80, 0.47, 3.26); var X := along(a, b); var L := a.distance_to(b); var F0 := F; F = F * X; rbx("body", Vector3(0.20, 0.31, L - 0.24), Vector3(0, 0, 0), 0.025); rbx("body", Vector3(0.26, 0.38, 0.34), Vector3(0, 0, -L * 0.5 + 0.06), 0.05); rbx("body", Vector3(0.25, 0.36, 0.30), Vector3(0, 0, L * 0.5 - 0.10), 0.03); for e: float in [-0.10, 0.10]: tb("body", [Vector3(e, 0.150, -L * 0.42), Vector3(e, 0.150, L * 0.42)], 0.008, 6)
		cyl("body", Vector3(-0.14, 0, -L * 0.5), Vector3(0.14, 0, -L * 0.5), 0.17, 26); cyl("steel", Vector3(-0.17, 0, -L * 0.5), Vector3(0.17, 0, -L * 0.5), 0.085, 20); bolts(Vector3(sd * 0.14, 0, -L * 0.5), Vector3(sd, 0, 0), 0.135, 6, 0.013, 0.02); rbx("body", Vector3(0.09, 0.24, 0.30), Vector3(0, 0.22, -0.02 + 0.55), 0.02); F = F0
		for e: float in [-0.13, 0.13]: rbx("body", Vector3(0.045, 0.34, 0.42), Vector3(sd * 1.82 + e, 0.47, 3.46), 0.03)
		cyl("steel", Vector3(sd * 1.82 - 0.18, 0.47, 3.32), Vector3(sd * 1.82 + 0.18, 0.47, 3.32), 0.055, 20); for e: float in [-0.10, 0.10]: rbx("body", Vector3(0.04, 0.26, 0.26), Vector3(sd * 1.80 + e, 1.18, 3.62), 0.03)
		cyl("steel", Vector3(sd * 1.80 - 0.14, 1.18, 3.56), Vector3(sd * 1.80 + 0.14, 1.18, 3.56), 0.045, 18)
		# диагональная тяга к середине отвала
		var d0 := Vector3(sd * 1.58, 0.52, 2.10); var d1 := Vector3(sd * 0.34, 0.42, 3.66); cyl("body", d0, d1, 0.070, 20); for e: Vector3 in [d0, d1]: rbx("body", Vector3(0.18, 0.20, 0.20), e, 0.04); cyl("steel", e + Vector3(0, -0.13, 0), e + Vector3(0, 0.13, 0), 0.04, 14)
	k.build(n); k = kb; F = Transform3D.IDENTITY
	for sd: float in [-1.0, 1.0]: v.cyls.append(Ram.new(v, v, LIFT_A * Vector3(sd, 1, 1), n, LIFT_B * Vector3(sd, 1, 1) - TRUN, 0.105, 0.84, 0.62, 0.045, self))
	# перекос: справа цилиндр, слева винтовая стяжка
	var br := Vector3(1.69, 0.79, 1.95); v.cyls.append(Ram.new(v, n, br * Vector3(-1, 1, 1) - TRUN, n, Vector3(-1.80, 1.18, 3.56) - TRUN, 0.105, 0.02, 1.05, 0.050, self)); v.cyls.append(Ram.new(v, n, br - TRUN, n, Vector3(1.80, 1.18, 3.56) - TRUN, 0.075, 0.02, 1.05, 0.045, self))

# ---------- рыхлитель ----------
func _ripper() -> void:
	var n := Node3D.new(); n.name = "ripper"; n.position = RIP_L; v.add_child(n); v.parts["ripper"] = n; var kb := k; k = Kit.new(); F = Transform3D(Basis.IDENTITY, -RIP_L)
	for sd: float in [-1.0, 1.0]:      # нижняя рама-тяга
		var a := Vector3(sd * 0.46, RIP_L.y, RIP_L.z); var b := Vector3(sd * 0.62, RIP_B.y, RIP_B.z); var X := along(a, b); var L := a.distance_to(b); var F0 := F; F = F * X; rbx("body", Vector3(0.14, 0.26, L - 0.10), Vector3.ZERO, 0.03); for z: float in [-L * 0.5, L * 0.5]: cyl("body", Vector3(-0.09, 0, z), Vector3(0.09, 0, z), 0.13, 24); cyl("steel", Vector3(-0.13, 0, z), Vector3(0.13, 0, z), 0.055, 18)
		F = F0
	rbx("body", Vector3(1.06, 0.20, 0.24), Vector3(0, 0.90, -2.66), 0.03); k.build(n)
	var bn := Node3D.new(); bn.name = "beam"; bn.position = RIP_B - RIP_L; n.add_child(bn); v.parts["rip_beam"] = bn; k = Kit.new(); F = Transform3D(Basis.IDENTITY, -RIP_B)
	rbx("body", Vector3(2.34, 0.40, 0.40), Vector3(0, 1.31, -3.62), 0.03); for x: float in [-0.62, 0.62]: for e: float in [-0.12, 0.12]: pan("body", sheet(Vector3(x + e, 0, 0), Vector3(0, 0, -1), Vector3.UP), rpoly([Vector2(3.32, 0.98), Vector2(3.32, 1.22), Vector2(3.46, 1.46), Vector2(3.70, 1.46), Vector2(3.70, 0.98)], 0.05), [], 0.04)
	for x: float in [-0.40, 0.40]: for e: float in [-0.10, 0.10]: pan("body", sheet(Vector3(x + e, 0, 0), Vector3(0, 0, -1), Vector3.UP), rpoly([Vector2(3.18, 1.76), Vector2(3.18, 1.96), Vector2(3.34, 1.98), Vector2(3.74, 1.50), Vector2(3.46, 1.44)], 0.05), [], 0.035)
	for x: float in [-1.0, 0.0, 1.0]:      # зубья: стойка, палец, башмак, коронка
		rbx("body", Vector3(0.22, 0.52, 0.56), Vector3(x, 1.33, -4.00), 0.03); pan("body", sheet(Vector3(x + 0.045, 0, 0), Vector3(0, 0, -1), Vector3.UP), rpoly([Vector2(3.92, 1.75), Vector2(4.20, 1.75), Vector2(4.27, 1.05), Vector2(4.25, 0.66), Vector2(4.02, 0.34), Vector2(3.80, 0.22), Vector2(3.66, 0.32), Vector2(3.86, 0.66), Vector2(3.90, 1.05)], 0.05), [], 0.09)
		pan("edge", sheet(Vector3(x + 0.060, 0, 0), Vector3(0, 0, -1), Vector3.UP), PackedVector2Array([Vector2(3.90, 0.26), Vector2(3.78, 0.42), Vector2(3.66, 0.30), Vector2(3.46, 0.10), Vector2(3.74, 0.14)]), [], 0.12); pan("edge", sheet(Vector3(x + 0.056, 0, 0), Vector3(0, 0, -1), Vector3.UP), PackedVector2Array([Vector2(3.84, 0.46), Vector2(3.90, 0.80), Vector2(3.84, 0.82), Vector2(3.76, 0.48)]), [], 0.112)
		cyl("steel", Vector3(x - 0.15, 1.42, -4.05), Vector3(x + 0.15, 1.42, -4.05), 0.040, 16); cyl("steel", Vector3(x - 0.004, 1.60, -4.06), Vector3(x + 0.05, 1.60, -4.06), 0.036, 16)
	k.build(bn); k = kb; F = Transform3D.IDENTITY
	for sd: float in [-1.0, 1.0]:
		for y: float in [1.47]: v.cyls.append(Ram.new(v, v, Vector3(sd * 0.40, y, -2.05), bn, Vector3(sd * 0.40, 1.85, -3.27) - RIP_B, 0.095, 0.02, 0.86, 0.045, self)); v.cyls.append(Ram.new(v, v, Vector3(sd * 0.74, 1.30, -2.05), bn, Vector3(sd * 0.74, 1.12, -3.46) - RIP_B, 0.105, 0.02, 1.02, 0.050, self))
	for sd: float in [-1.0, 1.0]:      # кронштейны на картере
		var kk := k; for e: float in [-0.09, 0.09]: pan("body", sheet(Vector3(sd * 0.40 + e, 0, 0), Vector3(0, 0, -1), Vector3.UP), rpoly([Vector2(1.95, 1.20), Vector2(1.95, 1.62), Vector2(2.12, 1.56), Vector2(2.14, 1.40)], 0.03), [], 0.03); pan("body", sheet(Vector3(sd * 0.46 + e * 1.4, 0, 0), Vector3(0, 0, -1), Vector3.UP), rpoly([Vector2(1.80, 0.60), Vector2(1.80, 0.95), Vector2(2.02, 0.86), Vector2(2.06, 0.64)], 0.03), [], 0.035); pan("body", sheet(Vector3(sd * 0.74 + e, 0, 0), Vector3(0, 0, -1), Vector3.UP), rpoly([Vector2(1.80, 1.10), Vector2(1.80, 1.50), Vector2(2.10, 1.40), Vector2(2.12, 1.22)], 0.03), [], 0.03)
	k.build(v.parts["body"]); k = Kit.new(); rip(v, 0.42)

## Рыхлитель: a = 0 — зубья у земли, 0,42 рад — поднят в транспортное положение (балка остаётся отвесной)
static func rip(a: AuxVehicle, ang: float) -> void:
	var n: Node3D = a.parts.get("ripper"); if n == null: return
	n.rotation.x = ang; (a.parts["rip_beam"] as Node3D).rotation.x = -ang
	for c in a.cyls: c.update()

func _signs(n: Node3D) -> void:
	for sd: float in [-1.0, 1.0]: grt(n, Vector3(sd * 0.640, 2.40, 2.39), Vector3(0, 0, -sd), 0.50)      # знак владельца на боковине облицовки
	n.add_child(decal("res://assets/models/sd32/shantui.png", Vector3(0, 2.41, 2.866), Vector3.RIGHT, Vector3.UP, 0.78))
	for sd: float in [-1.0, 1.0]: n.add_child(decal("res://assets/models/sd32/sd32.png", Vector3(sd * 1.231, 1.88, -0.80), Vector3(0, 0, -sd), Vector3.UP, 0.34)); n.add_child(decal("res://assets/models/sd32/shantui.png", Vector3(sd * 1.221, 2.30, -1.02), Vector3(0, 0, -sd), Vector3.UP, 0.42, Color(0.9, 0.9, 0.88)))
