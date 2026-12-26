class_name TownGreen
extends Node3D
## Зелень городка: деревья двух пород из сканов (у каждого три уровня подробности), стриженая изгородь, цветники, газон из отсканированных побегов вокруг камеры.
## Каждое дерево посажено с целью: аллея вдоль дороги, тень у стоянок и лавок, ветрозащита вдоль ограды. Ближе допустимого к стенам, дорожкам, фонарям и знакам посадок нет.

const DIR := "res://assets/models/town/"
static var me: TownGreen = null
static var _lib := {}
var T: Terrain
var trees: Array = []           # [x, z, порода, масштаб]
var hedges: Array = []          # [x, z, поворот]
var keep: Array = []            # [x, z, радиус] — фонари, знаки, щиты: рядом не сажать
var mats := {}
var _doy := -1.0; var _gv := -1.0
var _chunks := {}
var rng := RandomNumberGenerator.new()

static func lib(file: String) -> Dictionary:
	if _lib.has(file): return _lib[file]
	var o := {}; var sc: Node = (load(DIR + file) as PackedScene).instantiate()
	for c in sc.find_children("*", "MeshInstance3D", true, false): o[str(c.name)] = c.mesh
	sc.free(); _lib[file] = o; return o

func _tex(n: String) -> Texture2D: return load("res://assets/textures/plants/" + n)
func mat(id: String, kind: int, d: String, n: String, flex := 1.0, tone := Vector3.ONE, bare := 1.0) -> ShaderMaterial:
	if mats.has(id): return mats[id]
	var m := ShaderMaterial.new(); m.shader = load("res://shaders/plant%s.gdshader" % ("_wood" if kind == 1 else "")); m.set_shader_parameter("kind", kind); m.set_shader_parameter("tx_d", _tex(d)); m.set_shader_parameter("tx_n", _tex(n)); m.set_shader_parameter("flex", flex); m.set_shader_parameter("tone", tone); m.set_shader_parameter("bare", bare)
	T.maps.bind(m); mats[id] = m; return m

func setup(t: Terrain) -> void:
	me = self; T = t; name = "TownGreen"; rng.seed = 2031
	for s in ["a", "b"]: mat("leaf_" + s, 0, "leaf_a_d.png", "leaf_a_n.jpg", 0.45, Vector3.ONE if s == "a" else Vector3(0.92, 1.0, 0.86)); mat("branch_" + s, 1, "branch_a_d.jpg", "branch_a_n.jpg", 0.45, Vector3(0.50, 0.50, 0.50)); mat("trunk_" + s, 1, "bark_a_d.jpg", "bark_a_n.jpg", 0.45, Vector3(0.52, 0.53, 0.55) if s == "a" else Vector3(0.80, 0.80, 0.80))      # a — карагач, b — тополь
	mat("hedge", 0, "leaf_a_d.png", "leaf_a_n.jpg", 0.02, Vector3(1.20, 1.42, 0.95), 0.75); for s in ["a", "b"]: mats["trunk_" + s].set_shader_parameter("lime", 0.88)
	_season()

func _y(x: float, z: float) -> float: return T.height_at(x, z) + TownGround.top(x, z)

## Свободно ли место: газон, до стен не меньше wall, до дорожек и проездов — path, до фонарей и щитов — их радиус
func spot_ok(x: float, z: float, wall: float, path: float) -> bool:
	if TownGround.kind_at(x, z) != TownGround.LAWN: return false
	for i in 16:
		var a := i * TAU / 16.0; var d := Vector2(cos(a), sin(a))
		if TownGround.kind_at(x + d.x * path, z + d.y * path) in [TownGround.TILE, TownGround.PAVE, TownGround.BRICK, TownGround.ASPH, TownGround.SLAB, 0]: return false
		for r in [wall * 0.5, wall]: if TownGround.kind_at(x + d.x * r, z + d.y * r) == TownGround.HOUSE: return false
	for k: Array in keep: if Vector2(k[0] - x, k[1] - z).length() < k[2]: return false
	return true
func tree(x: float, z: float, sp: int, s: float, wall := 3.4, path := 0.75) -> void:
	for q: Vector2 in [Vector2.ZERO, Vector2(1.6, 0), Vector2(-1.6, 0), Vector2(0, 0.8), Vector2(0, -0.8), Vector2(3.0, 0), Vector2(-3.0, 0)]:
		var p := Vector2(x, z) + q; if not spot_ok(p.x, p.y, wall, path): continue
		var ok := true
		for t: Array in trees: if Vector2(t[0] - p.x, t[1] - p.y).length() < 3.2: ok = false
		if ok: trees.append([p.x, p.y, sp, s * rng.randf_range(0.86, 1.16)]); return
