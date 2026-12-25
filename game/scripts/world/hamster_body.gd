class_name HamsterBody
extends Node3D
## Тело Свинёнка: шкурка со скелетом, 170 тыс. волосков, усы, веки. Движения считаются здесь: шаг с постановкой лап (рысью, наискось), дыхание, принюхивание,
## усы, моргание, уши, поза «столбиком», еда с семечком в лапках, сон клубком. Частоты: дыхание 35–135/мин, принюхивание 4–12 Гц, жевание 4–6 Гц (источники — docs/WORLD_QUALITY.md), остальное — ОЦЕНКА.
const DIR := "res://assets/models/hamster/"
const FEET := ["handL", "handR", "footL", "footR"]
var _str := 0.050                     # длина шага, м: на бегу шире
var carry := true                     # семечко в лапках, когда ест
var speed := 0.0                      # м/с по земле
var turn := 0.0                       # рад/с
var sleep := 0.0; var eat := 0.0; var rear := 0.0      # доли поз 0…1
var alert := 0.3                      # возбуждение: частота дыхания и принюхивания
var look := Vector2.ZERO              # куда смотрит: вправо-влево, вверх-вниз, рад
var free_look := true
var skel: Skeleton3D; var fur: MultiMeshInstance3D; var fmat: ShaderMaterial; var seed_node: Node3D
var _b := {}; var _t: PackedVector3Array = []; var _par: PackedInt32Array = []; var _q: Array = []; var _g: Array = []; var _meta := {}; var _rest := {}
var _tm := 0.0; var _ph := 0.0; var _lk := Vector2.ZERO; var _lv := Vector2.ZERO; var _lw := Vector2.ZERO; var _next := 0.0; var _bl := 4.0; var _sn := 0.0; var _snt := 0.0; var _ear := Vector2.ZERO; var _eart := 2.0
var _pp := Vector3.ZERO; var _pv := Vector3.ZERO; var _sw := Vector3.ZERO; var _sv := Vector3.ZERO; var _n := 0; var rng := RandomNumberGenerator.new(); var frozen := false

func _ready() -> void:
	rng.seed = 41; var sc: Node = (load(DIR + "svinenok.glb") as PackedScene).instantiate(); add_child(sc); skel = sc.find_children("*", "Skeleton3D", true, false)[0]
	_meta = JSON.parse_string(FileAccess.get_file_as_string(DIR + "svinenok.json"))
	for i in skel.get_bone_count(): _b[skel.get_bone_name(i)] = i; _t.append(skel.get_bone_rest(i).origin); _par.append(skel.get_bone_parent(i)); _q.append(Quaternion.IDENTITY); _g.append(Transform3D())
	for n: String in _b: var i: int = _b[n]; _rest[n] = skel.get_bone_global_rest(i).origin
	for m: MeshInstance3D in sc.find_children("*", "MeshInstance3D", true, false):
		var nm := m.mesh.surface_get_material(0).resource_name; m.set_surface_override_material(0, _mat(nm)); m.custom_aabb = AABB(Vector3(-0.09, -0.03, -0.09), Vector3(0.18, 0.18, 0.18)); m.set_meta("rt", false); m.layers = 2
		if nm == "seed": seed_node = m; m.visible = false
		if nm in ["whisker", "lid", "claw", "tooth"]: m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	_make_fur(); _pp = global_position; step(0.016)
func _mat(nm: String) -> Material:
	if nm == "eye": var e := ShaderMaterial.new(); e.shader = load("res://shaders/animal_eye.gdshader"); return e
	if nm == "whisker": var w := ShaderMaterial.new(); w.shader = load("res://shaders/whisker.gdshader"); return w
	var m := StandardMaterial3D.new(); m.vertex_color_use_as_albedo = true; m.vertex_color_is_srgb = true; m.roughness = 0.62; m.metallic_specular = 0.35
	match nm:
		"nose": m.roughness = 0.30; m.metallic_specular = 0.5; m.subsurf_scatter_enabled = true; m.subsurf_scatter_strength = 0.35
		"paw": m.roughness = 0.48; m.subsurf_scatter_enabled = true; m.subsurf_scatter_strength = 0.35
		"ear": m.cull_mode = BaseMaterial3D.CULL_DISABLED; m.roughness = 0.6; m.backlight_enabled = true; m.backlight = Color(0.30, 0.10, 0.07)
		"lid": m.cull_mode = BaseMaterial3D.CULL_DISABLED; m.roughness = 0.35
		"claw": m.roughness = 0.25; m.backlight_enabled = true; m.backlight = Color(0.3, 0.22, 0.18)
		"tooth": m.roughness = 0.2
		"seed": m.roughness = 0.45
	return m
