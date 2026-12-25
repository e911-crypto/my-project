class_name WheelFeel
extends RefCounted
## Подвеска вспомогательных машин (docs/WORLD_PHYSICS.md): у каждого колеса своя шина, масса и стойка, под ним — настоящая поверхность: рельеф, полотно с колеёй (SoilField),
## рыхлый слой и камни (SpillWorld), каждый камень россыпи (StoneSense), «лежачие полицейские», микропрофиль дороги по ISO 8608. Кузов качается от этих сил, а не по заданной волне:
## правое колесо на камне — кренит вправо, передняя ось на бугре — кузов клюёт, задняя догоняет через базу / скорость.
## Состояние — в мировых высотах, шаг ≤ 4 мс (≈ 6 см пути на 60 км/ч). Машины без подвески стоят на одних шинах, но мосты у них качаются: у грейдера передний мост — на пальце, задние колёса — на балансирах,
## у погрузчика задний мост — на пальце (SWING). Внутри такой пары нагрузка на колёса одинакова, а каждое колесо стоит на своей высоте.
## Жёсткость шины: Rhyne, Kz = 0,00028·P·√(W·OD) + 3,45 кгс/мм. ОЦЕНКА: массы осей, неподрессоренные массы, частоты и гашение, высота центра масс, класс дорог по ISO 8608.

## [доля массы на передней оси; неподрессоренная масса на колесо, кг; профиль шины мм, отношение %, обод мм; толщина протектора с брекером, м; высота центра масс над осями, м; ход, м]
const P := {"uaz": [0.47, 62.0, 225.0, 75.0, 406.0, 0.024, 0.42, 0.11], "hilux": [0.52, 52.0, 265.0, 65.0, 432.0, 0.022, 0.36, 0.11], "l200": [0.53, 50.0, 245.0, 70.0, 406.0, 0.022, 0.36, 0.11],
	"patriot": [0.50, 60.0, 235.0, 70.0, 406.0, 0.022, 0.42, 0.11], "paz": [0.40, 95.0, 235.0, 95.0, 508.0, 0.026, 0.75, 0.10], "kamaz_bus": [0.38, 210.0, 425.0, 85.0, 533.0, 0.036, 0.95, 0.13],
	"ural_prm": [0.34, 230.0, 375.0, 95.0, 508.0, 0.036, 0.85, 0.13], "grader": [0.27, 0.0, 430.0, 95.0, 610.0, 0.045, 0.75, 0.0], "loader": [0.42, 0.0, 597.0, 80.0, 635.0, 0.055, 0.60, 0.0]}
const G0 := {"asphalt": 0.0057, "road": 0.016, "ground": 0.026}      # √Gd(0,1) для классов A–B, C, C–D (32, 256, ≈ 680 ·10⁻⁶ м³)
## Качающиеся пары: по оси — «a», по борту (балансир) — «b»; первое число — z до которого (от заднего края) или с которого берутся колёса
const SWING := {"grader": [["a", 2.0, 9.0], ["b", -9.0, 0.0]], "loader": [["a", -9.0, 0.0]]}
const RIGID_Z := 0.07           # гашение машины на одних шинах

class Whl:
	var n: Node3D; var x := 0.0; var z := 0.0; var R := 0.37; var F0 := 0.0; var Kt := 0.0; var Ct := 0.0; var Ks := 0.0; var Cs := 0.0; var mu := 50.0; var y := 0.0; var vy := 0.0; var g := 0.0; var gs := 0.0; var q := Vector2.ZERO; var ft := 0.0; var gr := PackedInt32Array(); var gx := 0.0; var gz := 0.0; var dy := 0.0; var run := StoneSense.Run.new()
var veh: AuxVehicle; var w: Array[Whl] = []; var rigid := false; var M := 1000.0; var Ix := 1.0; var Iz := 1.0; var hc := 0.5; var trav := 0.1
var Y := 0.0; var V := 0.0; var p := 0.0; var vp := 0.0; var r := 0.0; var vr := 0.0; var ok := false; var rel := Transform3D(); var base := Transform3D(); var jolt := 0.0; var crunch := 0.0
var _still := 0.0

