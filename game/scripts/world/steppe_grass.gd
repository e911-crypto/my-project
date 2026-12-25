class_name SteppeGrass
extends Node3D
## Трава и полынь степи вокруг камеры: четыре слоя MultiMesh участками. Участки — одни и те же узлы, их переставляют вслед за камерой, место каждого
## кустика, рост и цвет считает шейдер по картам местности (steppe_grass.gdshader), поэтому на процессор нагрузки почти нет.

const LAYERS := [      # участок м, кустиков на участок, появление/исчезновение, ширина стебля, полынь, стеблей в кустике, звеньев, разброс м
	{"cell": 8.0, "n": 1000, "ring": Vector4(-1.0, 0.0, 15.0, 21.0), "wide": 1.0, "sage": 0.0, "tuft": [21, 3, 0.13]},
	{"cell": 16.0, "n": 1250, "ring": Vector4(13.0, 19.0, 48.0, 62.0), "wide": 1.6, "sage": 0.0, "tuft": [12, 2, 0.22]},
	{"cell": 32.0, "n": 900, "ring": Vector4(44.0, 58.0, 115.0, 150.0), "wide": 3.4, "sage": 0.0, "tuft": [9, 2, 0.42]},
	{"cell": 96.0, "n": 1500, "ring": Vector4(105.0, 145.0, 270.0, 340.0), "wide": 8.0, "sage": 0.0, "tuft": [7, 1, 1.0]},
	{"cell": 16.0, "n": 200, "ring": Vector4(-1.0, 0.0, 48.0, 62.0), "wide": 1.0, "sage": 1.0, "tuft": []}]
var T: Terrain
var _l: Array[ScatterLayer] = []
var _t := 9.0
var _vc: Variant = null      # цвет степи, уже переданный траве

func setup(t: Terrain) -> void:
	T = t; name = "SteppeGrass"; var r := RandomNumberGenerator.new(); r.seed = 5151; var tris := 0
	for A: Dictionary in LAYERS:
		var m := ShaderMaterial.new(); m.shader = load("res://shaders/steppe_grass.gdshader"); T.maps.bind(m); T.maps.mats.append(m); m.set_shader_parameter("lf_sdf", T.material.get_shader_parameter("lf_sdf"))
		m.set_shader_parameter("wide", A.wide); m.set_shader_parameter("sage", A.sage); m.set_shader_parameter("jitter", A.cell / sqrt(float(A.n)) * 0.9)
		var L := ScatterLayer.new(self, A, [_sage(r)] if A.sage > 0.5 else [_tuft(r, A.tuft[0], A.tuft[1], A.tuft[2])], m, 1 if A.sage > 0.5 else 0, float(A.ring.w) < 25.0 or A.sage > 0.5); _l.append(L); tris += L.tris
	if VegMap.get_me() != null: VegMap.me.baked.connect(func() -> void: for L in _l: L.mat.set_shader_parameter("vm_a", VegMap.me.a))
	print("трава: граней вокруг камеры до ", tris)

## Кустик: стебли расходятся от основания и поникают. seg — звеньев в стебле, rad — разброс основания, м
func _tuft(r: RandomNumberGenerator, blades: int, seg: int, rad: float) -> ArrayMesh:
	var B := _Ribbon.new()
	for b in blades:
		var a := r.randf() * TAU; var out := Vector3(cos(a), 0.0, sin(a)); var p0 := out * rad * sqrt(r.randf()) + Vector3(r.randfn(0.0, 0.01), 0.0, r.randfn(0.0, 0.01))
		var low := b % 3 != 0; var h := r.randf_range(0.06, 0.17) if low else r.randf_range(0.15, 0.36); var lean := r.randf_range(0.15, 0.95 if low else 0.65) * h; var pts := PackedVector3Array()      # подсед и генеративные стебли
		var sg := mini(seg, 2) if low else seg
		for s in sg + 1: var t := float(s) / sg; pts.append(p0 + out * lean * t * t + Vector3(0.0, h * (t - 0.18 * t * t * lean / h), 0.0))
		B.line(pts, r.randf_range(0.004, 0.0085), r.randf())
	return B.mesh()

## Полынь: ветвистый полукустик, на побегах мелкие узкие листья
func _sage(r: RandomNumberGenerator) -> ArrayMesh:
	var B := _Ribbon.new()
	for b in 11:
		var a := r.randf() * TAU; var out := Vector3(cos(a), 0.0, sin(a)); var h := r.randf_range(0.20, 0.42); var lean := r.randf_range(0.05, 0.22); var pts := PackedVector3Array()
		for s in 3: var t := s / 2.0; pts.append(out * (0.02 + lean * t) + Vector3(0.0, h * t, 0.0))
		B.line(pts, 0.007, r.randf())
		for f in 7:
			var t := r.randf_range(0.25, 1.0); var c := pts[0].lerp(pts[2], t); var d := (Vector3(r.randfn(), r.randf_range(0.2, 1.4), r.randfn())).normalized() * r.randf_range(0.03, 0.07)
			B.line(PackedVector3Array([c, c + d]), r.randf_range(0.010, 0.018), r.randf(), t)
	return B.mesh()

class _Ribbon:
	var v := PackedVector3Array(); var n := PackedVector3Array(); var u := PackedVector2Array(); var u2 := PackedVector2Array(); var ix := PackedInt32Array()
	func line(p: PackedVector3Array, w: float, rnd: float, t0 := -1.0) -> void:
		var o := v.size(); var c := p.size()
		for i in c:
			var t := float(i) / (c - 1) if t0 < 0.0 else t0; var d := (p[mini(i + 1, c - 1)] - p[maxi(i - 1, 0)]).normalized()
			for sd: float in ([0.0] if i == c - 1 else [-1.0, 1.0]): v.append(p[i]); n.append(d); u.append(Vector2(sd, t)); u2.append(Vector2(w, rnd))      # кончик — одна вершина
			if i > 0:
				var k := o + (i - 1) * 2; ix.append_array([k, k + 1, k + 2])
				if i < c - 1: ix.append_array([k + 1, k + 3, k + 2])
	func mesh() -> ArrayMesh:
		var a := []; a.resize(Mesh.ARRAY_MAX); a[Mesh.ARRAY_VERTEX] = v; a[Mesh.ARRAY_NORMAL] = n; a[Mesh.ARRAY_TEX_UV] = u; a[Mesh.ARRAY_TEX_UV2] = u2; a[Mesh.ARRAY_INDEX] = ix
		var m := ArrayMesh.new(); m.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, a); return m

func _process(dt: float) -> void:
	var cam := get_viewport().get_camera_3d(); if cam == null: return
	var c := cam.global_position; var q := 2 if G.world == null or G.world.get("hud") == null else int(G.world.hud.settings.gfx); var alt := c.y - T.height_at(c.x, c.z)
	_t += dt; var vc: Variant = T.material.get_shader_parameter("veg_color")
	var sync: bool = vc != null and (vc != _vc or _t > 1.0); if sync: _t = 0.0; _vc = vc
	for k in _l.size():
		var L := _l[k]; L.mat.set_shader_parameter("nr_area", T.material.get_shader_parameter("nr_area"))
		if sync: for s: String in ["veg_color", "veg_k"]: L.mat.set_shader_parameter(s, T.material.get_shader_parameter(s))      # сезон — от EnvironmentCtrl
		L.tick(T, c, alt < L.rad * 0.9 and (q == 2 or (q == 1 and k != 2 and k != 3)))
