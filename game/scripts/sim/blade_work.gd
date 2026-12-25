class_name BladeWork
extends RefCounted
## Работа отвалом: бульдозер SD32 и автогрейдер СДМ-25. Нож — подвижное тело: камни толкает Jolt; мелочь и грунт с его пути переносятся в клетки перед ножом
## и осыпаются по углу откоса (SpillWorld.relax). Призма волочения — это и есть слой перед ножом, отдельной модели нет: сколько срезано, столько в ней лежит.
## Скорость — из баланса сил: тяга (мощность, сцепление от массы) против резания, трения призмы по грунту, подъёма грунта по ножу, камней, качения и уклона.
## Перегруз — машинист приподнимает нож, часть призмы остаётся позади.
## Источники: SD32 — 37,2 т, 235 кВт, отвал 4,13 × 1,59 м, 3,6 / 6,6 / 11,5 км/ч, 0,105 МПа (каталог Shantui); СДМ-25 — 23,7 т, отвал 4,2 м, 173 кВт (сайты продавцов).
## ОЦЕНКА: сцепление, удельное сопротивление резанию, трение грунта, КПД хода; угол резания 55°.

const KINDS := {
	"dozer": {"m": 37200.0, "b": 4.13, "h": 1.55, "p": 235000.0 * 0.75, "phi": 0.80, "roll": 0.06, "edge": Vector3(0, 0.0, 4.33), "face": 0.30, "base": 2.6, "gauge": 1.07, "film": 0.008},
	"grader": {"m": 23700.0, "b": 4.20, "h": 0.74, "p": 173000.0 * 0.75, "phi": 0.60, "roll": 0.03, "edge": Vector3(0, 0.0, 0.0), "face": 0.25, "base": 6.285, "gauge": 1.05, "film": 0.003}}
const K_CUT := 70000.0         # резание слежавшейся отсыпки, Н на м² стружки (II группа) — ОЦЕНКА
const MU_SS := 0.70            # грунт по грунту
const MU_ST := 0.50            # грунт по стали
const SLIDE := 0.35            # трение при скольжении вдоль косого ножа: вал перекатывается — ОЦЕНКА
# film — слой, который нож оставляет в неровностях жёсткого покрытия, м: у бульдозера 8 мм, у грейдера с прижатым ножом 3 мм — ОЦЕНКА
const BIG := 0.35              # камень крупнее средний отвал грейдера не берёт: его сталкивают к обочине передним бульдозерным отвалом — ОЦЕНКА

var av: AuxVehicle; var sp: SpillWorld; var d: Dictionary
var beta := 0.0                # поворот отвала от поперечного положения, рад (плюс — сталкивает вправо)
var down := false
var level := NAN               # проектная отметка кромки, м; NAN — по твёрдой поверхности
var tilt_z: float = NAN        # бровка отвала (z): от неё площадка опускается внутрь; NAN — нож ровный
var lift := 0.0                # приподнят из-за перегруза, м
var v := 0.0; var f_res := 0.0; var f_max := 0.0; var prism := 0.0; var rock_kg := 0.0; var cut_kg := 0.0; var moved := 0.0; var over_t := 0.0
var peak := {"призма, м³": 0.0, "камни, кг": 0.0, "сила, кН": 0.0, "v мин, м/с": 99.0}
var body: AnimatableBody3D; var ring: Node3D; var fbody: AnimatableBody3D
var front := false             # работает передний отвал грейдера
var _up := 1.0; var _fk := 0.0 # средний отвал поднят (1) / опущен (0); передний опущен (1)
var ms := 0.0; var ms_n := 0; var ms_max := 0.0      # цена ножа, мс: сумма, шагов, наибольшая за шаг
var on_pass := Callable()      # после каждого прохода грейдера — для журнала
var _eb := INF; var _e0 := Vector3.ZERO; const FRONT_Z := 5.16      # кромка переднего отвала в работе, м от начала координат
var _held: float = 0.0          # сколько стоит, пропуская машину впереди, с
var _acc := 0.0; var _last := Vector3.INF; var _yaw := 0.0

static func of(a: AuxVehicle) -> BladeWork:
	if a.has_meta("blade_work"): return a.get_meta("blade_work")
	var w := BladeWork.new(); a.set_meta("blade_work", w); w._setup(a); return w
