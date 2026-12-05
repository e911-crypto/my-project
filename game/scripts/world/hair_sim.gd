class_name HairSim
extends RefCounted
## ФИЗИКА ВОЛОС: цепочки костей-направляющих (пряди привязаны к ним в модели). Считается в мировых координатах, поэтому волосы
## отзываются на любое движение — прыжок, бег, шаг, наклон и поворот головы, перемещение персонажа — и на ветер.
## Укладка в модели уже учитывает вес волос, поэтому тяжесть действует как разность: «отвес сейчас» минус «отвес, под который
## сделана укладка» — при прямой голове пряди лежат точно как в модели, при наклоне головы свешиваются к настоящему отвесу.
## На каждый сустав действуют: инерция (метод Верле), сила тяжести, упругость (возврат звена к его направлению в укладке, у корней сильнее), сопротивление
## воздуха, ветер с порывами (у каждой пряди своя фаза); длина звена постоянна; суставы не входят в голову, шею, плечи и спину
## (шары и капсулы на костях); отклонение от укладки ограничено, чтобы пряди не выворачивались через каску.
## Все силы — настоящие ускорения (м/с²), шаг не зависит от частоты кадров (длинный кадр делится на подшаги).

const G := 9.81
var stiff_root := 7.0 * G          # упругость у корня, м/с²
var stiff_tip := 3.5 * G           # … на кончиках
var damping := 14.0                # внутреннее трение прядей: затухание скорости относительно головы, 1/с
var air := 1.5                     # сопротивление воздуха: затухание скорости относительно воздуха, 1/с
var gravity := G
var wind_gain := 3.0               # ускорение на 1 м/с ветра, 1/с
var limit_root := 38.0             # предел отклонения звена от укладки, градусы
var limit_tip := 58.0
var radius := 0.011                # радиус сустава при столкновениях, м

var skel: Skeleton3D
var parent_bone := -1
var chains: Array = []             # {bones: PackedInt32Array, tail: [Vector3], len: [float], cur: [Vector3], prev: [Vector3], ph: float}
var cols: Array = []               # {bone, a, b, r} — концы оси в осях кости
var _wt := 0.0
var _ready := false
var _head_prev := Transform3D()
var dev_chain := -1
var dev_avg := 0.0                 # отклонение от укладки за последний шаг (для проверки), градусы
var dev_max := 0.0
var dbg := false

func _init(s: Skeleton3D, parent: int) -> void:
	skel = s; parent_bone = parent

## bones — кости цепочки от корня к кончику, последняя — концевая (без своего звена)
func add_chain(bones: PackedInt32Array) -> void:
	var c := {"bones": bones, "dir": [], "rb": [], "len": [], "cur": [], "prev": [], "ph": float(chains.size()) * 1.618}
	var hi := skel.get_bone_global_rest(parent_bone).affine_inverse()
	for j in bones.size() - 1:
		var a := skel.get_bone_global_rest(bones[j]); var b := skel.get_bone_global_rest(bones[j + 1]).origin
		c["dir"].append((hi.basis * (b - a.origin)).normalized()); c["len"].append(a.origin.distance_to(b)); c["rb"].append(hi.basis * a.basis)   # в осях головы
	chains.append(c)

func add_collider(bone: int, a: Vector3, b: Vector3, r: float) -> void:
	var inv := skel.get_bone_global_rest(bone).affine_inverse()
	cols.append({"bone": bone, "a": inv * a, "b": inv * b, "r": r})

func reset() -> void:
	_ready = false

func step(dt: float, wind: Vector3) -> void:
	if dt <= 0.0: return
	var head_now := skel.global_transform * skel.get_bone_global_pose(parent_bone)
	if not _ready or head_now.origin.distance_to(_head_prev.origin) > 1.0: _ready = false; _head_prev = head_now      # первый кадр или перенос персонажа
	var n := clampi(ceili(dt / 0.0125), 1, 4)
	for i in n: _substep(dt / n, wind, i == n - 1, _head_prev.interpolate_with(head_now, float(i + 1) / n), _head_prev.interpolate_with(head_now, float(i) / n))
	_head_prev = head_now

