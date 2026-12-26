class_name TownWild
extends Node3D
## Дикая трава пучками и камешки на голой земле городка (эталон КПП 25.12.2026): гуще вдоль дорожек и газонов, на буграх — куртинами.
## Участки 6 м вокруг камеры; на асфальте, плитке, под домами и у будки КПП ничего не растёт.

const CH := 6.0
const RAD := 46.0
const BOOTH := Rect2(341.6, 147.2, 6.4, 4.9)      # будка КПП с крыльцом
const RMU := Rect2(125.9, 88.9, 28.2, 19.2)        # цех РМУ с отмосткой
const STORE := Rect2(160.9, 91.8, 34.2, 17.3)      # склад: под бетонным полом ничего не растёт
var T: Terrain
var R: Roads
var _tufts: Array[ArrayMesh] = []
var _stones: Array[ArrayMesh] = []
var _gm: ShaderMaterial
var _sm: StandardMaterial3D
var _chunks := {}
var _nz := FastNoiseLite.new()

func setup(t: Terrain, r: Roads) -> void:
	T = t; R = r; name = "TownWild"; _nz.seed = 5309; _nz.frequency = 1.0

func _init_meshes() -> void:
	for i in 4: _tufts.append(TownGreen._blades(34 + i * 9, 0.0085, 0.07, 0.14 + 0.035 * i, 0.075 + 0.022 * i, 71 + i, 3))
	for i in 5: _stones.append(_stone(911 + i))
	_gm = ShaderMaterial.new(); _gm.shader = load("res://shaders/town_leaf.gdshader"); _gm.set_shader_parameter("kind", 1); _gm.set_shader_parameter("ring", Vector2(-9.0, RAD)); _gm.set_shader_parameter("green_k", 1.14); T.maps.bind(_gm)
	_sm = StandardMaterial3D.new(); _sm.albedo_texture = PBR.tex("gray_rocks", "diff"); _sm.uv1_triplanar = true; _sm.uv1_scale = Vector3.ONE * 3.0; _sm.roughness = 0.92; _sm.vertex_color_use_as_albedo = true

## Угловатый камень ≈ 1 м поперёк: сдвинутые вершины октаэдра после деления, грани плоские
static func _stone(seed_: int) -> ArrayMesh:
	var r := RandomNumberGenerator.new(); r.seed = seed_
	var P: Array[Vector3] = [Vector3.RIGHT, Vector3.UP, Vector3.BACK, Vector3.LEFT, Vector3.DOWN, Vector3.FORWARD]
	var F := [[0, 1, 2], [2, 1, 3], [3, 1, 5], [5, 1, 0], [2, 4, 0], [3, 4, 2], [5, 4, 3], [0, 4, 5]]
	var pts := {}; var tri: Array = []
	var mid := func(a: Vector3, b: Vector3) -> Vector3: return (a + b).normalized()
	for f: Array in F:
		var a := P[f[0]]; var b := P[f[1]]; var c := P[f[2]]; var ab: Vector3 = mid.call(a, b); var bc: Vector3 = mid.call(b, c); var ca: Vector3 = mid.call(c, a)
		tri.append_array([a, ab, ca, ab, b, bc, ca, bc, c, ab, bc, ca])
	var v := PackedVector3Array(); var n := PackedVector3Array()
	for i in range(0, tri.size(), 3):
		var q: Array[Vector3] = []
		for j in 3:
			var p: Vector3 = tri[i + j]; var k := Vector3i((p * 1000.0).round())
			if not pts.has(k): pts[k] = p * r.randf_range(0.32, 0.62) * Vector3(1.0, 0.72, 1.0)
			q.append(pts[k])
		var nn := (q[2] - q[0]).cross(q[1] - q[0]).normalized()
		if nn.dot(q[0] + q[1] + q[2]) < 0.0: var s := q[1]; q[1] = q[2]; q[2] = s; nn = -nn
		for j in 3: v.append(q[j]); n.append(nn)
	var A := []; A.resize(Mesh.ARRAY_MAX); A[Mesh.ARRAY_VERTEX] = v; A[Mesh.ARRAY_NORMAL] = n
	var m := ArrayMesh.new(); m.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, A); return m

func _road_dist(x: float, z: float) -> float:
	var S := R.side; if S == null or S._n == 0: return 40.0
	var i := roundi((x - Layout.WORLD_MIN) * 0.5); var j := roundi((z - Layout.WORLD_MIN) * 0.5)
	return S._d[j * S._n + i] if i >= 0 and j >= 0 and i < S._n and j < S._n else 40.0