func _setup(a: AuxVehicle) -> void:
	av = a; sp = SpillWorld.get_me(); d = KINDS[a.kind]; body = AnimatableBody3D.new(); body.sync_to_physics = false; body.collision_layer = RockLoad.L_TRAY; body.collision_mask = 0; body.top_level = true
	var pm := PhysicsMaterial.new(); pm.friction = MU_ST; body.physics_material_override = pm
	for q in ([[0.10, 0.35, 0.02], [0.45, 0.50, -0.10], [0.95, 0.60, -0.02]] if a.kind == "dozer" else [[0.05, 0.30, 0.04], [0.35, 0.39, -0.08]]):      # лобовой лист — вогнутый: низ, середина, верх (у модели середина на 0,2 м глубже кромки)
		var cs := CollisionShape3D.new(); var bx := BoxShape3D.new(); bx.size = Vector3(d.b, q[1], 0.24); cs.shape = bx; cs.position = Vector3(0, q[0] + q[1] * 0.5 - 0.10, q[2] - 0.12); body.add_child(cs)
	av.add_child(body)
	if a.kind == "grader":
		ring = a.parts.ring; fbody = AnimatableBody3D.new(); fbody.sync_to_physics = false; fbody.collision_layer = RockLoad.L_TRAY; fbody.collision_mask = 0; fbody.top_level = true; fbody.physics_material_override = pm      # передний отвал 3,2 × 1,06 м в осях своей детали
		var cf := CollisionShape3D.new(); var bf := BoxShape3D.new(); bf.size = Vector3(3.2, 1.04, 0.24); cf.shape = bf; cf.position = Vector3(0, 0.18, 0.02); fbody.add_child(cf); av.add_child(fbody)
## Плоскость ножа в мире: [середина кромки, вдоль ножа (вправо), нормаль вперёд]
func edge() -> Array:
	var x := av.global_transform; var f := x.basis.z; f.y = 0.0; f = f.normalized(); var r := Vector3(-f.z, 0, f.x); var n := f * cos(beta) + r * sin(beta); var u := r * cos(beta) - f * sin(beta); var c := x * (d.edge as Vector3)
	if front: return [x * Vector3(0, 0, FRONT_Z), r, f]
	if ring != null:
		if beta != _eb: _eb = beta; _e0 = Sdm25.edge_at(beta)                                                # место кромки под машиной: тяговая рама качается на шаре, круг повёрнут
		c = x * _e0; c.y = x.origin.y
	return [c, u, n]