func _make_fur() -> void:
	var f := FileAccess.open(DIR + "svinenok_fur.bin", FileAccess.READ)
	if f == null: push_warning("нет шерсти хомяка"); return
	var N := f.get_32(); var tw := f.get_32(); var ha := f.get_32(); var hb := f.get_32(); var sz := f.get_32(); var raw := f.get_buffer(f.get_length() - 20).decompress(sz, FileAccess.COMPRESSION_DEFLATE); var na := tw * ha * 8; _n = N
	fmat = ShaderMaterial.new(); fmat.shader = load("res://shaders/fur_strand.gdshader"); fmat.set_shader_parameter("fa", ImageTexture.create_from_image(Image.create_from_data(tw, ha, false, Image.FORMAT_RGBAH, raw.slice(0, na)))); fmat.set_shader_parameter("fb", ImageTexture.create_from_image(Image.create_from_data(tw, hb, false, Image.FORMAT_RGBA8, raw.slice(na))))
	var v := PackedVector3Array(); var ix := PackedInt32Array(); var SEG := 4
	for k in SEG: v.append(Vector3(1, float(k) / SEG, 0)); v.append(Vector3(-1, float(k) / SEG, 0))
	v.append(Vector3(0, 1, 0))
	for k in SEG - 1: ix.append_array([2 * k, 2 * k + 1, 2 * k + 2, 2 * k + 1, 2 * k + 3, 2 * k + 2])
	ix.append_array([2 * SEG - 2, 2 * SEG - 1, 2 * SEG]); var nr := PackedVector3Array(); nr.resize(v.size()); nr.fill(Vector3.UP); var ar := []; ar.resize(Mesh.ARRAY_MAX); ar[Mesh.ARRAY_VERTEX] = v; ar[Mesh.ARRAY_NORMAL] = nr; ar[Mesh.ARRAY_INDEX] = ix
	var am := ArrayMesh.new(); am.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, ar); var mm := MultiMesh.new(); mm.transform_format = MultiMesh.TRANSFORM_3D; mm.mesh = am; mm.instance_count = N
	fur = MultiMeshInstance3D.new(); fur.multimesh = mm; fur.material_override = fmat; fur.custom_aabb = AABB(Vector3(-0.09, -0.03, -0.09), Vector3(0.18, 0.18, 0.18)); fur.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF; fur.set_meta("rt", false); fur.layers = 2; add_child(fur)

func _process(dt: float) -> void:
	if not frozen: step(dt)
func _rx(a: float) -> Quaternion: return Quaternion(Vector3.RIGHT, a)
func _ry(a: float) -> Quaternion: return Quaternion(Vector3.UP, a)
func _rz(a: float) -> Quaternion: return Quaternion(Vector3.BACK, a)
func _set_q(n: String, q: Quaternion) -> void: _q[_b[n]] = q
func _fk(n: String) -> Transform3D:
	var i: int = _b[n]; var p := _par[i]; var g: Transform3D = (_fk(skel.get_bone_name(p)) if p >= 0 else Transform3D()) * Transform3D(Basis(_q[i]), _t[i] + (_root if n == "root" else Vector3.ZERO)); _g[i] = g; return g
var _root := Vector3.ZERO
func _frame(d: Vector3, pole: Vector3) -> Basis:
	var x := d.normalized(); var z := x.cross(pole).normalized(); return Basis(x, z.cross(x), z)
