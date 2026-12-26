class_name Weathering
extends RefCounted
## Износ и грязь рабочей техники в самом материале. Сетка один раз размечается: у каждой грани — расстояния до её острых кромок (там краска стёрта
## до металла) и случайное число детали (тон листов чуть разный). Разметка хранится в user://wear, второй запуск её только читает.
const SH := preload("res://shaders/worn.gdshader")
const SH_COAT := preload("res://shaders/worn_coat.gdshader")
const DIR := "user://wear"
const VER := 1
## возраст машины: выгорание, сколы, ржавчина (эталон заказчика 25.12.2026 — старая рабочая техника)
const AGE := {"ural_prm": [0.55, 0.45, 0.35], "grader": [0.45, 0.45, 0.3], "grader2": [0.4, 0.4, 0.25], "loader": [0.45, 0.5, 0.35], "dozer": [0.45, 0.55, 0.4], "excavator": [0.35, 0.45, 0.25], "drill": [0.35, 0.45, 0.3], "kamaz_bus": [0.35, 0.35, 0.25], "uaz": [0.45, 0.45, 0.35]}
static var _mats := {}
static var _mesh := {}
static var _wear: Texture2D
## Карта износа из фотосканов; пока картинка не прошла импорт — читается с диска
static func wear() -> Texture2D:
	if _wear != null: return _wear
	const P := "res://assets/textures/wear/wear_atlas.png"
	if ResourceLoader.exists(P): _wear = load(P)
	else: var im := Image.load_from_file(ProjectSettings.globalize_path(P)); im.generate_mipmaps(); _wear = ImageTexture.create_from_image(im)
	return _wear
static var _done := {}      # размеченные сетки

static func apply(root: Node3D, kind: String, k: float, h: float) -> void:
	var A: Array = AGE.get(kind, [0.45, 0.5, 0.35]); var L: Array = []; var J: Array = []; var seen := {}
	for mi: MeshInstance3D in root.find_children("*", "MeshInstance3D", true, false):
		if mi.name == "BladePrism" or mi.has_meta("decal") or mi.mesh is QuadMesh or mi.mesh == null: continue
		L.append(mi)
		if _own(mi.mesh) and not _mesh.has(mi.mesh) and not seen.has(mi.mesh): seen[mi.mesh] = true; J.append(mi.mesh)
	if not J.is_empty():
		DirAccess.make_dir_recursive_absolute(DIR); var R: Array = []; R.resize(J.size()); var S: Array = J.map(func(m: ArrayMesh) -> Array: return _read(m))
		var id := WorkerThreadPool.add_group_task(func(i: int) -> void: R[i] = _bake(S[i]), J.size(), -1, true, "кромки техники"); WorkerThreadPool.wait_for_group_task_completion(id)
		for i in J.size(): _mesh[J[i]] = _join(J[i], R[i]); _done[_mesh[J[i]]] = true
	for mi: MeshInstance3D in L:
		var over: Array = []; for i in mi.mesh.get_surface_count(): over.append(mi.get_active_material(i))
		if _mesh.has(mi.mesh): mi.mesh = _mesh[mi.mesh]
		mi.material_overlay = null; var plain := not _done.has(mi.mesh)
		for i in over.size():
			var b := over[i] as BaseMaterial3D
			if b != null and b.has_meta("skin"): continue      # отделка кабины с зерном: слой износа краски стирал рельеф у восьми машин
			if b == null or b.cull_mode == BaseMaterial3D.CULL_FRONT or b.transparency != BaseMaterial3D.TRANSPARENCY_DISABLED or b.shading_mode == BaseMaterial3D.SHADING_MODE_UNSHADED: continue
			mi.set_surface_override_material(i, _mat(b, A, plain)); if mi.material_override == b: mi.material_override = null
		mi.set_instance_shader_parameter("dirt_v", Vector4(k, mi.global_position.y - root.global_position.y, h, 0.38 if kind in ["excavator", "drill", "dozer"] else 1.0))