## Проход по точкам: опущенный нож сгребает; rev — задним ходом с поднятым ножом. Возвращается, когда машина дошла или встала окончательно
func go(pts: Array, vt: float, dn: bool, rev := false) -> void:
	down = dn; av.moving = false; av.parked = false; lift = 0.0; var tree := av.get_tree(); var i := 0; var f := av.fwd(); _yaw = atan2(f.x, f.z); var still := 0.0; _last = Vector3.INF
	if av.kind == "dozer": av._blade_k = 1.0 if dn else 0.0
	while i < pts.size() and av.is_inside_tree():
		await tree.physics_frame
		var dt := av._dz_dt(); var p := av.global_position; var to := Vector2(pts[i].x - p.x, pts[i].z - p.z)
		if to.length() < (0.15 if i == pts.size() - 1 else 0.8) or (to.length() < 3.0 and to.dot(Vector2(sin(_yaw), cos(_yaw)) * (-1.0 if rev else 1.0)) < 0.0 and not (av.kind == "dozer" and i == 0)): i += 1; continue
		var yt := atan2(to.x, to.y) + (PI if rev else 0.0); var dy := wrapf(yt - _yaw, -PI, PI); var pivot := av.kind == "dozer" and absf(dy) > 0.25; _yaw += clampf(dy, -0.45 * dt, 0.45 * dt) if av.kind == "dozer" else clampf(dy, -absf(v) * 0.16 * dt, absf(v) * 0.16 * dt)      # грейдер — по радиусу ≥ 6 м
		var rem := to.length(); for q in range(i + 1, pts.size()): rem += Vector2(pts[q].x - pts[q - 1].x, pts[q].z - pts[q - 1].z).length()
		_forces(); var want := 0.0 if pivot else minf(vt, sqrt(1.2 * rem) + 0.08); var pull := minf(f_max, d.p / maxf(v, 0.35)); var acc := (pull - f_res) / float(d.m)
		if av.kind == "grader":                          # самосвал ближе 7 м по ходу — остановиться и пропустить, но не дольше минуты
			var near: float = av._gap_ahead(Vector2(sin(_yaw), cos(_yaw)) * (-1.0 if rev else 1.0))
			if near < 7.0 and _held < 60.0:
				want = 0.0
				_held += dt
			elif near > 12.0: _held = 0.0
		if v > want: v = maxf(want, v - 1.2 * dt)
		else: v = clampf(v + clampf(acc, -1.5, 0.7) * dt, 0.0, want)
		if dn and f_res > f_max * 0.92: lift = minf(0.35, lift + 0.12 * dt); over_t += dt                      # буксует — нож вверх
		else: lift = maxf(0.0, lift - 0.05 * dt)
		if dn and v > 0.05: peak["v мин, м/с"] = minf(peak["v мин, м/с"], v) if rem > 2.0 and moved > 2.0 else peak["v мин, м/с"]
		var dir := Vector3(sin(_yaw), 0, cos(_yaw)) * (-1.0 if rev else 1.0); if rev or av.kind == "dozer": dir = Vector3(to.x, 0, to.y).normalized() if not pivot else dir
		av.v_cur = v; _pose(p + dir * v * dt, dt); moved += v * dt; still = still + dt if v < 0.02 and not pivot and want > 0.0 else 0.0; if still > 6.0: break
		var t0 := Time.get_ticks_usec(); if dn and not front: _blade(v * dt)
		_body(dt); var tk := (Time.get_ticks_usec() - t0) / 1000.0; ms += tk; ms_n += 1; ms_max = maxf(ms_max, tk); if v > 0.05: sp.keep_hot(edge()[0], 7.0)
	v = 0.0; av.v_cur = 0.0; if dn and not front: _acc = 1.0; _blade(0.0); sp.slump(edge()[0] + (edge()[2] as Vector3) * 1.5, 3.5)
	sp.ground_apply(true); await tree.physics_frame

## Поза — по поверхности под гусеницами (колёсами) вместе с рыхлым слоем и лежащими под ними камнями
func _pose(np: Vector3, dt: float) -> void:
	var f := Vector3(sin(_yaw), 0, cos(_yaw)); var r := Vector3(-f.z, 0, f.x); var hb: float = d.base * 0.5; var g: float = d.gauge; var h := []
	for q in [[1, 1], [1, -1], [-1, 1], [-1, -1]]: var c: Vector3 = np + f * hb * float(q[0]) + r * g * float(q[1]); h.append(_sup(c.x, c.z))
	var pitch := atan2((h[0] + h[1] - h[2] - h[3]) * 0.5, d.base); var roll := atan2((h[0] + h[2] - h[1] - h[3]) * 0.5, 2.0 * g); var y: float = (h[0] + h[1] + h[2] + h[3]) * 0.25; var cur := av.global_transform; var k := 1.0 - exp(-8.0 * dt)
	var e := cur.basis.get_euler(EULER_ORDER_YXZ); var b := Basis.from_euler(Vector3(lerpf(e.x, -pitch, k), _yaw, lerpf(e.z, -roll, k)), EULER_ORDER_YXZ); av.global_transform = Transform3D(b, Vector3(np.x, lerpf(cur.origin.y, y, k), np.z))
func _sup(x: float, z: float) -> float:
	var y := sp.top(x, z); for i in sp.near(Vector3(x, 0, z), 0.35): y = maxf(y, sp.hard(x, z) + minf(sp.hh[i], 0.30))
	return y
func _body(dt := 0.0) -> void:
	var e := edge(); var c: Vector3 = e[0]; var up := 0.0; if front: _front(dt, e); return
	if fbody != null: _front(dt, e)
	if not down: up = 0.42
	c.y = _edge_y(c.x, c.z) if down else c.y + up
	body.global_transform = Transform3D(Basis((e[2] as Vector3).cross(Vector3.UP) * -1.0, Vector3.UP, e[2]), c)
	if ring != null: _circle(dt, 0.0 if down else 1.0)
	if down: sp.wake_near(c + (e[2] as Vector3) * 0.4, float(d.b) * 0.5 + 0.8)
