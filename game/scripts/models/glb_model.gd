class_name GlbModel
## Загрузка моделей, построенных в Blender (glTF). Детали сливаются в одну сетку по материалам
## (минимум отрисовок → стабильный FPS); габариты каждой детали сохраняются для стенда проверки
## пересечений (метка = префикс имени объекта: frame, cab, body_sides, wheel …).
## Цвет вершин (запечённое затенение в стыках и запылённость) умножается на цвет материала.

static var _cache := {}
static var _mat_cache := {}

static func load_merged(path: String) -> MeshInstance3D:
	if not _cache.has(path):
		_cache[path] = _build(path)
	var data: Dictionary = _cache[path]
	var mi := MeshInstance3D.new(); mi.mesh = data.mesh
	mi.set_meta("part_boxes", data.boxes)
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON
	if data.get("door") != null:
		var dm := MeshInstance3D.new(); dm.name = "Door"; dm.mesh = data.door; mi.add_child(dm)
	return mi

static func _tag(name: String) -> String:
	var base := name.get_slice(".", 0)
	# известные группы деталей — по первым словам имени
	for t in ["under", "track", "upper", "boom", "stick", "bucket", "wheel", "frame", "axle", "front_susp", "hood", "grille", "bumper", "lights", "deck_eq", "deck", "rails", "stairs", "cab", "tanks", "mirrors", "mudflap", "body_under", "body_floor", "body_front", "body_sides", "body_ribs", "body_toprail", "body_lowrail", "canopy", "decals"]:
		if base.begins_with(t): return t
	return base

static func _material(m: Material) -> Material:
	if m == null: return null
	if _mat_cache.has(m): return _mat_cache[m]
	var out := m
	if m is BaseMaterial3D:
		out = m.duplicate()
		out.vertex_color_use_as_albedo = true
		out.vertex_color_is_srgb = false
		if out.emission_enabled: out.emission_energy_multiplier = 0.0   # фары включаются системой освещения
		# стёкла кабин и салонов прозрачные (слегка тонированные, с бликами) — из кабины видно наружу, снаружи — салон
		if str(m.resource_name).begins_with("glass"):
			out.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
			out.vertex_color_use_as_albedo = false
			out.albedo_color = Color(0.55, 0.65, 0.7, 0.22)
			out.metallic = 0.0; out.roughness = 0.03; out.metallic_specular = 1.0
			out.cull_mode = BaseMaterial3D.CULL_DISABLED
		else: _pbr(out, str(m.resource_name).get_slice(".", 0))
	_mat_cache[m] = out
	return out

## Физически корректные свойства по назначению материала: лакокрасочное покрытие с лаковым слоем (блик и отражение окружения),
## хром и полированный металл, сталь, резина, пластик, стёкла фар; на окрашенных поверхностях — едва заметная неравномерность (грязь, выгорание)
static var _grime: Texture2D = null
static func _grime_tex() -> Texture2D:
	if _grime == null:
		var nz := FastNoiseLite.new(); nz.noise_type = FastNoiseLite.TYPE_SIMPLEX_SMOOTH; nz.frequency = 0.012; nz.fractal_octaves = 5; nz.seed = 31
		var t := NoiseTexture2D.new(); t.noise = nz; t.width = 512; t.height = 512; t.seamless = true
		var g := Gradient.new(); g.set_color(0, Color(0.80, 0.78, 0.74)); g.set_color(1, Color(1.0, 1.0, 1.0)); t.color_ramp = g
		_grime = t
	return _grime
