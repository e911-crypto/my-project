class_name CatBody
extends Node3D
## Тело кошки: скелет, шерсть, глаза с щелевидным зрачком, уши, усы, хвост. Движения считаются здесь: шаг четырьмя лапами по очереди (рысью — наискось), лопатки ходят под шкурой,
## голова держится ровно, хвост — цепочка с запаздыванием, лежит на земле. Позы: сидит, лежит «буханкой», спит клубком, ест, умывается, потягивается, припадает перед прыжком. Частоты и углы — ОЦЕНКА.
const DIR := "res://assets/models/cats/"
const EYES := {"ryzhiy": [Vector3(0.58, 0.44, 0.12), Vector3(0.60, 0.34, 0.08)], "ryaba": [Vector3(0.44, 0.56, 0.14), Vector3(0.60, 0.52, 0.12)], "kotenok": [Vector3(0.34, 0.52, 0.72), Vector3(0.20, 0.36, 0.60)]}
var who := "ryaba"; var speed := 0.0; var turn := 0.0
var sit := 0.0; var loaf := 0.0; var curl := 0.0; var eat := 0.0; var groom := 0.0; var stretch := 0.0; var crouch := 0.0; var tuck := 1.0; var air := 0.0      # доли поз 0…1; air — в прыжке
var alert := 0.3; var tail_up := 0.0; var swish := 0.15; var pupil := 0.35; var squint := 0.0; var ears_back := 0.0; var mouth := 0.0; var wiggle := 0.0
var look := Vector2.ZERO; var free_look := true; var frozen := false; var ground := Callable()      # ground(x, z) → высота земли
var skel: Skeleton3D; var coat: FurCoat; var K := 1.0; var height := 0.24; var ph := 0.0
var _b := {}; var _t: PackedVector3Array = []; var _par: PackedInt32Array = []; var _q: Array = []; var _g: Array = []; var _meta := {}; var _rest := {}; var _nt := 9; var _td: Array = []; var _ta: PackedVector2Array = []; var _tv: PackedVector2Array = []
var _tm := 0.0; var _lk := Vector2.ZERO; var _lv := Vector2.ZERO; var _next := 0.0; var _bl := 3.0; var _ear := Vector2.ZERO; var _eart := 2.0; var _root := Vector3.ZERO; var _eye: ShaderMaterial; var _side := 1.0
var _pp := Vector3.ZERO; var _pv := Vector3.ZERO; var _sw := Vector3.ZERO; var _sv := Vector3.ZERO; var rng := RandomNumberGenerator.new(); var _mv := 0.0

func setup(name_: String) -> CatBody:
	who = name_; name = "Cat_" + name_; rng.seed = hash(name_); _tm = rng.randf() * 60.0; _side = 1.0 if rng.randf() < 0.5 else -1.0; return self
func _ready() -> void:
	var sc: Node = (load(DIR + who + ".glb") as PackedScene).instantiate(); add_child(sc); skel = sc.find_children("*", "Skeleton3D", true, false)[0]; _meta = JSON.parse_string(FileAccess.get_file_as_string(DIR + who + ".json")); K = float(_meta.k); _nt = int(_meta.tail)
	for i in skel.get_bone_count(): _b[skel.get_bone_name(i)] = i; _t.append(skel.get_bone_rest(i).origin); _par.append(skel.get_bone_parent(i)); _q.append(Quaternion.IDENTITY); _g.append(Transform3D())
	for n: String in _b: _rest[n] = skel.get_bone_global_rest(_b[n]).origin
	height = (_rest["scapL"] as Vector3).y
	for i in _nt: var a: Vector3 = _rest["tail%d" % i]; var e: Vector3 = _rest["tail%d" % (i + 1)] if i < _nt - 1 else a + (a - (_rest["tail%d" % (i - 1)] as Vector3)); _td.append(e - a); _ta.append(Vector2(asin(((e - a) as Vector3).normalized().y), 0)); _tv.append(Vector2.ZERO)
	var box := AABB(Vector3(-0.35, -0.12, -0.55), Vector3(0.7, 0.75, 1.0))
	for m: MeshInstance3D in sc.find_children("*", "MeshInstance3D", true, false):
		var nm := m.mesh.surface_get_material(0).resource_name; m.set_surface_override_material(0, _mat(nm)); m.custom_aabb = box; m.set_meta("rt", false); m.layers = 2; m.visibility_range_end = 90.0 if nm == "skin" else 30.0
		if nm in ["whisker", "lid", "claw", "tooth", "nose", "eye"]: m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	coat = FurCoat.new(); coat.full = 1.15 * K
	if coat.load_file(DIR + who + "_fur.bin", box): add_child(coat.node); coat.node.visibility_range_end = 90.0
	_pp = global_position; step(0.016)