func hedge(x0: float, z0: float, x1: float, z1: float) -> void:
	var a := Vector2(x0, z0); var b := Vector2(x1, z1); var L := a.distance_to(b); var n := maxi(1, int(round(L / 0.97))); var r := -atan2(z1 - z0, x1 - x0)
	for i in n: var p := a.lerp(b, (i + 0.5) / n); if TownGround.kind_at(p.x, p.y) == TownGround.LAWN: hedges.append([p.x, p.y, r])

func plan() -> void:
	# аллея вдоль дороги и островки у стоянок
	for i in 21: tree(146.0 + i * 9.4, 133.0, i % 3 % 2, 1.35, 3.0, 0.9)
	for x in [154.0, 162.5, 176.5, 185.0, 192.0, 221.5, 230.0, 236.5]: tree(x, 147.9, 0, 1.15, 3.0, 0.8)
	# за зданиями — ветрозащита
	var x := 104.0
	while x < 206.0: tree(x, 164.4 if x < 148.0 else 181.6, 1 if int(x) % 3 == 0 else 0, 1.5, 4.0, 0.9); x += rng.randf_range(6.2, 8.4)
	for z in [150.5, 157.0, 163.5]: tree(100.3, z, 0, 1.3)
	for z in [164.0, 169.5, 177.0]: tree(151.6, z, 0, 1.35); tree(215.4, z, 0, 1.0, 1.9)
	tree(187.6, 165.0, 1, 1.0, 2.4); tree(193.4, 170.0, 0, 1.1, 2.4); tree(186.6, 171.6, 0, 1.1, 1.9); tree(195.6, 176.0, 1, 1.0)
	# городок: дворики между крыльями, стороны корпусов, отдых
	for cx in [273.55, 300.45]:
		for i in 6: tree(cx - 3.7 + (0.2 if i % 2 else -0.1), 170.6 + i * 8.7, i % 2, 0.95 if i % 2 == 0 else 0.72, 2.1, 0.7); tree(cx + 3.7, 174.9 + i * 8.7, (i + 1) % 2, 0.95 if i % 2 else 0.72, 2.1, 0.7)
	for i in 8: tree(249.6, 168.0 + i * 7.2, 0, 1.1, 2.6); tree(242.0, 171.0 + i * 7.6, 1, 1.05); tree(324.4, 169.5 + i * 7.3, 0, 1.1, 2.6); tree(333.4, 172.0 + i * 7.7, 1, 1.1)
	for i in 17: tree(243.5 + i * 5.7, 243.3, i % 4 % 2, 1.4)
	for q: Array in [[266.6, 232.0], [280.8, 229.0], [282.0, 239.0], [267.6, 239.4], [252.6, 229.6], [252.8, 238.0], [291.0, 240.6], [310.8, 229.4], [311.0, 238.6], [320.6, 231.0]]: tree(q[0], q[1], rng.randi() % 2, 1.25)
	Alley.green(self)
	# стоянка работников: тень вдоль рядов
	for i in 6: tree(369.0 + i * 8.0, 144.0, 0, 1.2); tree(371.0 + i * 7.6, 169.0, 1, 1.2)
	# стриженая изгородь: по краю площади, вдоль фасадов под окнами, вокруг площадки ТБО и курилок — без разрыва проходов
	for q: Array in [[150.6, 149.0, 167.6, 149.0], [172.4, 149.0, 195.4, 149.0], [217.6, 149.0, 238.4, 149.0], [156.6, 161.4, 166.0, 161.4], [174.0, 161.4, 178.2, 161.4], [219.4, 161.5, 224.2, 161.5], [231.8, 161.5, 236.6, 161.5], [255.0, 152.5, 283.0, 152.5], [291.0, 152.5, 330.0, 152.5]]: hedge(q[0], q[1], q[2], q[3])
	for q: Array in [[331.7, 236.0, 331.7, 242.4], [332.4, 243.2, 336.8, 243.2], [186.4, 174.4, 186.4, 178.6], [194.8, 174.4, 194.8, 178.6], [187.4, 179.4, 193.8, 179.4]]: hedge(q[0], q[1], q[2], q[3])