## сетка, которую можно разметить: гибкие рукава (формы изгиба) и заготовки движка остаются как есть — у них сколов нет
static func _own(m: Mesh) -> bool: return m is ArrayMesh and (m as ArrayMesh).get_blend_shape_count() == 0
static func _mat(b: BaseMaterial3D, A: Array, plain := false) -> ShaderMaterial:
	var key := "%d|%s|%s" % [b.get_instance_id(), A, plain]
	if _mats.has(key): return _mats[key]
	var m := ShaderMaterial.new(); var nm := b.resource_name; m.resource_name = nm; m.shader = SH_COAT if b.clearcoat_enabled else SH; var c := b.albedo_color; var paint := b.clearcoat_enabled or nm.begins_with("paint") or nm in ["body", "van", "crane", "yel", "white"]
	m.set_shader_parameter("albedo", c); m.set_shader_parameter("rough", b.roughness); m.set_shader_parameter("metal", b.metallic); m.set_shader_parameter("spec", b.metallic_specular)
	m.set_shader_parameter("wear_tex", wear())
	if b.albedo_texture != null: m.set_shader_parameter("albedo_tex", b.albedo_texture)
	if b.emission_enabled: m.set_shader_parameter("emit", b.emission * b.emission_energy_multiplier)
	var P := {"fade": 0.0, "chip": 0.0, "rust": 0.0, "bare": 0.0, "buckle": 0.0, "dusty": 1.0}
	if nm == "dark": P = {"fade": A[0] * 0.9, "chip": A[1], "rust": A[2], "bare": 0.15, "buckle": 0.35, "dusty": 1.2}
	elif paint: P = {"fade": A[0], "chip": A[1], "rust": A[2], "bare": 0.0, "buckle": 0.55 if nm in ["body", "van"] else 0.25, "dusty": 0.9}
	elif nm == "blade": P = {"fade": 0.3, "chip": 1.0, "rust": A[2], "bare": 1.0, "buckle": 0.5, "dusty": 0.9}
	elif b.metallic > 0.5: P = {"fade": 0.0, "chip": 0.0, "rust": A[2] * (0.25 if nm in ["bright", "chrome", "mirror", "lens"] else 0.8), "bare": 1.0, "buckle": 0.0, "dusty": 0.35 if nm in ["bright", "chrome", "mirror", "lens"] else 1.0}
	elif nm == "rubber" or nm == "track": P.dusty = 0.62; P.fade = 0.35
	elif nm in ["amber", "red", "lens", "screen", "green"]: P.dusty = 0.45
	else: P.fade = 0.35 * A[0]; P.chip = 0.35 * A[1]
	if plain: P.chip = 0.0
	for q: String in P: m.set_shader_parameter(q, P[q])
	_mats[key] = m; return m

## ---- разметка сетки ----
static func _read(m: ArrayMesh) -> Array:
	var o: Array = []; for i in m.get_surface_count(): o.append(m.surface_get_arrays(i) if m.surface_get_primitive_type(i) == Mesh.PRIMITIVE_TRIANGLES else [])
	return o
static func _path(S: Array) -> String:
	var h := VER; for a: Array in S: h = hash([h, a[Mesh.ARRAY_VERTEX] if not a.is_empty() else 0, a[Mesh.ARRAY_INDEX] if not a.is_empty() else 0])
	return "%s/%x.bin" % [DIR, h]
static func _bake(S: Array) -> Array:
	var f := _path(S)
	if FileAccess.file_exists(f):
		var r := FileAccess.open_compressed(f, FileAccess.READ, FileAccess.COMPRESSION_ZSTD); if r != null: var q: Variant = r.get_var(); r.close(); if q is Array and q.size() == S.size(): return q
	var out: Array = []; for a: Array in S: out.append(_edges(a) if not a.is_empty() else [])
	var w := FileAccess.open_compressed(f + ".tmp", FileAccess.WRITE, FileAccess.COMPRESSION_ZSTD); if w != null: w.store_var(out); w.close(); DirAccess.rename_absolute(f + ".tmp", f)
	return out