## Отвал поднимается на 0,42 м вокруг шара тяговой рамы; крен рамы держит кромку горизонтальной; штоки идут следом (Sdm25.blade)
func _circle(dt: float, k: float) -> void:
	_up = move_toward(_up, k, dt * 0.5) if dt > 0.0 else k; Sdm25.blade(av, 0.42 * _up + lift, beta)
func _front(dt: float, _e: Array) -> void:
	_fk = move_toward(_fk, 1.0 if front and down else 0.0, dt * 0.5); Sdm25.dozer(av, lerpf(0.59, 0.12, _fk)); fbody.global_transform = (av.parts.dozer as Node3D).global_transform      # кромка опускается до 0,12 м: мелочь проходит под ножом
	if front and down: sp.wake_near(av.global_transform * Vector3(0, 0, FRONT_Z + 0.35), 2.4)
	if front: _circle(dt, 1.0); body.global_position.y = av.global_position.y + 0.42
func _edge_y(x: float, z: float) -> float: var g := sp.hard(x, z); return (g if is_nan(level) else maxf(level + _tilt(z), g - 0.12)) + lift
## Поперечный уклон площадки отвала 3° от бровки внутрь на длину базы самосвала — Правила РК (приказ № 352, п. 1766): вода и машина не уходят к бровке
const TILT := 0.0524            # tg 3°
const TILT_FROM := 15.0         # начало подъёма, м от бровки: до вала (5 м) — колёсная база HD785-7 4,95 м и свес
func _tilt(z: float) -> float: return 0.0 if is_nan(tilt_z) else clampf(tilt_z + TILT_FROM - z, 0.0, TILT_FROM - 5.0) * TILT

## Сопротивление движению, Н, и наибольшая тяга по сцеплению
func _forces() -> void:
	var w: float = d.m * 9.81; f_max = d.phi * w * lerpf(1.0, 0.65, clampf(G.world.env_ctrl.ground_wet if G.world.env_ctrl != null else 0.0, 0.0, 1.0)); f_res = d.roll * w + w * av.global_transform.basis.z.y
	if not down: return
	var m := prism * SpillWorld.RHO_B; var cd := cos(deg_to_rad(55.0)); rock_kg = 0.0; var e := edge()
	for i in sp.act: var q := sp.xf[i].origin - (e[0] as Vector3); var a := q.dot(e[2]); if a > -0.1 and a < 2.2 and absf(q.dot(e[1])) < d.b * 0.5 + 0.2 and sp.vel[i].dot(e[2]) > 0.3 * v and v > 0.05: rock_kg += sp.kg[i]
	f_res += m * 9.81 * (MU_SS + MU_ST * cd * cd) + rock_kg * 9.81 * SpillWorld.MU_G + K_CUT * _chip
	peak["призма, м³"] = maxf(peak["призма, м³"], _loose); peak["камни, кг"] = maxf(peak["камни, кг"], rock_kg); peak["сила, кН"] = maxf(peak["сила, кН"], f_res / 1000.0)
var snow_m3 := 0.0             # сдвинуто снега, м³
var _chip := 0.0               # площадь стружки, м²
var _loose := 0.0              # объём призмы в рыхлом виде, м³

