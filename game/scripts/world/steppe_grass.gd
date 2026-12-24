class_name SteppeGrass
extends Node3D
## Трава и полынь степи вокруг камеры: четыре слоя MultiMesh участками. Участки — одни и те же узлы, их переставляют вслед за камерой, место каждого
## кустика, рост и цвет считает шейдер по картам местности (steppe_grass.gdshader), поэтому на процессор нагрузки почти нет.

const LAYERS := [      # участок м, рядов кустиков, появление/исчезновение, ширина стебля, полынь
	{"cell": 8.0, "n": 26, "ring": Vector4(0.0, 0.1, 17.0, 23.0), "wide": 1.0, "sage": 0.0},
	{"cell": 16.0, "n": 31, "ring": Vector4(15.0, 21.0, 52.0, 66.0), "wide": 1.6, "sage": 0.0},
	{"cell": 32.0, "n": 18, "ring": Vector4(48.0, 62.0, 120.0, 155.0), "wide": 3.4, "sage": 0.0},
	{"cell": 16.0, "n": 7, "ring": Vector4(0.0, 0.1, 48.0, 62.0), "wide": 1.0, "sage": 1.0}]
var T: Terrain
var tris := 0              # граней во всех участках (на экране — около трети)
var _l := []
var _t := 9.0

func setup(t: Terrain) -> void:
	T = t; name = "SteppeGrass"; var sh: Shader = load("res://shaders/steppe_grass.gdshader"); var r := RandomNumberGenerator.new(); r.seed = 5151; var nodes := 0
	for q in LAYERS.size():
		var A: Dictionary = LAYERS[q]; var m := ShaderMaterial.new(); m.shader = sh; T.maps.bind(m); m.set_shader_parameter("lf_sdf", T.material.get_shader_parameter("lf_sdf"))
		var st: float = A.cell / A.n; m.set_shader_parameter("ring", A.ring); m.set_shader_parameter("wide", A.wide); m.set_shader_parameter("sage", A.sage); m.set_shader_parameter("jitter", st * 1.5)
		var mesh: ArrayMesh = _sage(r) if A.sage > 0.5 else _tuft(r, [13, 8, 8][q], [3, 2, 2][q], [0.16, 0.24, 0.42][q])
		var mm := MultiMesh.new(); mm.transform_format = MultiMesh.TRANSFORM_3D; mm.mesh = mesh; mm.instance_count = int(A.n) * int(A.n)
		for k in mm.instance_count: mm.set_instance_transform(k, Transform3D(Basis.IDENTITY, Vector3((k % int(A.n) + 0.5) * st, 0.0, (k / int(A.n) + 0.5) * st)))
		var rad: float = A.ring.w; var K := int(ceil(2.0 * rad / A.cell)) + 1; var L := {"cell": A.cell, "rad": rad, "K": K, "mat": m, "mi": [], "at": Vector2i(99999, 0)}
		for k in K * K:
			var mi := MultiMeshInstance3D.new(); mi.multimesh = mm; mi.material_override = m; mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF; mi.visible = false
			mi.custom_aabb = AABB(Vector3(-1.0, -A.cell * 0.75, -1.0), Vector3(A.cell + 2.0, A.cell * 1.5, A.cell + 2.0)); add_child(mi); L.mi.append(mi); nodes += 1
		tris += mesh.surface_get_array_index_len(0) / 3 * mm.instance_count * int(PI * rad * rad / (A.cell * A.cell)); _l.append(L)
	print("трава: участков ", nodes, ", граней вокруг камеры до ", tris)

## Кустик: стебли расходятся от основания и поникают. seg — звеньев в стебле, rad — разброс основания, м
func _tuft(r: RandomNumberGenerator, blades: int, seg: int, rad: float) -> ArrayMesh:
	var B := _Ribbon.new()
	for b in blades:
		var a := r.randf() * TAU; var out := Vector3(cos(a), 0.0, sin(a)); var p0 := out * rad * sqrt(r.randf()) + Vector3(r.randfn(0.0, 0.01), 0.0, r.randfn(0.0, 0.01))
		var low := b % 2 == 0; var h := r.randf_range(0.05, 0.15) if low else r.randf_range(0.15, 0.36); var lean := r.randf_range(0.10, 0.80 if low else 0.50) * h; var pts := PackedVector3Array()      # подсед и генеративные стебли
		var sg := mini(seg, 2) if low else seg
		for s in sg + 1: var t := float(s) / sg; pts.append(p0 + out * lean * t * t + Vector3(0.0, h * (t - 0.18 * t * t * lean / h), 0.0))
		B.line(pts, r.randf_range(0.0035, 0.006), r.randf())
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
	_t += dt
	var sync := _t > 1.0; if sync: _t = 0.0
	for k in _l.size():
		var L: Dictionary = _l[k]; var on: bool = alt < L.rad * 0.9 and (q == 2 or (q == 1 and k != 2)); var C: float = L.cell; var K: int = L.K
		var m: ShaderMaterial = L.mat; m.set_shader_parameter("nr_area", T.material.get_shader_parameter("nr_area"))
		if sync: for s: String in ["veg_color", "veg_k"]: m.set_shader_parameter(s, T.material.get_shader_parameter(s))      # сезон — от EnvironmentCtrl
		var at := Vector2i(int(floor(c.x / (C * 0.5))), int(floor(c.z / (C * 0.5)))) if on else Vector2i(88888, 0)
		if at == L.at: continue
		L.at = at; var b := Vector2i(int(floor((c.x - L.rad) / C)), int(floor((c.z - L.rad) / C)))
		for j in K:
			for i in K:
				var mi: MultiMeshInstance3D = L.mi[j * K + i]
				if not on: mi.visible = false; continue
				var x := (b.x + posmod(i - b.x, K)) * C; var z := (b.y + posmod(j - b.y, K)) * C; var dx := maxf(maxf(x - c.x, c.x - x - C), 0.0); var dz := maxf(maxf(z - c.z, c.z - z - C), 0.0)
				var rr: float = L.rad + C * 0.5; mi.visible = dx * dx + dz * dz < rr * rr and maxf(absf(x + C * 0.5), absf(z + C * 0.5)) < 1000.0 + C * 0.5
				if mi.visible: mi.position = Vector3(x, T.height_at(x + C * 0.5, z + C * 0.5), z)