func _mat(nm: String) -> Material:
	if nm == "eye": _eye = ShaderMaterial.new(); _eye.shader = load("res://shaders/cat_eye.gdshader"); _eye.set_shader_parameter("inner", EYES[who][0]); _eye.set_shader_parameter("outer", EYES[who][1]); return _eye
	if nm == "whisker": var w := ShaderMaterial.new(); w.shader = load("res://shaders/whisker.gdshader"); w.set_shader_parameter("half_w", 0.00013 * K); return w
	var m := StandardMaterial3D.new(); m.vertex_color_use_as_albedo = true; m.vertex_color_is_srgb = true; m.roughness = 0.68; m.metallic_specular = 0.3
	match nm:
		"nose": m.roughness = 0.34; m.metallic_specular = 0.5; m.subsurf_scatter_enabled = true; m.subsurf_scatter_strength = 0.25
		"ear": m.cull_mode = BaseMaterial3D.CULL_DISABLED; m.roughness = 0.6; m.backlight_enabled = true; m.backlight = Color(0.34, 0.12, 0.08)
		"lid": m.cull_mode = BaseMaterial3D.CULL_DISABLED; m.roughness = 0.38
		"claw", "tooth": m.roughness = 0.25
	return m

func _process(dt: float) -> void:
	if not frozen: step(dt)
## Сгиб спящей кошки клубком: тело лежит на боку, все позвонки гнутся вокруг мировой вертикали — клубок плоский, голова и лапы на земле
func _cv(a: float) -> Quaternion: var w := 1.12 * curl * _side; return Quaternion(Vector3(sin(w), cos(w), 0.0), a * curl * _side)
func _rx(a: float) -> Quaternion: return Quaternion(Vector3.RIGHT, a)
func _ry(a: float) -> Quaternion: return Quaternion(Vector3.UP, a)
func _rz(a: float) -> Quaternion: return Quaternion(Vector3.BACK, a)
func _set_q(n: String, q: Quaternion) -> void: _q[_b[n]] = q
func _fk(n: String) -> Transform3D:
	var i: int = _b[n]; var p := _par[i]; var g: Transform3D = (_fk(skel.get_bone_name(p)) if p >= 0 else Transform3D()) * Transform3D(Basis(_q[i]), _t[i] + (_root if n == "root" else Vector3.ZERO)); _g[i] = g; return g