## Шаг ножа: всё, что выше кромки в полосе, пройденной ножом, переносится перед ним; не чаще чем через 0,1 м хода
func _blade(ds: float) -> void:
	_acc += ds; if _acc < 0.10: return
	var step := minf(_acc, 0.5); _acc = 0.0; var e := edge();
	if SnowField.get_me() != null and SnowField.me.hs > 0.005: snow_m3 += SnowField.me.blade(e[0], e[1], av.fwd(), d.b * 0.5 * cos(beta), step, 1.0)
	var c: Vector3 = e[0]; var u: Vector3 = e[1]; var n: Vector3 = e[2]; var hb: float = d.b * 0.5; var f := av.fwd(); f.y = 0.0; f = f.normalized()
	var film: float = d.film; var K := SpillWorld.C; var ex := absf(u.x) * hb + 2.6; var ez := absf(u.z) * hb + 2.6; var x0 := int((c.x - ex + 1000.0) / K); var z0 := int((c.z - ez + 1000.0) / K); var nx := int(2.0 * ex / K) + 1; var nz := int(2.0 * ez / K) + 1
	var W := sp.load_win(x0, z0, nx, nz); var B: PackedFloat32Array = W[0]; var V: PackedFloat32Array = W[1]; var S: PackedFloat32Array = W[2]; var P: PackedByteArray = W[3]; var bar := PackedByteArray(); bar.resize(nx * nz)
	var a0 := atan(SLIDE) if beta != 0.0 else 0.0; var an := move_toward(beta, 0.0, a0); var r := Vector3(-f.z, 0, f.x); var dv_ := f * cos(an) + r * sin(an); var dn := maxf(0.3, dv_.dot(n)); var face: float = d.face; var chip := 0.0; var ey := []
	for j in nz: for i in nx:
		var x := (x0 + i + 0.5) * K - 1000.0 - c.x; var z := (z0 + j + 0.5) * K - 1000.0 - c.z; var a := x * n.x + z * n.z; if a > 0.0 or a < -(face + step + 0.1): continue
		var s := x * u.x + z * u.z; if absf(s) > hb: continue
		var k := j * nx + i; if a > -face: bar[k] = 1
		var y := B[k] + film if is_nan(level) or P[k] == 1 else maxf(level + _tilt(z + c.z), B[k] - 0.12); y += lift; var h := V[k] * S[k]; var ov := B[k] + h - y; if ov <= 0.0: continue
		var tk := minf(h, ov); var q := tk / S[k]; if V[k] - q < 1e-6: q = V[k]
		var g := 0.0; if P[k] == 0 and ov > h: g = (ov - h) / SpillWorld.KR_DUMP; sp.ground_add(x + c.x, z + c.z, -g); cut_kg += g * SpillWorld.A * SpillWorld.RHO_B; chip += (ov - h) * K * K / maxf(step, 0.1)      # коренное: из рельефа в призму
		V[k] -= q; q += g; if q <= 0.0: continue
		var go_ := (0.16 - a) / dn; var ti := clampi(int((x + dv_.x * go_ + c.x + 1000.0) / K) - x0, 0, nx - 1); var tj := clampi(int((z + dv_.z * go_ + c.z + 1000.0) / K) - z0, 0, nz - 1); var t := tj * nx + ti; S[t] = (V[t] * S[t] + q * SpillWorld.KR) / (V[t] + q); V[t] += q
	_ruts(c, u, n, hb, step, x0, z0, nx, nz, V, S)
	SpillWorld.relax(nx, nz, W, 5, bar); prism = 0.0; _loose = 0.0; _chip = lerpf(_chip, chip, 0.4)
	for j in nz: for i in nx:
		var k := j * nx + i; if V[k] <= 0.0: continue
		var x := (x0 + i + 0.5) * K - 1000.0 - c.x; var z := (z0 + j + 0.5) * K - 1000.0 - c.z; var a := x * n.x + z * n.z; if a <= 0.0 or a > 2.4 or absf(x * u.x + z * u.z) > hb + 0.2: continue
		var over := maxf(0.0, V[k] * S[k] - film * 2.0) * K * K; prism += over / S[k]; _loose += over
	sp.store_win(x0, z0, nx, nz, W)
	var dc := DustClouds.get_me(); if dc != null and v > 0.2 and prism > 0.05: dc.puff(c + n * 0.6 + Vector3.UP * 0.3, minf(40.0, DustClouds.drop_g(prism * SpillWorld.RHO_B * 0.05, 2.0, dc.wet())), 0.8, n * v * 0.5 + Vector3.UP * 0.3)