func build() -> void:
	plan(); var t0 := Time.get_ticks_msec(); var tris := 0
	for t: Array in trees:
		var s: String = "ab"[t[2]]; var L := lib("tree_%s.glb" % s); var g: float = t[3] * (1.0 if t[2] == 0 else 0.82); var b := Basis(Vector3.UP, rng.randf() * TAU).scaled(Vector3(g * rng.randf_range(0.92, 1.1), g * rng.randf_range(0.94, 1.1), g * rng.randf_range(0.92, 1.1)))
		b = Basis(Vector3(rng.randf_range(-1, 1), 0, rng.randf_range(-1, 1)).normalized(), rng.randf_range(0.0, 0.05)) * b; var xf := Transform3D(b, Vector3(t[0], _y(t[0], t[1]) - 0.04, t[1]))
		for l in 3:
			var mi := MeshInstance3D.new(); mi.mesh = L["lod%d" % l]; mi.transform = xf; mi.lod_bias = 128.0; mi.extra_cull_margin = 1.0
			for i in mi.mesh.get_surface_count(): mi.set_surface_override_material(i, mats["%s_%s" % [["leaf", "branch", "trunk"][_kind(mi.mesh, i)], s]])
			mi.visibility_range_begin = [0.0, 26.0, 85.0][l]; mi.visibility_range_end = [26.0, 85.0, 900.0][l]; mi.visibility_range_begin_margin = 0.0; mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF; add_child(mi); mi.set_meta("rt", l == 2)
			if l == 0: WaterDrips.tree(mi, s, PackedInt32Array(range(mi.mesh.get_surface_count()).filter(func(q: int) -> bool: return _kind(mi.mesh, q) == 1)))
		for l in [1, 2]:      # тень бросает облегчённая крона: в четырёх картах теней полная (240 тыс. листьев) стоила бы больше самого кадра
			var sh := MeshInstance3D.new(); sh.mesh = L["lod%d" % l]; sh.transform = xf; sh.lod_bias = 128.0; sh.extra_cull_margin = 1.0; sh.set_meta("rt", false); sh.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY
			for i in sh.mesh.get_surface_count(): sh.set_surface_override_material(i, mats["%s_%s" % [["leaf", "branch", "trunk"][_kind(sh.mesh, i)], s]])
			sh.visibility_range_begin = [0.0, 0.0, 42.0][l]; sh.visibility_range_end = [0.0, 42.0, 420.0][l]; add_child(sh)
	var H := lib("hedge.glb")
	for v in 2:
		for l in 3:
			var by := {}
			for i in hedges.size(): if i % 2 == v: var h: Array = hedges[i]; var k := Vector2i(int(h[0] / 16.0), int(h[1] / 16.0)); if not by.has(k): by[k] = []
			for i in hedges.size(): if i % 2 == v: var h: Array = hedges[i]; by[Vector2i(int(h[0] / 16.0), int(h[1] / 16.0))].append(h)
			for k: Vector2i in by:
				var mm := MultiMesh.new(); mm.transform_format = MultiMesh.TRANSFORM_3D; mm.mesh = H["hedge_%s_l%d" % ["ab"[v], l]]; mm.instance_count = by[k].size(); var c := Vector3((k.x + 0.5) * 16.0, 0.0, (k.y + 0.5) * 16.0)
				for i in by[k].size(): var h: Array = by[k][i]; var j := TownGround.lf(Vector2(h[0], h[1])); mm.set_instance_transform(i, Transform3D(Basis(Vector3.UP, h[2] + (PI if j > 0.5 else 0.0)).scaled(Vector3(1.0, 0.86 + j * 0.08, 1.0)), Vector3(h[0], _y(h[0], h[1]) - 0.03, h[1]) - c))
				var mi := MultiMeshInstance3D.new(); mi.multimesh = mm; mi.position = c; mi.material_override = mats.hedge; mi.visibility_range_begin = [0.0, 26.0, 60.0][l]; mi.visibility_range_end = [26.0, 60.0, 600.0][l]; add_child(mi); mi.set_meta("rt", l == 2)
	mat("gazania", 2, "flower_gazania_d.png", "flower_gazania_n.jpg", 0.01); mat("periwinkle", 2, "periwinkle_plant_d.png", "periwinkle_plant_n.jpg", 0.01); mat("ursinia", 2, "flower_ursinia_d.png", "flower_ursinia_n.jpg", 0.01)
	for q: Array in CampDecor.TUBS: _bed(Vector2(q[0], q[1]), 0.23, 0.505, 11, 0.36)
	for q: Array in TyreBeds.BEDS: _bed(Vector2(q[0], q[1]), 0.40 * q[2], (TyreBeds.SOIL + 0.010) * q[2], 17, 0.0)
	for q: Array in [[158.0, 161.6], [161.0, 161.6], [164.2, 161.6], [175.0, 161.6], [220.6, 161.7], [233.8, 161.7]]: _bed(Vector2(q[0], q[1]) + Vector2(0, -0.45), 0.55, 0.0, 26, 0.0)
	print("зелень: деревьев ", trees.size(), ", изгородь ", hedges.size(), " м, ", Time.get_ticks_msec() - t0, " мс")