func _frame(d: Vector3, pole: Vector3) -> Basis: var x := d.normalized(); var z := x.cross(pole).normalized(); return Basis(x, z.cross(x), z)
## Два звена до точки, сгиб — как в покое; hq — поворот последнего звена в осях тела
func _limb(up: String, lo: String, end: String, tgt: Vector3, hq: Quaternion) -> void:
	var ip := _par[_b[up]]; var P := _fk(skel.get_bone_name(ip)); var S0: Vector3 = _rest[up]; var E0: Vector3 = _rest[lo]; var W0: Vector3 = _rest[end]; var o := P * _t[_b[up]]; var la := S0.distance_to(E0); var lb := E0.distance_to(W0); var d := tgt - o; var D := clampf(d.length(), absf(la - lb) + 0.004 * K, (la + lb) * 0.997); d = d.normalized()
	var r0 := W0 - S0; var pole0 := (E0 - S0 - r0 * ((E0 - S0).dot(r0) / r0.length_squared())).normalized(); var pole := P.basis.orthonormalized() * pole0; pole = (pole - d * pole.dot(d)).normalized(); var ca := clampf((la * la + D * D - lb * lb) / (2.0 * la * D), -1.0, 1.0); var e := o + d * (la * ca) + pole * (la * sqrt(1.0 - ca * ca)); var w := o + d * D
	var Ga := _frame(e - o, pole) * _frame(E0 - S0, pole0).inverse(); var Gb := _frame(w - e, pole) * _frame(W0 - E0, pole0).inverse(); var Pb := P.basis.orthonormalized()
	_set_q(up, (Pb.inverse() * Ga).get_rotation_quaternion()); _set_q(lo, (Ga.inverse() * Gb).get_rotation_quaternion()); _set_q(end, (Gb.inverse() * Basis(hq)).get_rotation_quaternion())
func _n(t: float, s: float) -> float: return sin(t * 1.31 + s) * 0.5 + sin(t * 2.17 + s * 2.3) * 0.3 + sin(t * 3.71 + s * 4.1) * 0.2
func _gh(p: Vector3) -> float:      # земля под лапой относительно плоскости тела
	if not ground.is_valid() or not is_inside_tree(): return 0.0
	var w := global_transform * Vector3(p.x, 0, p.z); return clampf(float(ground.call(w.x, w.z)) - w.y, -0.06, 0.06)