## Плотная трава по обеим кромкам дорожек из плит
func _verges() -> void:
	if TownGround.walks.is_empty(): return
	var gm := _gm.duplicate() as ShaderMaterial; gm.set_shader_parameter("green_k", 1.3); T.maps.bind(gm)
	var r := RandomNumberGenerator.new(); r.seed = 7331; var G: Array = [[], [], [], []]
	for wk: Array in TownGround.walks:
		var c: PackedVector2Array = wk[0]; var hw: float = float(wk[1]) * 0.5
		for i in c.size() - 1:
			var a := c[i]; var b := c[i + 1]; var L := a.distance_to(b); if L < 0.01: continue
			var d := (b - a) / L; var nr := Vector2(-d.y, d.x)
			for q in int(L * 210.0):
				var off := 0.075 + 0.80 * pow(r.randf(), 1.8); var side := -1.0 if r.randf() < 0.5 else 1.0
				var p := a + d * (r.randf() * L) + nr * side * (hw + off)
				if TownGround.kind_at(p.x, p.y) != 0 or BOOTH.has_point(p) or _road_dist(p.x, p.y) < 0.3: continue
				if r.randf() > 0.55 + smoothstep(-0.30, 0.30, _nz.get_noise_2d(p.x * 1.3, p.y * 1.3)): continue
				var s := r.randf_range(0.70, 1.20) * (1.20 - 0.45 * off)
				G[r.randi() % 4].append([Transform3D(Basis(Vector3.UP, r.randf() * TAU).scaled(Vector3(s, s * r.randf_range(0.8, 1.25), s)), Vector3(p.x, T.height_at(p.x, p.y) - 0.012, p.y)), Color(r.randf(), 0.14 * r.randf(), r.randf(), 0.7 * r.randf())])
	var nd := Node3D.new(); add_child(nd)
	for i in 4: _mm(nd, G[i], _tufts[i], gm, Vector3.ZERO, true, true)

func _chunk(k: Vector2i) -> Node3D:
	var nd := Node3D.new(); var r := RandomNumberGenerator.new(); r.seed = k.x * 92837111 ^ k.y * 689287499; var o := Vector3(k.x * CH, 0, k.y * CH)
	var G: Array = [[], [], [], []]; var S: Array = [[], [], [], [], []]
	for pass_: int in 2:      # 0 — трава, 1 — камни
		for i in int(CH * CH * (20.0 if pass_ == 0 else 34.0)):
			var x := o.x + r.randf() * CH; var z := o.z + r.randf() * CH
			if not TownGround.zone(x, z) or TownGround.kind_at(x, z) != 0 or BOOTH.has_point(Vector2(x, z)) or STORE.has_point(Vector2(x, z)) or RMU.has_point(Vector2(x, z)): continue
			var rd := _road_dist(x, z); if rd < (-0.45 if pass_ == 0 else -1.15): continue
			if rd < 0.9:      # кромка асфальта: крошка с обочины вынесена на полотно, редкие пучки — по самому краю
				if pass_ == 0:
					if r.randf() > 0.10 * smoothstep(-0.45, 0.4, rd): continue
					var s0 := r.randf_range(0.35, 0.7); G[r.randi() % 4].append([Transform3D(Basis(Vector3.UP, r.randf() * TAU).scaled(Vector3(s0, s0, s0)), Vector3(x - o.x, T.height_at(x, z) - 0.012, z - o.z)), Color(r.randf(), r.randf(), r.randf(), r.randf())])
				else:
					if r.randf() > 0.15 + 0.7 * smoothstep(-1.15, 0.2, rd): continue
					var s1 := 0.006 + 0.020 * pow(r.randf(), 2.2); var t1 := r.randf_range(0.7, 1.1)
					S[r.randi() % 5].append([Transform3D(Basis.from_euler(Vector3(r.randf_range(-0.3, 0.3), r.randf() * TAU, r.randf_range(-0.3, 0.3))).scaled(Vector3.ONE * s1), Vector3(x - o.x, T.height_at(x, z) + s1 * 0.12, z - o.z)), Color(t1 * 1.02, t1 * 0.93, t1 * 0.78)])
				continue
			var edge := false
			for d: Vector2 in [Vector2(0.42, 0), Vector2(-0.42, 0), Vector2(0, 0.42), Vector2(0, -0.42)]:
				if TownGround.kind_at(x + d.x, z + d.y) in [TownGround.TILE, TownGround.PAVE, TownGround.LAWN, 7]: edge = true
			var patch := smoothstep(-0.12, 0.42, _nz.get_noise_2d(x * 0.55, z * 0.55) + 0.45 * _nz.get_noise_2d(x * 1.9, z * 1.9))
			var y := T.height_at(x, z)
			var hill := smoothstep(0.16, 0.42, Vector2(T.height_at(x + 0.6, z) - T.height_at(x - 0.6, z), T.height_at(x, z + 0.6) - T.height_at(x, z - 0.6)).length() / 1.2)      # откос бугра: комья и камни крупнее, дернина клочьями
			if pass_ == 0:
				if r.randf() > (0.75 if edge else 0.0) + patch * 0.72 + 0.04 + 0.22 * hill: continue
				var s := r.randf_range(0.55, 1.25) * (0.75 + 0.55 * patch); var a := r.randf() * TAU
				G[r.randi() % 4].append([Transform3D(Basis(Vector3.UP, a).scaled(Vector3(s, s * r.randf_range(0.75, 1.3), s)), Vector3(x - o.x, y - 0.012, z - o.z)), Color(r.randf(), r.randf(), r.randf(), r.randf())])
			else:
				var big := r.randf(); var s2 := 0.012 + (0.035 + 0.035 * hill) * pow(r.randf(), 2.0) + (0.09 * r.randf() if big > 0.985 - 0.03 * hill else 0.0)
				if r.randf() > 0.35 + 0.5 * (1.0 - patch) + 0.4 * hill: continue
				var b := Basis.from_euler(Vector3(r.randf_range(-0.35, 0.35), r.randf() * TAU, r.randf_range(-0.35, 0.35))).scaled(Vector3.ONE * s2)
				var t := r.randf_range(0.72, 1.18); var tint := Color(t * 1.05, t * 0.93, t * 0.76).lerp(Color(t, t * 0.99, t * 0.95), r.randf() * 0.6)
				S[r.randi() % 5].append([Transform3D(b, Vector3(x - o.x, y + s2 * 0.10, z - o.z)), tint])
	for i in 4: _mm(nd, G[i], _tufts[i], _gm, o, true, true)
	for i in 5: _mm(nd, S[i], _stones[i], _sm, o, true, false)
	return nd