## Цветник: кустик в середине (в вазоне) и куртины цветов вокруг
func _bed(c: Vector2, rad: float, up: float, n: int, shrub: float) -> void:
	var L := lib("plants.glb"); var y := _y(c.x, c.y) + up
	if shrub > 0.0: var m := MeshInstance3D.new(); m.mesh = lib("hedge.glb")["bush_a_l1"]; m.material_override = mats.hedge; m.transform = Transform3D(Basis(Vector3.UP, rng.randf() * TAU).scaled(Vector3.ONE * shrub), Vector3(c.x, y - 0.02, c.y)); add_child(m)
	for i in n:
		var a := i * 2.399963 + rng.randf() * 0.4; var r := rad * sqrt((i + 0.5) / n) if shrub <= 0.0 else rad * rng.randf_range(0.62, 1.0); var id: String = ["gazania", "gazania", "periwinkle", "ursinia"][rng.randi() % 4]; var nm := "%s_%d_l0" % [{"gazania": "flower_gazania", "periwinkle": "periwinkle_plant", "ursinia": "flower_ursinia"}[id], rng.randi() % 5]; if not L.has(nm): continue
		var p := Vector2(c.x + cos(a) * r, c.y + sin(a) * r); if shrub <= 0.0 and up <= 0.0 and TownGround.kind_at(p.x, p.y) != TownGround.LAWN: continue
		var q := MeshInstance3D.new(); q.mesh = L[nm]; q.material_override = mats[id]; q.transform = Transform3D(Basis(Vector3.UP, rng.randf() * TAU).scaled(Vector3.ONE * rng.randf_range(0.75, 1.1)), Vector3(p.x, y if up > 0.0 else _y(p.x, p.y), p.y)); q.visibility_range_end = 90.0; add_child(q)
## Порядок поверхностей в glb — по имени материала
func _kind(m: Mesh, i: int) -> int:
	var n := m.surface_get_material(i).resource_name; return 0 if n.begins_with("leaf") else (1 if n.begins_with("branch") else 2)

# ---------- газон вокруг камеры ----------
const CH := 6.0
var _blade: ArrayMesh; var _tuft: ArrayMesh; var _gm: ShaderMaterial; var _gm2: ShaderMaterial; var _gms: ShaderMaterial; var _fl := {}
static func _blades(n: int, w: float, hmin: float, hmax: float, rad: float, seed_: int, segs: int) -> ArrayMesh:
	var r := RandomNumberGenerator.new(); r.seed = seed_; var v := PackedVector3Array(); var nr := PackedVector3Array()
	for i in n:
		var a := r.randf() * TAU; var o := Vector3(cos(a), 0, sin(a)) * sqrt(r.randf()) * rad; var f := r.randf() * TAU; var s := Vector3(cos(f), 0, sin(f)); var d := Vector3(-s.z, 0, s.x) * r.randf_range(0.15, 0.95); var h := r.randf_range(hmin, hmax); var ww := w * r.randf_range(0.7, 1.2)
		var P := []; for q in segs + 1: var t := float(q) / segs; P.append([o + Vector3(0, h * (t - 0.18 * t * t), 0) + d * h * t * t, ww * (1.0 - t * t)])
		for q in segs:
			var p0: Array = P[q]; var p1: Array = P[q + 1]; var up: Vector3 = (p1[0] - p0[0]).normalized(); var nn := s.cross(up).normalized(); var A: Vector3 = p0[0] - s * p0[1] * 0.5; var B: Vector3 = p0[0] + s * p0[1] * 0.5; var C: Vector3 = p1[0] - s * p1[1] * 0.5; var D: Vector3 = p1[0] + s * p1[1] * 0.5
			for t: Vector3 in ([A, B, C] if q == segs - 1 else [A, B, C, B, D, C]): v.append(t); nr.append(nn)
	var G := []; G.resize(Mesh.ARRAY_MAX); G[Mesh.ARRAY_VERTEX] = v; G[Mesh.ARRAY_NORMAL] = nr; var m := ArrayMesh.new(); m.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, G); return m