func step(dt: float) -> void:
	dt = clampf(dt, 0.0, 0.05); _tm += dt; var m := K * 0.001; var act := 1.0 - curl; var mv := clampf(absf(speed) / 0.12 + absf(turn) * 0.35, 0.0, 1.0) * (1.0 - maxf(sit, maxf(loaf, curl))) * (1.0 - air); _mv = mv; var rest := maxf(sit, maxf(loaf, curl)); var run := smoothstep(0.9, 1.7, absf(speed) / sqrt(K))
	# взгляд
	if free_look and _tm > _next: _next = _tm + rng.randf_range(0.8, 5.5) * (1.4 - alert); look = Vector2(rng.randfn(0.0, 0.42), rng.randfn(-0.03, 0.14)) * (1.0 - 0.7 * maxf(mv, eat))
	_lv += ((look * act * (1.0 - eat) * (1.0 - groom) - _lk) * 150.0 - _lv * 22.0) * dt; _lk += _lv * dt
	# шаг: длина растёт со скоростью
	var str_ := (0.24 + 0.36 * absf(speed) / sqrt(maxf(K, 0.4))) * sqrt(maxf(K, 0.4)); ph += dt * (absf(speed) / str_ + absf(turn) * 0.30 * (1.0 - clampf(absf(speed) / 0.3, 0.0, 1.0))); var w1 := sin(ph * TAU); var c2 := cos(ph * TAU * 2.0); var br := sin(_tm * TAU * lerpf(0.55, 0.33, curl)) ; var up := sit
	var lick := fmod(_tm * 0.9, 9.0); var paw_l := groom * (1.0 if lick < 6.0 else 0.0); var lk1 := sin(_tm * TAU * 2.6) * groom; var lap := sin(_tm * TAU * 3.5) * eat; var wg := sin(_tm * TAU * 3.0) * wiggle
	# позвоночник: x — наклон, y — изгиб вбок
	_set_q("root", _rz(1.12 * curl * _side))
	_set_q("hips", _ry(w1 * 0.055 * mv + wg * 0.10 ) * _cv(0.34) * _rx(-1.12 * sit - 0.02 * loaf + 0.10 * eat + 0.12 * stretch - 0.10 * crouch - 0.22 * air) * _rz(cos(ph * TAU) * 0.035 * mv + 0.05 * loaf * _side))
	_set_q("spine1", _ry(-w1 * 0.05 * mv ) * _cv(0.50) * _rx(0.24 * sit + 0.05 * loaf + 0.05 * eat - 0.06 * stretch + 0.10 * crouch + 0.10 * run * c2)); _set_q("spine2", _ry(-w1 * 0.05 * mv ) * _cv(0.50) * _rx(0.25 * sit + 0.02 * loaf + 0.06 * eat + 0.16 * stretch + 0.06 * crouch + 0.10 * run * c2 + br * 0.004)); _set_q("chest", _ry(-w1 * 0.02 * mv ) * _cv(0.38) * _rx(0.16 * sit + 0.10 * eat + 0.22 * stretch - 0.06 * crouch + 0.10 * air) * _rz(-cos(ph * TAU) * 0.03 * mv))
	# шея и голова: на ходу голова ровная, корпус качается под ней
	var gn := 0.55 * groom; var nod := lk1 * 0.10
	_set_q("neck1", _ry(_lk.x * 0.30) * _cv(0.60) * _rx(-_lk.y * 0.25 - 0.12 * sit - 0.16 * loaf + 0.98 * eat - 0.55 * stretch + 0.10 * crouch + gn * 0.5 - 0.10 * alert + 0.14 * mv + 0.25 * run)); _set_q("neck2", _ry(_lk.x * 0.30) * _cv(0.60) * _rx(-_lk.y * 0.25 - 0.10 * sit - 0.12 * loaf + 0.42 * eat - 0.30 * stretch + 0.16 * crouch + gn * 0.6 - 0.06 * alert + 0.10 * mv + 0.15 * run))
	_set_q("head", _ry(_lk.x * 0.42 + w1 * 0.02 * mv) * _cv(0.52) * _rx(-_lk.y * 0.52 + 0.55 * sit + 0.24 * loaf - 0.55 * eat + 0.20 * stretch - 0.20 * crouch + gn * 0.5 + 0.14 * alert - 0.24 * mv - 0.36 * run + nod + lap * 0.05) * _rz(_lk.x * 0.10 + 0.22 * groom * _side)); _set_q("jaw", _rx(0.05 * absf(lk1) + 0.09 * (0.5 + 0.5 * lap) * eat + 0.62 * mouth))
	# уши, веки, усы, зрачок
	_eart -= dt
	if _eart < 0.0: _eart = rng.randf_range(0.8, 6.0); _ear = Vector2(rng.randf_range(-0.55, 0.12), rng.randf_range(-0.55, 0.12)) * (0.4 if rng.randf() < 0.6 else 1.0)
	_bl -= dt; var cl := 0.0
	if _bl < 0.0: cl = 1.0 - absf(_bl + 0.13) / 0.13; if _bl < -0.26: _bl = rng.randf_range(4.0, 16.0)
	cl = clampf(maxf(cl, maxf(squint, maxf(curl * 1.6, maxf(0.55 * loaf * (1.0 - alert), mouth * 0.8)))), 0.0, 1.0); var op: Array = _meta.lid_open
	for s: String in ["L", "R"]:
		var sg := 1.0 if s == "L" else -1.0; var er: float = _ear.x if s == "L" else _ear.y; var sm := minf(1.0, dt * 14.0); _set_q("ear" + s, Quaternion(_q[_b["ear" + s]]).slerp(_ry(sg * (0.10 * alert - er * 0.9 + 0.75 * ears_back)) * _rx(-0.10 * curl - 0.35 * ears_back) * _rz(-sg * (0.22 * curl + 0.45 * ears_back - 0.06 * alert)), sm))
		_set_q("whisk" + s, _ry(-sg * (0.16 * alert - 0.14 * curl))); var ax: Array = _meta.eye[s].axis; var a3 := Vector3(ax[0], ax[1], ax[2]); _set_q("lidu" + s, Quaternion(a3, float(op[0]) * cl)); _set_q("lidd" + s, Quaternion(a3, -float(op[1]) * cl))
	if _eye: _eye.set_shader_parameter("pupil", clampf(pupil + 0.25 * maxf(alert - 0.7, 0.0) + wiggle * 0.3, 0.0, 1.0))
	# высота и сдвиг корпуса
	var hy: float = (_rest["hips"] as Vector3).y; _root = Vector3(0, (absf(w1) * 5.0 - 3.0) * m * mv * (1.0 + run) - 26.0 * m * eat - 14.0 * m * stretch - 78.0 * m * crouch - 4.0 * m * mv, 0)
	_root.y = lerpf(_root.y, -(hy - 74.0 * m), sit); _root.z = lerpf(_root.z, -6.0 * m, sit); var lw := maxf(loaf, curl)
	if lw > 0.01:
		var keep := _root; _root = Vector3.ZERO; var lo := 1e9; var fat := 1.0 if who == "ryzhiy" else 0.0
		for q: Array in [["hips", Vector3(0, -24, 0), 40.0 + 16.0 * fat], ["spine1", Vector3(0, -45 - 14 * fat, 0), 40.0 + 24.0 * fat], ["spine2", Vector3(0, -46 - 8 * fat, 5), 42.0 + 18.0 * fat], ["chest", Vector3(0, -34, 14), 48.0 + 7.0 * fat], ["head", Vector3(0, -4, 30), 32.0]]:
			if q[0] == "head" and curl < 0.5: continue
			lo = minf(lo, (_fk(q[0]) * ((q[1] as Vector3) * m)).y - float(q[2]) * m)
		_root = keep.lerp(Vector3(0, -lo + 1.0 * m, 0), lw)
	# лапы
	for i in 4:
		var fore := i < 2; var s := "L" if i % 2 == 0 else "R"; var sg := 1.0 if s == "L" else -1.0; var n0: String = ("fing" if fore else "toes") + s; var n1: String = ("hand" if fore else "foot") + s; var r0: Vector3 = _rest[n0]; var r1: Vector3 = _rest[n1]
		var off: float = [0.25, 0.75, 0.0, 0.5][i]; var trot: float = [0.5, 1.0, 0.0, 0.5][i]; var u0 := fposmod(ph + lerpf(off, trot, run), 1.0); var duty := lerpf(0.66, 0.40, run); var A := minf(str_ * duty * 0.5, 0.115 * K); var tg := r0; var a := 0.0; var toe := 0.0
		if u0 < duty: var t := u0 / duty; tg.z += lerpf(A, -A, t) * mv; a = smoothstep(0.62, 1.0, t) * (0.75 if fore else 0.60) * mv; toe = -a
		else:
			var t := (u0 - duty) / (1.0 - duty); tg.z += lerpf(-A, A, smoothstep(0.0, 1.0, t)) * mv; tg.y += sin(pow(t, 0.8) * PI) * (30.0 + 18.0 * run) * m * mv; a = (lerpf(1.45, -0.25, smoothstep(0.15, 0.95, t)) if fore else lerpf(0.60, -0.05, t)) * mv * (sin(t * PI) * 0.7 + 0.3 * (1.0 - t)); toe = 0.35 * sin(t * PI) * mv
		tg.x = lerpf(tg.x, sg * 14.0 * m, 0.55 * mv)      # на ходу следы почти в одну линию
		tg.y += _gh(tg) * (1.0 - rest * 0.6)
		if fore:
			if sit > 0.0: tg = tg.lerp(Vector3(sg * 17.0 * m, r0.y + _gh(r0), r0.z - 44.0 * m), sit)
			if eat > 0.0: tg = tg.lerp(r0 + Vector3(sg * 4.0 * m, 0, 4.0 * m), eat)
			if stretch > 0.0: tg = tg.lerp(r0 + Vector3(0, 0, 105.0 * m), stretch); a = lerpf(a, -0.55, stretch); toe = lerpf(toe, 0.55, stretch)
			if crouch > 0.0: tg = tg.lerp(r0 + Vector3(0, 0, 18.0 * m), crouch); a = lerpf(a, -0.35, crouch); toe = lerpf(toe, 0.35, crouch)
			if air > 0.0: var C0 := _fk("chest"); tg = tg.lerp(C0 * (Vector3(sg * 22, 95, 215) * m - (_rest["chest"] as Vector3)), air); a = lerpf(a, -0.7, air); toe = lerpf(toe, 0.2, air)
			if loaf > 0.0: var f := Vector3(sg * lerpf(30.0, 21.0, tuck) * m, r0.y * lerpf(1.0, 1.5, tuck), (_rest["arm" + s] as Vector3).z + lerpf(96.0, 34.0, tuck) * m); tg = tg.lerp(f, loaf); a = lerpf(a, lerpf(-0.95, 2.2, tuck), loaf); toe = lerpf(toe, lerpf(0.95, 0.5, tuck), loaf)
			if groom > 0.0 and s == ("L" if _side > 0.0 else "R"):
				var Hd := _fk("head"); var gp := Hd * (Vector3(sg * 4.0, -14.0 + 3.0 * lk1, 92.0) * m) if lick < 6.0 else Hd * (Vector3(sg * (26.0 + 6.0 * sin(_tm * 7.0)), 22.0 + 20.0 * sin(_tm * 7.0), 52.0) * m); tg = tg.lerp(gp, groom); a = lerpf(a, -1.9 if lick < 6.0 else -2.3, groom); toe = lerpf(toe, 0.5, groom)
			if curl > 0.0: var C2 := _fk("chest"); tg = tg.lerp(C2 * (Vector3(sg * 15.0, 142.0, 122.0) * m - (_rest["chest"] as Vector3) + Vector3(0, (float(_rest["chest"].y) / m - 218.0) * m, 0)), curl); a = lerpf(a, 1.3, curl); toe = lerpf(toe, 0.4, curl)
		else:
			if sit > 0.0: tg = tg.lerp(Vector3(sg * 40.0 * m, r0.y, r0.z + 92.0 * m), sit); a = lerpf(a, -1.12, sit); toe = lerpf(toe, 1.12, sit)
			if loaf > 0.0: tg = tg.lerp(Vector3(sg * 52.0 * m, r0.y, r0.z + 78.0 * m), loaf); a = lerpf(a, -1.12, loaf); toe = lerpf(toe, 1.12, loaf)
			if crouch > 0.0: tg = tg.lerp(r0 + Vector3(0, 0, 40.0 * m + wg * 6.0 * m * sg), crouch); a = lerpf(a, -0.75, crouch); toe = lerpf(toe, 0.75, crouch)
			if air > 0.0: var H0 := _fk("hips"); tg = tg.lerp(H0 * (Vector3(sg * 26, 60, -245) * m - (_rest["hips"] as Vector3)), air); a = lerpf(a, 0.9, air); toe = lerpf(toe, 0.3, air)
			if curl > 0.0: var H2 := _fk("hips"); tg = tg.lerp(H2 * (Vector3(sg * 19.0, 126.0, -58.0) * m - (_rest["hips"] as Vector3) + Vector3(0, (float(_rest["hips"].y) / m - 216.0) * m, 0)), curl); a = lerpf(a, -1.0, curl); toe = lerpf(toe, 0.3, curl)
		var bq := Quaternion.IDENTITY.slerp(_fk("chest" if fore else "hips").basis.get_rotation_quaternion(), maxf(curl, air)); var hq := bq * _rx(a)
		if fore: _set_q("scap" + s, _rx(-(tg.z - r0.z) / (0.30 * K) * 0.55 * (1.0 - curl) * (1.0 - groom)))
		_limb(("arm" if fore else "thigh") + s, ("fore" if fore else "shin") + s, n1, tg + hq * (r1 - r0), hq); _set_q(n0, _rx(toe))
	_tail(dt, m)
	for i in _q.size(): skel.set_bone_pose_rotation(i, _q[i])
	skel.set_bone_pose_position(_b["root"], _t[_b["root"]] + _root); var bs := 1.0 + br * lerpf(0.010, 0.020, maxf(curl, loaf)); skel.set_bone_pose_scale(_b["spine2"], Vector3(bs, 1.0 + (bs - 1.0) * 0.8, 1.0)); skel.set_bone_pose_scale(_b["chest"], Vector3(1.0 / bs, 1.0 / (1.0 + (bs - 1.0) * 0.8), 1.0))
	_fur(dt)
