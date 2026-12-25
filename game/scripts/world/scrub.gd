class_name Scrub
extends Node3D
## Кустарник и сухостой вокруг камеры: четыре слоя MultiMesh участками, как у SteppeGrass; место, густоту и рост считает scrub.gdshader по картам местности.
const LAYERS := [      # участок м, штук на участок, появление/исчезновение, ширина побега, куст, тень
	{"cell": 32.0, "n": 130, "ring": Vector4(-1.0, 0.0, 95.0, 120.0), "wide": 1.0, "shrub": 1.0, "shadow": true},
	{"cell": 96.0, "n": 900, "ring": Vector4(92.0, 118.0, 420.0, 540.0), "wide": 1.0, "shrub": 1.0, "shadow": false},
	{"cell": 16.0, "n": 420, "ring": Vector4(-1.0, 0.0, 50.0, 68.0), "wide": 1.0, "shrub": 0.0, "shadow": true},
	{"cell": 48.0, "n": 1100, "ring": Vector4(48.0, 67.0, 160.0, 215.0), "wide": 1.7, "shrub": 0.0, "shadow": false}]
var T: Terrain
var _l: Array[ScatterLayer] = []
var _t := 9.0
var _vc: Variant = null

func setup(t: Terrain) -> void:
	T = t; name = "Scrub"; var r := RandomNumberGenerator.new(); r.seed = 77123; var tris := 0
	for q in LAYERS.size():
		var A: Dictionary = LAYERS[q]; var m := ShaderMaterial.new(); m.shader = load("res://shaders/scrub.gdshader"); T.maps.bind(m); T.maps.mats.append(m)
		for s: String in ["lf_sdf", "nr_hole"]: m.set_shader_parameter(s, T.material.get_shader_parameter(s))
		m.set_shader_parameter("wide", A.wide); m.set_shader_parameter("shrub", A.shrub); m.set_shader_parameter("jitter", A.cell / sqrt(float(A.n)) * 0.9)
		var L := ScatterLayer.new(self, A, [0, 1, 2].map(func(_w: int) -> Mesh: return _shrub(r, 13, 3, 24) if q == 0 else (_shrub(r, 4, 0, 6, 6.0) if q == 1 else _weed(r, 7 if q == 2 else 4, q == 2))), m, 4 if A.shrub > 0.5 else 5, A.shadow); _l.append(L); tris += L.tris
	if VegMap.get_me() != null: VegMap.me.baked.connect(func() -> void: for L in _l: L.mat.set_shader_parameter("vm_b", VegMap.me.b))
	print("кусты и сухостой: граней вокруг камеры до ", tris)

## Куст: побеги веером от корня, ветки и мелкие листья по ним. big — во сколько раз крупнее лист у дальнего упрощённого куста
func _shrub(r: RandomNumberGenerator, stems: int, twigs: int, leaves: int, big := 1.0) -> ArrayMesh:
	var B := SteppeGrass._Ribbon.new()
	for b in stems:
		var a := (b + r.randf()) * TAU / stems; var out := Vector3(cos(a), 0.0, sin(a)); var h := r.randf_range(0.65, 1.25); var lean := r.randf_range(0.10, 0.80); var p0 := out * r.randf() * 0.10; var ax := PackedVector3Array()
		for s in 4: var t := s / 3.0; ax.append(p0 + out * lean * t * (0.55 + 0.45 * t) + Vector3(r.randfn(0.0, 0.03) * t, h * t * (1.0 - 0.18 * t * lean), r.randfn(0.0, 0.03) * t))
		B.line(ax if big < 2.0 else PackedVector3Array([ax[0], ax[3]]), 0.012 * (1.0 if big < 2.0 else 2.0), r.randf() * 0.99); var lines := [ax]
		for w in twigs:
			var t := r.randf_range(0.3, 0.85); var c := _at(ax, t); var d := (out * 0.5 + Vector3(r.randfn(0.0, 0.7), r.randf_range(0.2, 1.0), r.randfn(0.0, 0.7))).normalized() * r.randf_range(0.18, 0.42); var tw := PackedVector3Array([c, c + d]); B.line(tw, 0.007, r.randf() * 0.99); lines.append(tw)
		for f in leaves:
			var ln: PackedVector3Array = lines[r.randi() % lines.size()]; var c := _at(ln, r.randf_range(0.22 if ln == ax else 0.1, 1.0)) + Vector3(r.randfn(), r.randfn(), r.randfn()) * 0.035 * big
			var d := (Vector3(r.randfn(), r.randf_range(-0.2, 1.3), r.randfn())).normalized() * r.randf_range(0.045, 0.085) * big; B.line(PackedVector3Array([c, c + d]), r.randf_range(0.030, 0.050) * big, 1.0 + r.randf() * 0.99)
	return B.mesh()