static func _pbr(out: BaseMaterial3D, nm: String) -> void:
	var paint := nm.begins_with("paint") or nm in ["komatsu_blue", "xcmg_blue", "decal_yellow", "dark_grey", "uaz_panel_paint"]
	if paint:
		var worn := nm.ends_with("_worn") or nm in ["paint_graphite", "paint_shantui"]
		var car := nm == "paint_body"                     # легковые кузова: металлик под толстым лаком
		out.metallic = 0.35 if car else 0.0
		out.roughness = 0.32 if car else (0.62 if worn else 0.42)
		out.clearcoat_enabled = true; out.clearcoat = 1.0 if car else (0.25 if worn else 0.55); out.clearcoat_roughness = 0.04 if car else 0.22
		out.detail_enabled = true; out.detail_uv_layer = BaseMaterial3D.DETAIL_UV_2; out.uv2_triplanar = true; out.uv2_world_triplanar = false
		out.uv2_scale = Vector3(0.35, 0.35, 0.35); out.detail_blend_mode = BaseMaterial3D.BLEND_MODE_MUL; out.detail_albedo = _grime_tex()
		return
	match nm:
		"chrome", "trim_silver", "alu_trim", "step_alu":
			out.metallic = 1.0; out.roughness = 0.07 if nm == "chrome" else 0.22; out.albedo_color = Color(0.9, 0.9, 0.92) if nm == "chrome" else out.albedo_color
		"rim_alloy", "brake_rotor", "bld_stainless":
			out.metallic = 1.0; out.roughness = 0.28
		"steel_dark", "steel_light", "track_steel", "wear_steel", "coil_spring", "bld_galv":
			out.metallic = 0.85; out.roughness = 0.5 if nm != "wear_steel" else 0.35
		"rubber":
			out.metallic = 0.0; out.roughness = 0.93; out.metallic_specular = 0.25
		"plastic_black", "plastic_bumper", "grille_dark", "handle_black", "bedliner", "plastic_dash", "interior_plastic", "cab_plastic_dark", "cab_plastic_grey":
			out.metallic = 0.0; out.roughness = 0.62 if nm != "bedliner" else 0.9; out.metallic_specular = 0.45
		"lamp_lens", "tail_lens", "amber_lens", "cab_amber":
			out.metallic = 0.0; out.roughness = 0.04; out.metallic_specular = 1.0; out.clearcoat_enabled = true; out.clearcoat = 1.0; out.clearcoat_roughness = 0.02

## Быстрый путь: модель уже склеена в Blender, габариты деталей — в <имя>.glb.parts.json
static func _build_fast(path: String, ps: PackedScene) -> Dictionary:
	var root: Node3D = ps.instantiate()
	var am := ArrayMesh.new(); var k := 0
	var door := ArrayMesh.new(); var kd := 0
	for mi in root.find_children("*", "MeshInstance3D", true, false):
		var xf: Transform3D = _rel_xform(root, mi)
		var mesh: Mesh = mi.mesh
		var is_door := str(mi.name).begins_with("door")      # подвижная дверь кабины — отдельной сеткой (поворот на петлях)
		for sidx in mesh.get_surface_count():
			var arr := mesh.surface_get_arrays(sidx)
			if xf != Transform3D.IDENTITY:
				var v: PackedVector3Array = arr[Mesh.ARRAY_VERTEX]; var n: PackedVector3Array = arr[Mesh.ARRAY_NORMAL]
				var nb := xf.basis.inverse().transposed()
				for q in v.size(): v[q] = xf * v[q]; n[q] = (nb * n[q]).normalized()
				arr[Mesh.ARRAY_VERTEX] = v; arr[Mesh.ARRAY_NORMAL] = n
			arr[Mesh.ARRAY_TANGENT] = null
			if is_door:
				door.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arr)
				door.surface_set_material(kd, _material(mi.get_active_material(sidx))); kd += 1
				continue
			am.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arr)
			am.surface_set_material(k, _material(mi.get_active_material(sidx))); k += 1
	root.free()
	var boxes := []
	var raw = JSON.parse_string(FileAccess.get_file_as_string(path + ".parts.json"))
	for p in raw:
		var l: Array = p.local; var x: Array = p.xf
		var loc := AABB(Vector3(l[0], l[1], l[2]), Vector3(l[3], l[4], l[5]))
		var bxf := Transform3D(Basis(Vector3(x[0], x[1], x[2]), Vector3(x[3], x[4], x[5]), Vector3(x[6], x[7], x[8])), Vector3(x[9], x[10], x[11]))
		var pts := PackedVector3Array(); var f: Array = p.pts
		for q in range(0, f.size(), 3): pts.append(Vector3(f[q], f[q + 1], f[q + 2]))
		boxes.append({"aabb": bxf * loc, "local": loc, "xf": bxf, "tag": _tag(p.name), "pts": pts})
	return {"mesh": am, "boxes": boxes, "door": door if kd > 0 else null}