## Лапа ставится в точку: два звена, сгиб в ту же сторону, что в покое. hq — поворот кисти в осях тела
func _limb(up: String, lo: String, end: String, tgt: Vector3, hq: Quaternion) -> void:
	var ip := _par[_b[up]]; var P := _fk(skel.get_bone_name(ip)); var S0: Vector3 = _rest[up]; var E0: Vector3 = _rest[lo]; var W0: Vector3 = _rest[end]; var o := P * _t[_b[up]]; var la := S0.distance_to(E0); var lb := E0.distance_to(W0); var d := tgt - o; var D := clampf(d.length(), absf(la - lb) + 0.0004, (la + lb) * 0.998); d = d.normalized()
	var r0 := W0 - S0; var pole0 := (E0 - S0 - r0 * ((E0 - S0).dot(r0) / r0.length_squared())).normalized(); var pole := P.basis.orthonormalized() * pole0; pole = (pole - d * pole.dot(d)).normalized(); var ca := clampf((la * la + D * D - lb * lb) / (2.0 * la * D), -1.0, 1.0); var e := o + d * (la * ca) + pole * (la * sqrt(1.0 - ca * ca)); var w := o + d * D
	var Ga := _frame(e - o, pole) * _frame(E0 - S0, pole0).inverse(); var Gb := _frame(w - e, pole) * _frame(W0 - E0, pole0).inverse(); var Pb := P.basis.orthonormalized()
	_set_q(up, (Pb.inverse() * Ga).get_rotation_quaternion()); _set_q(lo, (Ga.inverse() * Gb).get_rotation_quaternion()); _set_q(end, (Gb.inverse() * Basis(hq)).get_rotation_quaternion())
func _noise(t: float, s: float) -> float: return sin(t * 1.31 + s) * 0.5 + sin(t * 2.17 + s * 2.3) * 0.3 + sin(t * 3.71 + s * 4.1) * 0.2