## Бурьян: стебли разной длины врозь, часть поломана; веточки с мелкими листьями и метёлками, у корня розетка
func _weed(r: RandomNumberGenerator, stems: int, full: bool) -> ArrayMesh:
	var B := SteppeGrass._Ribbon.new()
	for b in stems:
		var a := r.randf() * TAU; var out := Vector3(cos(a), 0.0, sin(a)); var h := r.randf_range(0.22, 0.95); var lean := r.randf_range(0.03, 0.42) * h; var p0 := out * r.randf() * 0.16 + Vector3(r.randfn(0.0, 0.04), 0.0, r.randfn(0.0, 0.04)); var side := Vector3(out.z, 0.0, -out.x) * r.randfn(0.0, 0.07)
		var top := p0 + out * lean + side + Vector3(0.0, h, 0.0); if r.randf() < 0.16: top = p0 + out * (lean + h * 0.45) + Vector3(0.0, h * r.randf_range(0.25, 0.55), 0.0)      # сломан
		var ax := PackedVector3Array([p0, p0 + out * lean * 0.35 + side * 0.6 + Vector3(0.0, h * 0.52, 0.0), top]); B.line(ax, 0.0042, r.randf() * 0.99)
		for f in (4 if full else 1):
			var t := r.randf_range(0.35, 0.95); var c := _at(ax, t); var q := r.randf() * TAU; var d := (Vector3(cos(q), r.randf_range(0.5, 1.5), sin(q))).normalized() * h * r.randf_range(0.12, 0.30) * (1.25 - t * 0.6); B.line(PackedVector3Array([c, c + d]), 0.0028, r.randf() * 0.99, t)
			for g in (4 if full else 2): var e := c + d * r.randf_range(0.35, 1.0); var l := (d.normalized() + Vector3(r.randfn(0.0, 0.7), r.randfn(0.1, 0.6), r.randfn(0.0, 0.7))).normalized() * r.randf_range(0.018, 0.045); B.line(PackedVector3Array([e, e + l]), r.randf_range(0.006, 0.013) * (1.0 if full else 1.7), 1.0 + r.randf() * 0.99, clampf(t + 0.1, 0.0, 1.0))
		if full: for f in 2: var q := r.randf() * TAU; var d := Vector3(cos(q), r.randf_range(0.2, 0.9), sin(q)) * r.randf_range(0.06, 0.15); B.line(PackedVector3Array([p0, p0 + d]), r.randf_range(0.009, 0.018), 1.0 + r.randf() * 0.99, 0.2)
	return B.mesh()

func _at(l: PackedVector3Array, t: float) -> Vector3:
	var u := t * (l.size() - 1); var i := mini(int(u), l.size() - 2); return l[i].lerp(l[i + 1], u - i)

func _process(dt: float) -> void:
	var cam := get_viewport().get_camera_3d(); if cam == null: return
	var c := cam.global_position; var q := 2 if G.world == null or G.world.get("hud") == null else int(G.world.hud.settings.gfx); var alt := c.y - T.height_at(c.x, c.z); var nr: Variant = T.material.get_shader_parameter("nr_area")
	_t += dt; var vc: Variant = T.material.get_shader_parameter("veg_color"); var sync: bool = vc != null and (vc != _vc or _t > 1.0); if sync: _t = 0.0; _vc = vc
	var doy: float = G.date().month * 30.4 + G.date().day; var lk := smoothstep(105.0, 140.0, doy) * (1.0 - smoothstep(272.0, 305.0, doy)); var ly := smoothstep(238.0, 275.0, doy)      # листья: с конца апреля, желтеют с сентября, к ноябрю облетели
	for k in _l.size():
		var L := _l[k]; L.mat.set_shader_parameter("nr_area", nr)
		if sync:
			for s: String in ["veg_color", "veg_k"]: L.mat.set_shader_parameter(s, T.material.get_shader_parameter(s))
			L.mat.set_shader_parameter("leaf_k", lk); L.mat.set_shader_parameter("leaf_y", ly)
		L.tick(T, c, alt < L.rad * 0.9 and (q == 2 or (q == 1 and (k == 0 or k == 2))))