## Одна поверхность → [откуда вершина, индексы, расстояния ×4 half]. Грани с острой кромкой получают свои вершины, гладкие остаются общими
static func _edges(a: Array) -> Array:
	var V: PackedVector3Array = a[Mesh.ARRAY_VERTEX]; var I: PackedInt32Array = a[Mesh.ARRAY_INDEX] if a[Mesh.ARRAY_INDEX] != null else PackedInt32Array()
	if I.is_empty(): I.resize(V.size()); for i in V.size(): I[i] = i
	var W := PackedInt32Array(); W.resize(V.size()); var key := {}      # общие точки: 0,1 мм
	for i in V.size():
		var q := Vector3i((V[i] * 10000.0).round()); var id: int = key.get(q, -1)
		if id < 0: id = key.size(); key[q] = id
		W[i] = id
	key.clear(); var nt := I.size() / 3; var N := PackedVector3Array(); N.resize(nt); var E := {}; var par := PackedInt32Array(); par.resize(W.size()); for i in par.size(): par[i] = i
	for t in nt:
		var i0 := I[t * 3]; var i1 := I[t * 3 + 1]; var i2 := I[t * 3 + 2]; N[t] = (V[i2] - V[i0]).cross(V[i1] - V[i0]).normalized()
		for j in 3:
			var x := W[I[t * 3 + j]]; var y := W[I[t * 3 + (j + 1) % 3]]; if x == y: continue
			var k := (mini(x, y) << 32) | maxi(x, y); if E.has(k): E[k] = (E[k] << 24) | (t + 1) if E[k] < (1 << 24) else E[k]
			else: E[k] = t + 1
			var rx := x; while par[rx] != rx: par[rx] = par[par[rx]]; rx = par[rx]
			var ry := y; while par[ry] != ry: par[ry] = par[par[ry]]; ry = par[ry]
			if rx != ry: par[maxi(rx, ry)] = mini(rx, ry)
	var src := PackedInt32Array(); var idx := PackedInt32Array(); var cu := PackedFloat32Array(); var same := PackedInt32Array(); same.resize(V.size()); same.fill(-1)
	for t in nt:
		var D := [9.0, 9.0, 9.0]; var hot := false; var P := [V[I[t * 3]], V[I[t * 3 + 1]], V[I[t * 3 + 2]]]; var ar: float = ((P[1] as Vector3) - P[0]).cross((P[2] as Vector3) - P[0]).length()
		for j in 3:
			var x := W[I[t * 3 + j]]; var y := W[I[t * 3 + (j + 1) % 3]]; if x == y: continue
			var q: int = E[(mini(x, y) << 32) | maxi(x, y)]; var ln: float = ((P[(j + 1) % 3] as Vector3) - P[j]).length(); var hh := ar / maxf(ln, 1e-6); var off := -1.0      # высота грани над кромкой
			if q < (1 << 24): off = 0.0      # край листа
			else:
				var o := (q & 0xFFFFFF) - 1; if o == t: o = (q >> 24) - 1
				var cs := clampf(N[t].dot(N[o]), -1.0, 1.0); if cs > 0.985: continue
				var far := V[I[o * 3]]; for v in 3: var z := W[I[o * 3 + v]]; if z != x and z != y: far = V[I[o * 3 + v]]
				if N[t].dot(far - (P[j] as Vector3)) > -1e-6: continue      # вогнутая
				var an := acos(cs); if an > 0.61: off = 0.0
				elif an / maxf(hh, 1e-4) > 25.0: off = 0.005 * (1.0 - an / 0.7)      # скругление радиусом меньше 40 мм
			if off >= 0.0: hot = true; D[j] = [hh, off]
		var rx := W[I[t * 3]]; while par[rx] != rx: rx = par[rx]
		var rn := fposmod(sin(float(rx) * 12.9898 + V.size()) * 43758.5453, 1.0)
		if not hot:
			for j in 3:
				var i := I[t * 3 + j]
				if same[i] < 0: same[i] = src.size(); src.append(i); cu.append_array([9.0, 9.0, 9.0, rn])
				idx.append(same[i])
			continue
		for j in 3:
			var c := [9.0, 9.0, 9.0, rn]
			for q in 3: if D[q] is Array: c[q] = (D[q][0] if (q + 2) % 3 == j else 0.0) + D[q][1]
			idx.append(src.size()); src.append(I[t * 3 + j]); cu.append_array(c)
	return [src, idx, cu]
static func _join(m: ArrayMesh, R: Array) -> ArrayMesh:
	var o := ArrayMesh.new(); o.resource_name = m.resource_name
	for i in m.get_surface_count():
		var a := m.surface_get_arrays(i)
		if R[i].is_empty(): o.add_surface_from_arrays(m.surface_get_primitive_type(i), a); o.surface_set_material(i, m.surface_get_material(i)); continue
		var src: PackedInt32Array = R[i][0]; var b: Array = []; b.resize(Mesh.ARRAY_MAX); var fl := Mesh.ARRAY_CUSTOM_RGBA_HALF << Mesh.ARRAY_FORMAT_CUSTOM0_SHIFT
		for ch: int in [Mesh.ARRAY_VERTEX, Mesh.ARRAY_NORMAL, Mesh.ARRAY_TEX_UV, Mesh.ARRAY_TEX_UV2, Mesh.ARRAY_COLOR]:
			if a[ch] == null: continue
			var A: Variant = a[ch]; var B: Variant = A.duplicate(); B.resize(src.size()); for j in src.size(): B[j] = A[src[j]]
			b[ch] = B
		var cu: PackedFloat32Array = R[i][2]; var hb := PackedByteArray(); hb.resize(cu.size() * 2); for j in cu.size(): hb.encode_half(j * 2, cu[j])
		b[Mesh.ARRAY_CUSTOM0] = hb; b[Mesh.ARRAY_INDEX] = R[i][1]; o.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, b, [], {}, fl); o.surface_set_material(i, m.surface_get_material(i))
	return o