## Колеи живого грунта под кромкой, на каждом шаге ножа: гребни срезаются в призму, впадины заполняются из неё же. Объём сохраняется
func _ruts(c: Vector3, u: Vector3, n: Vector3, hb: float, step: float, x0: int, z0: int, nx: int, nz: int, V: PackedFloat32Array, S: PackedFloat32Array) -> void:
	var sf: SoilField = SoilField.get_me()
	if sf == null or sf.tiles.is_empty():
		return
	var y: float = clampf(_edge_y(c.x, c.z) - sp.hard(c.x, c.z), 0.0, 0.4)      # кромка над грунтом
	var have: float = minf(_loose * 0.5, 1.5)
	var rest: float = sf.blade(c - u * hb - n * step, c + u * hb - n * step, n, y, step, have)
	var d: float = rest - have                       # плюс — срезано с гребней, минус — ушло в колеи, м³ рыхлого
	if absf(d) < 0.0005:
		return
	var K: float = SpillWorld.C
	var L: PackedInt32Array = PackedInt32Array()
	for j: int in nz:
		for i: int in nx:
			var x: float = (x0 + i + 0.5) * K - 1000.0 - c.x
			var z: float = (z0 + j + 0.5) * K - 1000.0 - c.z
			var a: float = x * n.x + z * n.z
			if a > 0.0 and a < 0.7 and absf(x * u.x + z * u.z) < hb and (d > 0.0 or V[j * nx + i] > 0.0):
				L.append(j * nx + i)
	if L.is_empty():
		return
	var q: float = d / (K * K * L.size())
	for k: int in L:
		if d > 0.0:
			var v0: float = q / SpillWorld.KR
			S[k] = (V[k] * S[k] + q) / (V[k] + v0)
			V[k] += v0
		else:
			V[k] = maxf(0.0, V[k] + q / maxf(S[k], 1.0))

# ================= бульдозер на отвале =================
var rounds := 0
## Рыхлого на участке у бровки, м³
func _site(p: Vector3, crest: float) -> float:
	var q := 0.0
	for a in range(-24, 25): for b in range(0, 72): q += sp.thick(p.x + a * 0.25, crest + b * 0.25)
	return q * SpillWorld.A
## Навал у бровки: по две полосы на нож. Первый проход полосы сталкивает грунт под откос, второй — останавливается в 3 м от бровки и оставляет призму валом
func doze(p: Vector3, crest: float) -> void:
	var hs := []; for a in range(-5, 6): for b in range(16, 30): hs.append(sp.hard(p.x + a, crest + b))
	hs.sort(); level = hs[hs.size() / 2] + 0.02; tilt_z = crest; var first := true                                      # отметка площадки — медиана: срезаются только бугры, а не вся площадка
	for pas in 6:                                                                                        # навал самосвала — ≈ 59 м³, нож несёт 8–10: сталкивать, пока на месте больше, чем нужно на вал
		var berm := pas == 5 or (pas > 0 and _site(p, crest) < 35.0)
		for lat in [-3.6, 0.0, 3.6]:
			await go([Vector3(p.x + lat, 0, p.z + 14.0)], 1.8, false, not first); first = false
			await go([Vector3(p.x + lat, 0, crest + (7.6 if berm else 3.9))], 1.0, true)
		rounds = pas + 1; if berm: break
	await go([Vector3(p.x, 0, p.z + 16.0)], 1.6, false, true); level = NAN; tilt_z = NAN; sp.bake(Vector3(p.x, 0, crest), 12.0)

## Крупные камни: наехать передним отвалом под 28° к оси дороги и столкнуть к обочине, вернуться задним ходом
func _push_big(axis: Array, half_w: float) -> void:
	var a: Vector3 = axis[0]; var ln := (axis[-1] as Vector3) - a; ln.y = 0.0; var L := ln.length(); var f := ln / L; var r := Vector3(-f.z, 0, f.x); var big := []
	for i in sp.near(a + ln * 0.5, L * 0.5 + 6.0): var q := sp.xf[i].origin - a; if sp.size[i] > BIG and q.dot(f) > 0.0 and q.dot(f) < L and q.dot(r) > -0.8 and q.dot(r) < half_w - 1.6: big.append(i)
	big.sort_custom(func(p, q): return sp.xf[p].origin.dot(f) < sp.xf[q].origin.dot(f)); var al := deg_to_rad(28.0); var dr := f * cos(al) + r * sin(al)
	for i in big: for n in 3:
		if sp.st[i] == 0 or sp.size[i] < BIG: break
		var o := sp.xf[i].origin; var lt := (o - a).dot(r); if lt > half_w - 0.1: break
		await go([o - dr * 16.0, o - dr * 9.0], 2.2, false, (av.global_position - (o - dr * 16.0)).dot(f) > 0.0)
		if av.fwd().dot(dr) < 0.97: await go([o - dr * 9.0], 2.0, false)                              # выровняться по направлению толкания
		front = true; await go([o + dr * ((half_w + 1.0 - lt) / sin(al) - FRONT_Z)], 1.2, true); front = false; pushed += 1; await go([o - dr * 12.0], 2.2, false, true)