func step(dt: float) -> void:
	dt = clampf(dt, 0.0, 0.05); _tm += dt; var act := 1.0 - sleep; var mv := clampf(absf(speed) / 0.05 + absf(turn) * 0.25, 0.0, 1.0); var up := maxf(eat, rear)
	# взгляд: резкие короткие повороты головы, между ними — почти неподвижно
	if free_look and _tm > _next: _next = _tm + rng.randf_range(0.35, 2.6) * (1.0 - 0.4 * alert); look = Vector2(rng.randfn(0.0, 0.34), rng.randfn(-0.02, 0.16)) * (1.0 - 0.65 * maxf(mv, eat)); _snt = rng.randf_range(0.5, 1.6) if rng.randf() < 0.75 else 0.0
	_lv += ((look * act - _lk) * 260.0 - _lv * 27.0) * dt; _lk += _lv * dt; _snt -= dt; _sn = move_toward(_sn, 1.0 if (_snt > 0.0 or alert > 0.8) and sleep < 0.5 else 0.08 * act, dt * 5.0)
	var fr := lerpf(lerpf(1.3, 0.75, sleep), 2.2, alert * act); var br := sin(_tm * TAU * fr); var sf := lerpf(6.0, 9.0, alert); var sn := sin(_tm * TAU * sf) * _sn
	# позвоночник
	var hun := (1.0 - mv) * (1.0 - up) * act; _str = 0.045 + 0.12 * absf(speed); _ph += dt * (absf(speed) / _str + absf(turn) * 0.35); var w1 := sin(_ph * TAU); var bob := sin(_ph * TAU * 2.0) * 0.0009 * mv
	_set_q("root", _rz(0.16 * sleep)); _set_q("hips", _ry(w1 * 0.05 * mv) * _rx(-0.80 * eat - 1.0 * rear + 0.16 * sleep - 0.24 * hun)); _set_q("spine", _ry(-w1 * 0.04 * mv + 0.25 * sleep) * _rx(0.22 * eat - 0.10 * rear + 0.42 * sleep + 0.26 * hun + br * 0.006)); _set_q("chest", _ry(-w1 * 0.05 * mv + 0.25 * sleep) * _rx(0.24 * eat - 0.02 * rear + 0.52 * sleep + 0.20 * hun))
	_set_q("neck", _ry(_lk.x * 0.45 + 0.20 * sleep) * _rx(-_lk.y * 0.45 + 0.14 * eat + 0.42 * rear + 0.50 * sleep - 0.08 * hun)); _set_q("head", _ry(_lk.x * 0.55 + w1 * 0.05 * mv + 0.12 * sleep) * _rx(-_lk.y * 0.55 + 0.30 * eat + 0.42 * rear + 0.42 * sleep - 0.12 * hun + sn * 0.012) * _rz(_lk.x * 0.12)); _set_q("tail", _rx(0.25 * up) * _ry(w1 * 0.2 * mv))
	var chew := (0.5 + 0.5 * sin(_tm * TAU * 5.0)) * eat * (1.0 if fmod(_tm, 5.2) < 4.2 else 0.0); _set_q("jaw", _rx(0.03 + 0.17 * chew)); _set_q("nose", _rx(sn * 0.10) * _ry(sin(_tm * 31.0) * 0.04 * _sn))
	# уши, усы, веки
	_eart -= dt
	if _eart < 0.0: _eart = rng.randf_range(0.6, 4.0); _ear = Vector2(rng.randf_range(-0.22, 0.12), rng.randf_range(-0.22, 0.12))
	_bl -= dt; var cl := 0.0
	if _bl < 0.0: cl = 1.0 - absf(_bl + 0.09) / 0.09; if _bl < -0.18: _bl = rng.randf_range(7.0, 22.0)
	cl = clampf(maxf(cl, maxf(sleep * 1.4, chew * 0.10)), 0.0, 1.0); var op := float(_meta.lid_open)
	for s: String in ["L", "R"]:
		var sg := 1.0 if s == "L" else -1.0; var er: float = _ear.x if s == "L" else _ear.y; _set_q("ear" + s, Quaternion(_q[_b["ear" + s]]).slerp(_ry(sg * (er + 0.1 * mv)) * _rx(-0.12 * mv - 0.95 * sleep + er * 0.4) * _rz(-sg * 0.30 * sleep), minf(1.0, dt * 16.0)))
		_set_q("whisk" + s, _ry(sg * (0.10 * sin(_tm * TAU * sf + (0.4 if s == "L" else 0.0)) * _sn - 0.10 * _sn + 0.30 * sleep)) * _rx(0.05 * sn)); var ax: Array = _meta.eye[s].axis; var a3 := Vector3(ax[0], ax[1], ax[2]); _set_q("lidu" + s, Quaternion(a3, op * cl)); _set_q("lidd" + s, Quaternion(a3, -op * 0.92 * cl))
	# опора: ниже всего лежащая часть тела касается пола; при ходьбе высоту держат лапы
	_root = Vector3(0, bob - 0.0010 * mv, 0); var lowk := maxf(maxf(eat, rear) * 0.8, sleep)
	if lowk > 0.01:
		_root = Vector3.ZERO; var lo := 1e9
		for q: Array in [["hips", Vector3(0, -0.0005, -0.001), 0.0190], ["hips", Vector3(0.0134, -0.0082, 0.0005), 0.0112], ["hips", Vector3(-0.0134, -0.0082, 0.0005), 0.0112], ["spine", Vector3(0, -0.0012, 0.002), 0.0180], ["chest", Vector3(0, -0.0021, 0.003), 0.0160], ["head", Vector3(0, 0.0, 0.006), 0.0125], ["head", Vector3(0, -0.003, 0.017), 0.0065]]: lo = minf(lo, (_fk(q[0]) * (q[1] as Vector3)).y - float(q[2]))
		_root = Vector3(0, lerpf(bob, 0.0006 - lo, lowk), 0)
	for i in 4:
		var n: String = FEET[i]; var fore := i < 2; var s := "L" if i % 2 == 0 else "R"; var sg := 1.0 if s == "L" else -1.0; var r0: Vector3 = _rest[n]; var ph := fposmod(_ph + (0.0 if i in [0, 3] else 0.5), 1.0); var duty := lerpf(0.60, 0.38, clampf(absf(speed) / 0.5, 0.0, 1.0)); var A := minf(_str * duty * 0.5, 0.017); var tg := r0 + Vector3(0, 0, (-0.0035 if fore else 0.0050) * hun); var hq := Quaternion.IDENTITY
		if ph < duty: tg.z += lerpf(A, -A, ph / duty) * mv; hq = _rx(smoothstep(0.75, 1.0, ph / duty) * 0.55 * mv)
		else: var u := (ph - duty) / (1.0 - duty); tg.z += lerpf(-A, A, smoothstep(0.0, 1.0, u)) * mv; tg.y += sin(u * PI) * 0.0055 * mv; hq = _rx(lerpf(0.55, -0.15, u) * sin(u * PI) * mv)
		if fore and up > 0.001:
			var H := _fk("head"); var C := _fk("chest"); var cq := C.basis.get_rotation_quaternion(); var hh := H.basis.get_rotation_quaternion()
			var e_t := H * (Vector3(sg * 0.0038, 0.0150, 0.0425) - (_rest["head"] as Vector3) + Vector3(0, 0.0010 * chew + 0.0005 * _noise(_tm * 5.0, i), 0)); var r_t := C * (Vector3(sg * 0.0068, 0.0110, 0.0270 + 0.0010 * _noise(_tm * 1.3, i)) - (_rest["chest"] as Vector3))
			tg = tg.lerp(e_t if eat >= rear else r_t, smoothstep(0.0, 1.0, up)); hq = hq.slerp((hh * _rx(-0.75) * _rz(sg * 0.9)) if eat >= rear else (cq * _rx(0.95)), up)
		if sleep > 0.001: var C2 := _fk("chest" if fore else "hips"); tg = tg.lerp(C2 * ((Vector3(sg * 0.0065, 0.0115, 0.0205) if fore else Vector3(sg * 0.0125, 0.0060, -0.0120)) - (_rest["chest" if fore else "hips"] as Vector3)), sleep); hq = hq.slerp(C2.basis.get_rotation_quaternion() * _rx(0.5), sleep)
		if fore: _limb("arm" + s, "fore" + s, n, tg, hq); _set_q("fing" + s, _rx(0.75 * eat + 0.55 * rear + 0.5 * sleep))
		else: _limb("thigh" + s, "shin" + s, n, tg, hq); _set_q("toes" + s, _rx(-0.45 * smoothstep(0.7, 1.0, ph / duty) * mv if ph < duty else 0.2 * mv))
	for i in _q.size(): skel.set_bone_pose_rotation(i, _q[i])
	skel.set_bone_pose_position(_b["root"], _t[_b["root"]] + _root); var bs := 1.0 + br * lerpf(0.010, 0.022, sleep); skel.set_bone_pose_scale(_b["spine"], Vector3(bs, 1.0 + (bs - 1.0) * 0.7, 1.0)); skel.set_bone_pose_scale(_b["chest"], Vector3(1.0 / bs, 1.0 / (1.0 + (bs - 1.0) * 0.7), 1.0))
	if seed_node: seed_node.visible = carry and eat > 0.6
	_fur_up(dt)