func _grass_init() -> void:
	_blade = _blades(16, 0.0042, 0.035, 0.085, 0.085, 3, 2); _tuft = _blades(9, 0.011, 0.045, 0.085, 0.15, 5, 1)
	_gm = ShaderMaterial.new(); _gm.shader = load("res://shaders/town_leaf.gdshader"); _gm.set_shader_parameter("kind", 1); _gm.set_shader_parameter("ring", Vector2(-9.0, 17.0)); T.maps.bind(_gm)
	_gm2 = _gm.duplicate(); _gm2.set_shader_parameter("ring", Vector2(15.0, 52.0)); T.maps.bind(_gm2)
	_gms = blade_shadow_material(_gm)
func _chunk(k: Vector2i, near: bool) -> Node3D:
	var pts := PackedFloat32Array(); var r := RandomNumberGenerator.new(); r.seed = k.x * 73856093 ^ k.y * 19349663; var n := int(CH * CH * (62.0 if near else 16.0)); var o := Vector3(k.x * CH, 0, k.y * CH); var full := 0; var fr: Dictionary = G.world.roads.town.fringe
	for c: Vector2 in [Vector2.ZERO, Vector2(CH, 0), Vector2(0, CH), Vector2(CH, CH), Vector2(CH, CH) * 0.5]: if TownGround.kind_at(o.x + c.x, o.z + c.y) == TownGround.LAWN: full += 1
	for i in n:
		var x := o.x + r.randf() * CH; var z := o.z + r.randf() * CH
		var fk := 1.0
		if TownGround.kind_at(x, z) != TownGround.LAWN: fk = fr.get(Vector2i(floori(x * 2.0), floori(z * 2.0)), 0.0); if fk <= 0.0 or r.randf() > fk * (0.35 + 0.75 * TownGround.lf(Vector2(floori(x * 1.4), floori(z * 1.4)))): continue
		var a := r.randf() * TAU; var s := r.randf_range(0.75, 1.25) * (1.0 if fk >= 1.0 else r.randf_range(0.7, 1.7)); var y := T.height_at(x, z) + (TownGround.H if fk >= 1.0 else lerpf(TownGround.H, 0.014, smoothstep(0.0, 0.75, 1.0 - fk))) - 0.004
		pts.append_array([cos(a) * s, 0.0, sin(a) * s, x - o.x, 0.0, s * r.randf_range(0.8, 1.2), 0.0, y, -sin(a) * s, 0.0, cos(a) * s, z - o.z, r.randf(), r.randf(), r.randf(), r.randf()])
	var nd := Node3D.new(); if pts.is_empty(): return nd
	var mm := MultiMesh.new(); mm.transform_format = MultiMesh.TRANSFORM_3D; mm.use_custom_data = true; mm.mesh = _blade if near else _tuft; mm.instance_count = pts.size() / 16; mm.buffer = pts
	var mi := MultiMeshInstance3D.new(); mi.multimesh = mm; mi.material_override = _gm if near else _gm2; mi.position = o; mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF; nd.add_child(mi)
	if near: add_blade_shadow(mi, _gms)
	if near:      # одуванчики и клевер вразброс — как на живом газоне
		for i in r.randi_range(0, 3):
			var x := r.randf() * CH; var z := r.randf() * CH; if TownGround.kind_at(o.x + x, o.z + z) != TownGround.LAWN: continue
			var q := MeshInstance3D.new(); q.mesh = lib("plants.glb")["dandelion_01_%d_l0" % (r.randi() % 5)]; q.material_override = mat("dandelion", 2, "dandelion_01_d.png", "dandelion_01_n.jpg", 0.004); q.transform = Transform3D(Basis(Vector3.UP, r.randf() * TAU).scaled(Vector3.ONE * r.randf_range(0.6, 0.95)), Vector3(x, T.height_at(o.x + x, o.z + z) + TownGround.H, z)); q.position += o; q.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF; nd.add_child(q)
	return nd