static func make(v: AuxVehicle) -> WheelFeel:
	if not P.has(v.kind) or v.wheel_nodes.is_empty() or not SpillWorld.AUX.has(v.kind): return null
	var f := WheelFeel.new(); f.veh = v; var a: Array = SpillWorld.AUX[v.kind]; var c: Array = P[v.kind]; var m: float = a[0]; f.rigid = c[1] == 0.0; f.hc = c[6]; f.trav = c[7]; var zf := -1e9; for q in v.wheel_nodes: zf = maxf(zf, (q[0] as Node3D).position.z)
	var nf := 0; var nr := 0; for q in v.wheel_nodes: if (q[0] as Node3D).position.z > zf - 0.3: nf += 1
	nr = v.wheel_nodes.size() - nf; f.M = m - c[1] * v.wheel_nodes.size(); var hz := 1.4; var zt := 0.3; if AuxVehicle.SPRUNG_KINDS.has(v.kind): hz = AuxVehicle.SPRUNG_KINDS[v.kind][0]; zt = AuxVehicle.SPRUNG_KINDS[v.kind][1]
	for q in v.wheel_nodes:
		var W := Whl.new(); W.n = q[0]; W.x = W.n.position.x; W.z = W.n.position.z; W.R = q[1]; var fr := W.z > zf - 0.3; var share: float = c[0] / nf if fr else (1.0 - c[0]) / nr; W.F0 = m * 9.81 * share; var pt: float = a[3]
		W.Kt = (0.00028 * pt * 0.001 * sqrt((1.03 - 0.004 * c[3]) * c[2] * (c[2] * c[3] / 50.0 + c[4])) + 3.45) * 9810.0; W.mu = c[1]; var ms := f.M * share
		if f.rigid: W.Ct = 2.0 * RIGID_Z * sqrt(W.Kt * ms)
		else: W.Ks = pow(TAU * hz, 2.0) * ms; W.Cs = 2.0 * zt * sqrt(W.Ks * ms); W.Ct = 2.0 * 0.03 * sqrt(W.Kt * W.mu)
		W.run.setup(a[2], W.R + W.F0 / W.Kt, W.F0, pt, W.Kt, c[5]); f.Ix += ms * W.z * W.z; f.Iz += ms * W.x * W.x; f.w.append(W)
	if f.rigid:
		for i in f.w.size():
			var A := f.w[i]; A.gr = PackedInt32Array([i])
			for S: Array in SWING.get(v.kind, []):
				if A.z < S[1] or A.z > S[2]: continue
				for j in f.w.size(): var B := f.w[j]; if j != i and (absf(B.z - A.z) < 0.3 if S[0] == "a" else (B.x * A.x > 0.0 and B.z >= S[1] and B.z <= S[2])): A.gr.append(j)
			for j in A.gr: A.gx += f.w[j].x / A.gr.size(); A.gz += f.w[j].z / A.gr.size()
	f.Iz *= 0.62; return f      # масса кузова ближе к оси, чем колея — ОЦЕНКА

## Поверхность под колесом без камней: рельеф и полотно, колея, рыхлый слой, искусственная неровность
static func ground(x: float, z: float, ex: Vector3, B: float) -> float:
	var h: float = G.world.ground_at(x, z); var sf := SoilField.get_me(); if sf != null and not sf.tiles.is_empty(): h += sf.under(Vector3(x, 0, z), ex, B)
	var sp := SpillWorld.get_me(); if sp != null and not sp.tiles.is_empty(): h += sp.thick(x, z)
	var ss := StoneSense.get_me(); if ss != null and not StoneSense.bumps.is_empty(): h += ss.bump(x, z)
	return h
static func grade(x: float, z: float) -> float:
	if TownGround.zone(x, z) or StoneSense.town(x, z) > 0.5: return G0.asphalt
	return G0.road if G.world.roads != null and G.world.roads.lift_at(x, z) > 0.0 else G0.ground

func reset() -> void:
	base = veh.global_transform * rel.affine_inverse() if rigid and ok else veh.global_transform; var ex := base.basis.x; var sy := 0.0
	for q in w: var c := base * Vector3(q.x, 0, q.z); q.g = ground(c.x, c.z, ex, q.run.B); q.gs = q.g; q.q = Vector2(c.x, c.z); q.y = q.g + q.R; q.vy = 0.0; q.run.st.clear(); q.run.p = q.q; sy += q.g * q.F0
	var e := base.basis.get_euler(EULER_ORDER_YXZ); p = e.x; r = e.z; V = 0.0; vp = 0.0; vr = 0.0; var F := 0.0; Y = 0.0
	for q in w: F += q.F0; Y += (q.g + p * q.z - r * q.x) * q.F0
	Y /= F; ok = true