var pushed := 0

# ================= автогрейдер на дороге =================
## Рабочий цикл: раз в минуту ищет засорённый участок технологической дороги, едет туда, чистит его к обочине и возвращается
static func grader_loop(a: AuxVehicle) -> void:
	await a.get_tree().create_timer(60.0, false).timeout
	while a.is_inside_tree():
		await a.get_tree().create_timer(8.0, false).timeout
		var s := SpillWorld.get_me()
		if s == null or a.fault != null or a.service or a.at_service or a.moving:
			continue
		var q: Dictionary = s.dirty_road()
		if q.is_empty() or not PitWork.road_free(a, q.e):
			q = PitWork.next_section(a)                 # просыпей нет — плановая планировка своих дорог
		if q.is_empty() or not PitWork.road_free(a, q.e):
			continue
		var plan: bool = q.has("plan")
		PitWork.claim(a, q.e)
		if G.world.args.has("spilltest"): print("засорён участок %s–%s: %.0f кг, ось от %s" % [q.e.a, q.e.b, q.kg, q.axis[0]])
		a.status = "work"
		a.status_text = "Планировка дороги %s–%s" % [q.e.a, q.e.b] if plan else "Очистка дороги от просыпавшейся породы"
		if not plan: G.add_log("Дороги", "Автогрейдер №%s: на участке %s–%s просыпано %.1f т — выехал на очистку" % [a.number, q.e.a, q.e.b, q.kg / 1000.0])
		var f0: Vector3 = ((q.axis[1] as Vector3) - q.axis[0]).normalized()
		await a.drive_to(q.node, [q.axis[0] - f0 * 11.0] if plan else [q.axis[0]], 6.0)
		await of(a).grade(q.axis, q.hw, 1 if plan else 5)
		if G.world.args.has("spilltest"): print("очищен, осталось на худшем участке: ", s.dirty_road(0.0).get("kg", 0.0))
		PitWork.release(a)
		a.status = "idle"
		if plan: continue
		a.status_text = "На стоянке"
## Очистка: проходы вдоль оси от середины к обочине, косой нож каждый раз сдвигает вал дальше. axis — точки оси, side — половина полотна вправо от хода
func grade(axis: Array, half_w: float, passes: int) -> void:
	level = NAN; beta = 0.0; await _push_big(axis, half_w); beta = deg_to_rad(40.0); var eff: float = d.b * cos(beta); var gap := (half_w - 0.4 - eff * 0.5 - eff * 0.5) / maxf(1.0, passes - 1.0)
	for k in passes:
		var off := eff * 0.5 - 0.1 + gap * k + Sdm25.edge_at(beta).x; var line := []                    # вынос середины ножа от оси машины (x влево)
		for i in axis.size(): var a: Vector3 = axis[maxi(0, i - 1)]; var b: Vector3 = axis[mini(axis.size() - 1, i + 1)]; var q := (b - a); q.y = 0; q = q.normalized(); line.append(axis[i] + Vector3(-q.z, 0, q.x) * off)
		var fe: Vector3 = ((line[-1] as Vector3) - line[-2]).normalized(); line.append(line[-1] + fe * (0.5 + 2.5 * k))      # каждый следующий проход чуть длиннее: подбирает кучку, оставленную в конце прежнего
		if k > 0: var bk := line.duplicate(); bk.reverse(); await go(bk, 2.6, false, true)
		else:
			var f0: Vector3 = ((line[1] as Vector3) - line[0]).normalized(); var here := av.global_position - (line[0] as Vector3)
			if here.dot(f0) > -9.0: await go([line[0] - f0 * 10.0], 2.6, false, true)               # после крупных камней — задним ходом к началу
			await go([line[0]], 2.0, false)
		await go(line, 1.7, true); if on_pass.is_valid(): on_pass.call(k)
	down = false; _body()