func _process(_dt: float) -> void:
	_season(); var cam := get_viewport().get_camera_3d(); if cam == null: return
	var p := cam.global_position; var gy := T.height_at(p.x, p.z); if p.y - gy > 45.0 or (not TownGround.zone(p.x, p.z) and not TownGround.zone(p.x - 40.0, p.z) and not TownGround.zone(p.x + 40.0, p.z) and not TownGround.zone(p.x, p.z + 40.0) and not TownGround.zone(p.x, p.z - 40.0)): return
	if _blade == null: _grass_init()
	var todo := []; var fwd := -cam.global_basis.z
	for near: bool in [true, false]:
		var R := 18.0 if near else 54.0; var c := Vector2i(floori(p.x / CH), floori(p.z / CH)); var m := int(ceil(R / CH))
		for j in range(-m, m + 1): for i in range(-m, m + 1):
			var k := Vector3i(c.x + i, c.y + j, 0 if near else 1); if _chunks.has(k): continue
			var d := Vector2((k.x + 0.5) * CH - p.x, (k.y + 0.5) * CH - p.z); if d.length() > R + CH * 0.7: continue
			todo.append([d.length() - 8.0 * signf(d.x * fwd.x + d.y * fwd.z), k])
	if todo.is_empty(): return
	todo.sort_custom(func(a, b): return a[0] < b[0]); var lim := todo.size() if todo.size() > 60 else 2      # переставили камеру — весь газон сразу, иначе понемногу
	for i in mini(lim, todo.size()): var k: Vector3i = todo[i][1]; var nd := _chunk(Vector2i(k.x, k.y), k.z == 0); add_child(nd); _chunks[k] = nd
	for k: Vector3i in _chunks.keys(): if Vector2((k.x + 0.5) * CH - p.x, (k.y + 0.5) * CH - p.z).length() > (18.0 if k.z == 0 else 54.0) + 16.0: _chunks[k].queue_free(); _chunks.erase(k)

func _season() -> void:
	var d: Dictionary = G.date(); var doy: float = d.month * 30.4 + d.day; var gv := VegWater.g + 0.6 * VegWater.fresh; if absf(doy - _doy) < 0.5 and absf(gv - _gv) < 0.03: return
	_doy = doy; _gv = gv; var lk := smoothstep(105.0, 140.0, doy) * (1.0 - LeafFall.fallen(doy)); var ly := LeafFall.yellow(doy);      # сколько ушло из кроны, столько легло на землю
	var gk := smoothstep(85.0, 125.0, doy) * (1.0 - smoothstep(280.0, 315.0, doy) * 0.75) * clampf(0.62 + 0.45 * gv, 0.62, 1.0)      # газон поливают, но в сушь он всё равно светлеет
	for m: ShaderMaterial in mats.values(): m.set_shader_parameter("leaf_k", lk); m.set_shader_parameter("leaf_y", ly)
	for m in [_gm, _gm2, _gms]: if m != null: m.set_shader_parameter("green_k", gk)
	if G.world and G.world.roads and G.world.roads.town: for k: int in [TownGround.LAWN, TownGround.FRINGE]: G.world.roads.town.mt[k].set_shader_parameter("green_k", gk)

## Тень ближней травы на землю: вторая отрисовка того же MultiMesh. Тень карты солнца от травинок не используется —
## при точке около 1 см травинка затеняла сама себя и выглядела чёрным штрихом
static func blade_shadow_material(src: ShaderMaterial) -> ShaderMaterial:
	var sh := Shader.new()
	sh.code = "#define PSHADOW\n" + (load("res://shaders/town_leaf.gdshader") as Shader).code
	var m := ShaderMaterial.new()
	m.shader = sh
	for u: Dictionary in src.shader.get_shader_uniform_list():
		m.set_shader_parameter(u.name, src.get_shader_parameter(u.name))
	m.set_shader_parameter("psh_k", 0.4)
	return m

static func add_blade_shadow(mi: MultiMeshInstance3D, m: ShaderMaterial) -> void:
	var s := MultiMeshInstance3D.new()
	s.name = "Shadow"; s.multimesh = mi.multimesh; s.material_override = m
	s.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	s.set_meta("rt", false)
	mi.add_child(s)
	ParticleShadows.register(m, s)