## Хвост: у каждого звена свой угол подъёма и поворота, к кончику запаздывает сильнее; ниже земли не уходит
func _tail(dt: float, m: float) -> void:
	var H := _fk("hips"); var G := H; var wrap := maxf(sit, maxf(loaf, curl)); var P := H * _t[_b["tail0"]]
	for i in _nt:
		var s := float(i) / (_nt - 1); var hang := lerpf(-0.60, 0.25, smoothstep(0.35, 1.0, s)) - 0.35 * sin(PI * s * 0.8); var upa := lerpf(0.95, 1.50, minf(s * 3.0, 1.0)) - 0.9 * smoothstep(0.72, 1.0, s); var el := lerpf(hang, upa, tail_up); el = lerpf(el, -0.10, wrap); var ya := swish * (0.25 + 0.75 * s) * sin(_tm * lerpf(2.2, 6.5, clampf(swish, 0.0, 1.0)) - s * 2.4) + 0.12 * _n(_tm * 0.6, s) * s; ya += wrap * _side * lerpf(0.25, 2.75, smoothstep(0.0, 1.0, s)) * (1.0 - 2.0 * curl) + 0.34 * curl * _side; ya -= turn * 0.10 * s
		var a := _ta[i]; var v := _tv[i]; var kk := lerpf(90.0, 38.0, s); v += (Vector2(el - a.x, ya - a.y) * kk - v * 2.0 * sqrt(kk) * 0.72) * dt; a += v * dt; _ta[i] = a; _tv[i] = v
		var d := Vector3(-sin(a.y) * cos(a.x), sin(a.x), -cos(a.y) * cos(a.x)); var L: float = (_td[i] as Vector3).length(); var fl := (13.0 - 5.0 * s) * m; var y1 := P.y + d.y * L; if y1 < fl: d.y = clampf((fl - P.y) / L, -0.98, 0.98); var hz := sqrt(maxf(1.0 - d.y * d.y, 0.0)) / maxf(Vector2(d.x, d.z).length(), 0.001); d.x *= hz; d.z *= hz
		var r: Vector3 = (_td[i] as Vector3).normalized(); var yq := _ry(atan2(-d.x, -d.z)); var rd := yq * r; var g := Quaternion(rd, d.normalized()) * yq if rd.dot(d) > -0.999 else yq; _q[_b["tail%d" % i]] = G.basis.get_rotation_quaternion().inverse() * g; G = Transform3D(Basis(g), P); P += d * L
func _fur(dt: float) -> void:
	if coat == null or coat.node == null or not is_inside_tree(): return
	var c := get_viewport().get_camera_3d(); coat.node.visible = visible
	if c and c.global_position.distance_to(global_position) > 95.0: return
	var X := skel.global_transform; var L: Array[Projection] = []
	for n: String in _meta.bones: var i: int = _b[n]; L.append(Projection(X * skel.get_bone_global_pose(i) * skel.get_bone_global_rest(i).affine_inverse()))
	var p := global_position; var v := (p - _pp) / maxf(dt, 0.001); if v.length() > 8.0: v = Vector3.ZERO
	var ac := ((v - _pv) / maxf(dt, 0.001)).limit_length(14.0); _sv += (-ac * 0.16 - _sw * 700.0 - _sv * 24.0) * minf(dt, 0.02); _sw = (_sw + _sv * minf(dt, 0.02)).limit_length(0.004); _pp = p; _pv = v; coat.pose(L, _sw, p)