func _substep(dt: float, wind: Vector3, last: bool, head_g: Transform3D, head_b: Transform3D) -> void:
	_wt += dt
	var X := skel.global_transform; var dh := head_g.origin - head_b.origin
	var cw: Array = []                                               # препятствия в мировых координатах
	for c in cols:
		var bt := X * skel.get_bone_global_pose(c["bone"]); cw.append([bt * (c["a"] as Vector3), bt * (c["b"] as Vector3), float(c["r"]) + radius])
	var g_eff := (Vector3.DOWN - (head_g.basis * skel.get_bone_global_rest(parent_bone).basis.inverse() * Vector3.DOWN).normalized()) * gravity
	var keep := exp(-damping * dt); var keep_air := exp(-air * dt); var w := wind.length(); var wside := wind.normalized().cross(Vector3.UP) if w > 0.01 else Vector3.ZERO
	var sum := 0.0; var cnt := 0; dev_max = 0.0
	for c in chains:
		var bones: PackedInt32Array = c["bones"]; var nb := bones.size() - 1; var ph: float = c["ph"]
		var gust := 0.62 + 0.38 * sin(_wt * 1.7 + ph * 0.21) + 0.22 * sin(_wt * 4.3 + ph) + 0.12 * sin(_wt * 9.1 + ph * 2.3)
		var acc_w := wind * (wind_gain * gust) + wside * (w * wind_gain * 0.25 * sin(_wt * 6.1 + ph * 1.3))
		if not _ready:
			c["cur"].clear(); c["prev"].clear(); var p0: Vector3 = head_g * skel.get_bone_rest(bones[0]).origin
			for j in nb:
				p0 += head_g.basis * (c["dir"][j] as Vector3) * float(c["len"][j]); c["cur"].append(p0); c["prev"].append(p0)
		var hp: Vector3 = head_g * skel.get_bone_rest(bones[0]).origin; var pb := head_g.basis
		for j in nb:
			var b := bones[j]; var rb: Basis = head_g.basis * (c["rb"][j] as Basis)
			var ln: float = c["len"][j]; var dir_rest: Vector3 = head_g.basis * (c["dir"][j] as Vector3); var k := float(j) / maxf(1.0, nb - 1.0)
			var cur: Vector3 = c["cur"][j]; var prev: Vector3 = c["prev"][j]
			var nxt := cur + (dh + (cur - prev - dh) * keep) * keep_air + (dir_rest * lerpf(stiff_root, stiff_tip, k) + g_eff + acc_w) * (dt * dt)
			var dir := (nxt - hp).normalized()
			for cc in cw:                                             # препятствия
				var a: Vector3 = cc[0]; var ab: Vector3 = (cc[1] as Vector3) - a; var p := hp + dir * ln
				var tt := clampf((p - a).dot(ab) / maxf(ab.length_squared(), 1e-9), 0.0, 1.0); var q := a + ab * tt; var d := p.distance_to(q)
				if d < float(cc[2]) and d > 1e-6: dir = (q + (p - q) * (float(cc[2]) / d) - hp).normalized()
			var lim := deg_to_rad(lerpf(limit_root, limit_tip, k)); var ang := dir_rest.angle_to(dir)
			if ang > lim: dir = dir_rest.slerp(dir, lim / ang).normalized(); ang = lim
			nxt = hp + dir * ln
			c["prev"][j] = cur; c["cur"][j] = nxt
			var wb := Basis(Quaternion(dir_rest, dir)) * rb
			if last: skel.set_bone_pose_rotation(b, (pb.inverse() * wb).get_rotation_quaternion())
			if dbg and last and c == chains[0] and j < 2: print("   j%d hp %s cur %s nxt %s rest %s dir %s ang %.1f head %s" % [j, hp.snapped(Vector3.ONE * 0.001), cur.snapped(Vector3.ONE * 0.001), nxt.snapped(Vector3.ONE * 0.001), dir_rest.snapped(Vector3.ONE * 0.01), dir.snapped(Vector3.ONE * 0.01), rad_to_deg(ang), head_g.origin.snapped(Vector3.ONE * 0.001)])
			pb = wb; hp = nxt; sum += ang; cnt += 1
			if rad_to_deg(ang) > dev_max: dev_max = rad_to_deg(ang); dev_chain = chains.find(c) * 10 + j
	_ready = true; dev_avg = rad_to_deg(sum / maxf(1.0, cnt))