static func _build(path: String) -> Dictionary:
	if FileAccess.file_exists(path + ".parts.json") and ResourceLoader.exists(path):
		return _build_fast(path, load(path))
	var ps: PackedScene = load(path)
	if ps == null:
		push_error("Нет модели: " + path)
		return {"mesh": ArrayMesh.new(), "boxes": []}
	var root: Node3D = ps.instantiate()
	var groups := {}   # Material -> {v,n,c,uv,i}
	var boxes := []
	for mi in root.find_children("*", "MeshInstance3D", true, false):
		var xf: Transform3D = _rel_xform(root, mi)
		var mesh: Mesh = mi.mesh
		# выборка вершин детали (в координатах модели) — для точной проверки пересечений на стенде
		var pts := PackedVector3Array()
		for s2 in mesh.get_surface_count():
			var vv: PackedVector3Array = mesh.surface_get_arrays(s2)[Mesh.ARRAY_VERTEX]
			var step := maxi(1, vv.size() / 300)
			for q in range(0, vv.size(), step): pts.append(xf * vv[q])
		boxes.append({"aabb": xf * mesh.get_aabb(), "local": mesh.get_aabb(), "xf": xf, "tag": _tag(mi.name), "pts": pts})
		var nb := xf.basis.inverse().transposed()
		for s in mesh.get_surface_count():
			var arr := mesh.surface_get_arrays(s)
			var mat := _material(mi.get_active_material(s))
			if not groups.has(mat): groups[mat] = {"v": PackedVector3Array(), "n": PackedVector3Array(), "c": PackedColorArray(), "uv": PackedVector2Array(), "i": PackedInt32Array()}
			var g: Dictionary = groups[mat]
			var base: int = g.v.size()
			var v: PackedVector3Array = arr[Mesh.ARRAY_VERTEX]; var n: PackedVector3Array = arr[Mesh.ARRAY_NORMAL]
			var c = arr[Mesh.ARRAY_COLOR]; var uv = arr[Mesh.ARRAY_TEX_UV]; var ind = arr[Mesh.ARRAY_INDEX]
			var gv: PackedVector3Array = g.v; var gn: PackedVector3Array = g.n; var gc: PackedColorArray = g.c; var guv: PackedVector2Array = g.uv; var gi: PackedInt32Array = g.i
			for k in v.size():
				gv.append(xf * v[k]); gn.append((nb * n[k]).normalized())
				gc.append(c[k] if c != null and k < c.size() else Color.WHITE)
				guv.append(uv[k] if uv != null and k < uv.size() else Vector2.ZERO)
			if ind == null or ind.size() == 0:
				for k in v.size(): gi.append(base + k)
			else:
				for k in ind.size(): gi.append(base + ind[k])
			g.v = gv; g.n = gn; g.c = gc; g.uv = guv; g.i = gi
	var am := ArrayMesh.new(); var k := 0
	for mat in groups:
		var g: Dictionary = groups[mat]
		var a := []; a.resize(Mesh.ARRAY_MAX)
		a[Mesh.ARRAY_VERTEX] = g.v; a[Mesh.ARRAY_NORMAL] = g.n; a[Mesh.ARRAY_COLOR] = g.c; a[Mesh.ARRAY_TEX_UV] = g.uv; a[Mesh.ARRAY_INDEX] = g.i
		am.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, a)
		am.surface_set_material(k, mat); k += 1
	root.free()
	return {"mesh": am, "boxes": boxes}

static func _rel_xform(root: Node3D, n: Node3D) -> Transform3D:
	var xf := Transform3D.IDENTITY
	var cur: Node = n
	while cur != null and cur != root:
		if cur is Node3D: xf = (cur as Node3D).transform * xf
		cur = cur.get_parent()
	return xf