## Шаг: скорость вдоль оси, продольное и поперечное ускорение (в осях машины)
func step(dt: float, sp: float, al: float, at: float) -> void:
	base = veh.base_xf if rigid else veh.global_transform
	if not ok: reset(); return
	_still = _still + dt if absf(sp) < 0.02 and jolt < 0.03 else 0.0; if _still > 1.0: crunch = 0.0; return      # стоит и успокоилась
	var ex := base.basis.x; var f3 := base.basis.z; var fw := Vector2(f3.x, f3.z).normalized(); var ss := StoneSense.get_me(); var W := SpillWorld.get_me(); var sf := SoilField.get_me(); var k0 := grade(base.origin.x, base.origin.z)
	var g1 := PackedFloat32Array(); var c1 := PackedVector2Array(); crunch = 0.0
	for i in w.size():
		var q := w[i]; var c := base * Vector3(q.x, 0, q.z); var c2 := Vector2(c.x, c.z); var g := ground(c.x, c.z, ex, q.run.B); if absf(g - q.g) > 0.9: ok = false; return
		g1.append(g); c1.append(c2); q.run.F = maxf(q.ft, q.F0 * 0.3) if q.ft > 0.0 else q.F0; q.run.crunch = 0.0; q.run.roll(c2, fw, sp, veh); crunch += q.run.crunch
		if W != null and not W.cells.is_empty() and W._any(Vector3(c.x, 0, c.z), 1.0): _spill(W, q, c, fw, sp)
		if sf != null and absf(sp) > 0.05: sf.roll(veh.get_instance_id() * 8 + i, Vector3(c.x, g, c.z), f3 * signf(sp), q.run.F, q.run.pt, q.run.B)
	var n := clampi(ceili(dt / 0.0042), 1, 10); var h := dt / n; al += 9.81 * f3.y; jolt = 0.0
	for s in range(1, n + 1):
		var t := float(s) / n; var Fz := 0.0; var Mx := 0.0; var Mz := 0.0
		for i in w.size():
			var q := w[i]; var c := q.q.lerp(c1[i], t); var g := lerpf(q.g, g1[i], t); if ss != null and absf(sp) > 0.01: g += ss.rough(c.x, c.y) * k0
			elif ss != null: g = q.gs
			if rigid: q.dy = g; continue
			var yb := Y + q.R - p * q.z + r * q.x; var vb := V - vp * q.z + vr * q.x
			var pen := q.F0 / q.Kt + g + q.R - q.y; var F := maxf(0.0, q.Kt * pen + q.run.lift(c, fw, pen)); if F > 0.0: F = maxf(0.0, F - q.Ct * (q.vy - (g - q.gs) / h))
			q.gs = g; q.ft = F; var d := F - q.F0
			var e := q.y - yb; var S := q.Ks * e + q.Cs * (q.vy - vb); if absf(e) > trav: S += (e - signf(e) * trav) * q.Ks * 12.0
			q.vy += (d - S) / q.mu * h; q.y += q.vy * h; d = S
			Fz += d; Mx -= d * q.z; Mz += d * q.x
		if rigid:
			for i in w.size():      # пара на пальце или балансире: одна опора посередине, высота — средняя, камни под обоими колёсами
				var q := w[i]; var yb := Y + q.R - p * q.gz + r * q.gx; var vb := V - vp * q.gz + vr * q.gx; var g := 0.0; var g0 := 0.0; var lf := 0.0; var k := 1.0 / q.gr.size()
				for j in q.gr: g += w[j].dy * k; g0 += w[j].gs * k
				var pen := q.F0 / q.Kt + g + q.R - yb
				for j in q.gr: var u := w[j]; lf += u.run.lift(u.q.lerp(c1[j], t), fw, pen) * k
				var F := maxf(0.0, q.Kt * pen + lf); if F > 0.0: F = maxf(0.0, F - q.Ct * (vb - (g - g0) / h))
				q.ft = F; q.vy = vb; var d := F - q.F0; Fz += d; Mx -= d * q.gz; Mz += d * q.gx
				q.y = q.dy + q.R + (q.F0 - maxf(0.0, F - q.run.lift(q.q.lerp(c1[i], t), fw, pen))) / q.Kt
			for q in w: q.gs = q.dy
		V += Fz / M * h; vp += (Mx - M * hc * al) / Ix * h; vr += (Mz + M * hc * at) / Iz * h; Y += V * h; p += vp * h; r += vr * h; jolt = maxf(jolt, absf(Fz) / M)
	for i in w.size(): w[i].g = g1[i]; w[i].q = c1[i]
	if absf(p) > 0.6 or absf(r) > 0.6 or absf(Y - base.origin.y) > 1.2: ok = false; rel = Transform3D(); return
	var e := base.basis.get_euler(EULER_ORDER_YXZ); var body := Transform3D(Basis(Vector3.UP, e.y) * Basis(Vector3.RIGHT, p) * Basis(Vector3.BACK, r), Vector3(base.origin.x, Y, base.origin.z)); rel = base.affine_inverse() * body
	if rigid: _swing(); return
	for q in w: q.n.position.y = q.R + clampf(q.y - (base * Vector3(q.x, q.R, q.z)).y, -0.22, 0.22)
	veh.sprung.transform = rel