func _fur_up(dt: float) -> void:
	if fmat == null or not is_inside_tree(): return
	var X := skel.global_transform; var L: Array[Projection] = []
	for n: String in _meta.bones: var i: int = _b[n]; L.append(Projection(X * skel.get_bone_global_pose(i) * skel.get_bone_global_rest(i).affine_inverse()))      # порядок костей — как в файле шерсти, у скелета он другой
	L.resize(64); fmat.set_shader_parameter("bones", L); var p := global_position; var v := (p - _pp) / maxf(dt, 0.001); if v.length() > 3.0: v = Vector3.ZERO
	var ac := ((v - _pv) / maxf(dt, 0.001)).limit_length(12.0); _sv += (-ac * 0.10 - _sw * 900.0 - _sv * 26.0) * minf(dt, 0.02); _sw = (_sw + _sv * minf(dt, 0.02)).limit_length(0.0016); _pp = p; _pv = v; fmat.set_shader_parameter("sway", _sw)
	var c := get_viewport().get_camera_3d(); var d := c.global_position.distance_to(p) * tan(deg_to_rad(c.fov) * 0.5) if c else 0.3; var k := clampf(0.42 / maxf(d, 0.05), 0.02, 1.0); fur.multimesh.visible_instance_count = int(_n * k); fmat.set_shader_parameter("wide", minf(1.0 / k, 5.0))      # издали волосков меньше, но они шире