func _mm(nd: Node3D, L: Array, mesh: Mesh, mat: Material, o: Vector3, shadow: bool, custom: bool) -> void:
	if L.is_empty(): return
	var mm := MultiMesh.new(); mm.transform_format = MultiMesh.TRANSFORM_3D; mm.use_custom_data = custom; mm.use_colors = not custom; mm.mesh = mesh; mm.instance_count = L.size()
	for i in L.size():
		mm.set_instance_transform(i, L[i][0])
		if custom: mm.set_instance_custom_data(i, L[i][1])
		else: mm.set_instance_color(i, L[i][1])
	var mi := MultiMeshInstance3D.new(); mi.multimesh = mm; mi.material_override = mat; mi.position = o; mi.visibility_range_end = 0.0 if o == Vector3.ZERO else RAD + CH
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON if shadow else GeometryInstance3D.SHADOW_CASTING_SETTING_OFF; nd.add_child(mi)

func _process(_dt: float) -> void:
	var cam := get_viewport().get_camera_3d(); if cam == null or R == null: return
	var p := cam.global_position
	if p.y - T.height_at(p.x, p.z) > 30.0 or not (TownGround.zone(p.x, p.z) or TownGround.zone(p.x - RAD, p.z) or TownGround.zone(p.x + RAD, p.z) or TownGround.zone(p.x, p.z - RAD) or TownGround.zone(p.x, p.z + RAD)): return
	if _tufts.is_empty(): _init_meshes(); _verges()
	var todo := []; var c := Vector2i(floori(p.x / CH), floori(p.z / CH)); var m := int(ceil(RAD / CH))
	for j in range(-m, m + 1): for i in range(-m, m + 1):
		var k := Vector2i(c.x + i, c.y + j); if _chunks.has(k): continue
		var d := Vector2((k.x + 0.5) * CH - p.x, (k.y + 0.5) * CH - p.z).length(); if d > RAD: continue
		todo.append([d, k])
	if todo.is_empty(): return
	todo.sort_custom(func(a, b): return a[0] < b[0])
	var lim := todo.size() if todo.size() > 40 else 2      # камеру переставили — всё сразу
	for i in mini(lim, todo.size()): var k: Vector2i = todo[i][1]; var nd := _chunk(k); add_child(nd); _chunks[k] = nd
	for k: Vector2i in _chunks.keys(): if Vector2((k.x + 0.5) * CH - p.x, (k.y + 0.5) * CH - p.z).length() > RAD + 20.0: _chunks[k].queue_free(); _chunks.erase(k)