## Камни SpillWorld под шиной: сам наезд (раздавить, вдавить, вытолкнуть) считает SpillWorld, здесь — только их высота. Глыбу выше половины колеса машина не переезжает, а сдвигает
func _spill(W: SpillWorld, q: Whl, c: Vector3, fw: Vector2, sp: float) -> void:
	for s in q.run.st: if s.spill >= 0: s.hs = -1.0
	for i in W.near(c, q.R + 0.6):
		var o := W.xf[i].origin; var d := W.size[i]; var v := Vector2(o.x - c.x, o.z - c.z); var lt := v.dot(Vector2(fw.y, -fw.x)); var a := v.dot(fw)
		if absf(lt) > q.run.B * 0.5 + 0.35 * d or absf(a) > q.R: continue
		if W.hh[i] > q.R * 0.55 and a * sp > 0.0 and absf(a) < q.R * 0.8 and absf(sp) > 0.1: W.wake(i, Vector3(fw.x, 0.1, fw.y) * sp * 1.15); continue
		var s: StoneSense.Stone = null; for u in q.run.st: if u.spill == i: s = u; break
		if s == null: s = StoneSense.Stone.new(); s.spill = i; s.hit = true; s.d = d; s.a = PI / 4.0 * pow(0.7 * d + 2.0 * q.run.tt, 2.0) * clampf((q.run.B * 0.5 + 0.35 * d - absf(lt)) / (0.7 * d), 0.0, 1.0); q.run.st.append(s)
		s.p = Vector2(o.x, o.z); s.hs = maxf(0.002, W.hh[i] - W.thick(o.x, o.z))
	q.run.st = q.run.st.filter(func(s): return s.hs > 0.0)
## Качание мостов и балансиров: части модели axle_<n> (мост со своими колёсами) и bogie_<борт> берут место от колёс
func _swing() -> void:
	for a: Array in veh.swing:      # [узел, "a" | "b", ось качания (y, z) или (y, z) балансира, номера двух колёс]
		var A := w[a[3]]; var B := w[a[4]]; var da := A.y - (Y + A.R - p * A.z + r * A.x); var db := B.y - (Y + B.R - p * B.z + r * B.x); var c: Vector3 = a[2]; var X := Transform3D()
		if a[1] == "a": X.basis = Basis(Vector3.BACK, clampf(atan2(da - db, A.x - B.x) if A.x > B.x else atan2(db - da, B.x - A.x), -0.21, 0.21)); c.y += (da + db) * 0.5      # ход пальца ±12°
		else: X.basis = Basis(Vector3.RIGHT, clampf(-atan2(da - db, A.z - B.z) if A.z > B.z else -atan2(db - da, B.z - A.z), -0.26, 0.26))
		X.origin = c - X.basis * (a[2] as Vector3); (a[0] as Node3D).transform = X
func rest_pose() -> void:
	ok = false; rel = Transform3D()
	if rigid:
		for a: Array in veh.swing: (a[0] as Node3D).transform = Transform3D()
		return
	for q in w: q.n.position.y = q.R
	veh.sprung.transform = rel
