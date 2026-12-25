extends SceneTree
## Сборка помещения из выгрузки (tools/blender/rm_pack.py → <папка>/<имя>.bin/.json) в готовый assets/rooms/<имя>.scn:
## godot --headless --path . -s scripts/dev/room_build.gd -- canteen <папка с выгрузкой>/
const DIR := "res://assets/rooms/"
var f: FileAccess
var js: Dictionary
func _fl(o: float, n: int) -> PackedFloat32Array: f.seek(int(o)); return f.get_buffer(n * 4).to_float32_array()
func _v3(o: float, n: int) -> PackedVector3Array: f.seek(int(o)); return bytes_to_var(_hdr(TYPE_PACKED_VECTOR3_ARRAY, n) + f.get_buffer(n * 12))
func _v2(o: float, n: int) -> PackedVector2Array: f.seek(int(o)); return bytes_to_var(_hdr(TYPE_PACKED_VECTOR2_ARRAY, n) + f.get_buffer(n * 8))
func _hdr(t: int, n: int) -> PackedByteArray: var b := PackedByteArray(); b.resize(8); b.encode_u32(0, t); b.encode_u32(4, n); return b
func _tex(p: String) -> Texture2D: return load(p)
func _c3(a: Array) -> Vector3: return Vector3(a[0], a[1], a[2])
func mat(k: String, kind: String) -> ShaderMaterial:
	var d: Dictionary = js.mats[k]; var m := ShaderMaterial.new(); m.resource_name = k; var c := Color(d.c[0], d.c[1], d.c[2])
	if d.has("glass"):
		m.shader = load("res://shaders/window_glass.gdshader"); m.set_shader_parameter("outdoor", false); m.set_shader_parameter("dust", 0.0); m.set_shader_parameter("panes", 1.0); m.set_shader_parameter("tint", _c3([c.srgb_to_linear().r, c.srgb_to_linear().g, c.srgb_to_linear().b]))
		if int(d.glass) == 2: m.set_shader_parameter("smoke", Vector3(0.10, 0.30, 0.24)); m.set_shader_parameter("smoke_a", 0.55)
		return m
	m.shader = load("res://shaders/interior%s.gdshader" % ("_frost" if d.has("frost") else "_2s" if d.has("leaf") else "")); m.set_shader_parameter("tint", c); m.set_shader_parameter("src_mode", {"vt": 0, "lm": 1, "dyn": 2}[kind]); m.set_shader_parameter("mx", Vector2(js.mx[0], js.mx[1])); m.set_shader_parameter("e_avg", js.e_avg)
	m.set_shader_parameter("rough", d.r); m.set_shader_parameter("metal", d.m)
	for q in [["d", "t_d"], ["n", "t_n"], ["q", "t_q"]]:
		if d.has(q[0]): m.set_shader_parameter(q[1], _tex(d[q[0]]))
	if d.has("scan"): m.set_shader_parameter("uv_mode", 2); m.set_shader_parameter("rough_only", d.has("rq"))
	elif d.has("uv"): m.set_shader_parameter("uv_mode", 1); m.set_shader_parameter("scale", 1.0 / float(d.get("uvs", 1.0)))
	else: m.set_shader_parameter("scale", d.get("s", 1.0))
	if d.has("nk"): m.set_shader_parameter("nk", d.nk)
	if d.has("g"): m.set_shader_parameter("grain", int(d.g))
	if d.has("tile"): var t: Array = d.tile; m.set_shader_parameter("tile", Vector4(t[0], t[1], t[2], t[3])); m.set_shader_parameter("tile_o", Vector2(t[4], t[5])); m.set_shader_parameter("grout", Color(d.gc[0], d.gc[1], d.gc[2])); m.set_shader_parameter("tile_var", d.get("tv", 0.0)); m.set_shader_parameter("tile_tilt", d.get("tt", 0.0))
	if d.has("pv"): m.set_shader_parameter("piece_var", d.pv)
	if d.has("e"): m.set_shader_parameter("glow_k", d.e)
	if d.has("el"): m.set_shader_parameter("glow_k", d.el)
	if d.has("dk"): m.set_shader_parameter("dark", d.dk)
	if d.has("trans"): m.set_shader_parameter("trans", d.trans)
	if d.has("frost"): m.set_shader_parameter("frost_a", d.frost)
	return m
func _init() -> void:
	var nm := OS.get_cmdline_user_args()[0]; var src := OS.get_cmdline_user_args()[1]; js = JSON.parse_string(FileAccess.get_file_as_string(src + nm + ".json")); f = FileAccess.open(src + nm + ".bin", FileAccess.READ); var t0 := Time.get_ticks_msec(); var root3 := Node3D.new(); root3.name = nm
	var lms := []; var res := int(js.lm.res)
	for k in ["e", "s"]:
		f.seek(int(js.lm[k])); var raw := f.get_buffer(res * res * 6); var im := Image.create_from_data(res, res, false, Image.FORMAT_RGBH, raw); var ce := im.compress(Image.COMPRESS_BPTC, Image.COMPRESS_SOURCE_GENERIC); print("карта света ", k, " сжатие ", ce, " формат ", im.get_format(), " МБ ", snappedf(im.get_data().size() / 1048576.0, 0.1)); lms.append(ImageTexture.create_from_image(im))
	var mats := {}; var meshes := {}; var tri := 0
	for s in js.surf:
		var kind: String = "vt" if s.kind == "gl" else s.kind; var mk: String = s.mat + "|" + kind
		if not mats.has(mk):
			mats[mk] = mat(s.mat, kind); if kind == "lm": mats[mk].set_shader_parameter("lm_e", lms[0]); mats[mk].set_shader_parameter("lm_s", lms[1])
		var n := int(s.nv); var a := []; a.resize(Mesh.ARRAY_MAX); a[Mesh.ARRAY_VERTEX] = _v3(s.P, n); a[Mesh.ARRAY_NORMAL] = _v3(s.N, n); a[Mesh.ARRAY_TEX_UV] = _v2(s.UV, n); f.seek(int(s.I)); a[Mesh.ARRAY_INDEX] = f.get_buffer(int(s.ni) * 4).to_int32_array(); var fl := 0
		if s.has("U2"): a[Mesh.ARRAY_TEX_UV2] = _v2(s.U2, n)
		if s.has("E"):
			f.seek(int(s.E)); a[Mesh.ARRAY_CUSTOM0] = f.get_buffer(n * 4); f.seek(int(s.S)); a[Mesh.ARRAY_CUSTOM1] = f.get_buffer(n * 4); fl = (Mesh.ARRAY_CUSTOM_RGBA8_UNORM << Mesh.ARRAY_FORMAT_CUSTOM0_SHIFT) | (Mesh.ARRAY_CUSTOM_RGBA8_UNORM << Mesh.ARRAY_FORMAT_CUSTOM1_SHIFT)
		var key: String = ("подвижное|" + s.obj) if s.has("obj") else "%s|%s|%s" % [js.zones[int(s.zone)].name, "стекло" if s.kind == "gl" else "крупное" if s.kind == "lm" else "мелочь" if s.small else "мебель", ""]
		if not meshes.has(key): meshes[key] = ImporterMesh.new()
		(meshes[key] as ImporterMesh).add_surface(Mesh.PRIMITIVE_TRIANGLES, a, [], {}, mats[mk], s.mat, fl); tri += int(s.ni) / 3
	for key: String in meshes:
		var im: ImporterMesh = meshes[key]; if key.contains("ме"): im.generate_lods(25.0, 60.0, [])
		var mi := MeshInstance3D.new(); mi.name = key.replace("|", "_").trim_suffix("_"); mi.mesh = im.get_mesh(); root3.add_child(mi); mi.owner = root3
	# столкновения: крупные поверхности сеткой, стулья — коробками
	var sb := StaticBody3D.new(); sb.name = "столкновения"; root3.add_child(sb); sb.owner = root3; var cs := CollisionShape3D.new(); var cp := ConcavePolygonShape3D.new(); cp.set_faces(_v3(js.col_tris.o, int(js.col_tris.n))); cs.shape = cp; sb.add_child(cs); cs.owner = root3
	for b in js.col_box: var c2 := CollisionShape3D.new(); var bs := BoxShape3D.new(); bs.size = Vector3(b[3] - b[0], b[4] - b[1], b[5] - b[2]); c2.shape = bs; c2.position = Vector3(b[3] + b[0], b[4] + b[1], b[5] + b[2]) * 0.5; sb.add_child(c2); c2.owner = root3
	root3.set_meta("lamps", js.lamps); root3.set_meta("zones", js.zones); root3.set_meta("e_avg", js.e_avg); var ps := PackedScene.new(); ps.pack(root3); var tmp := DIR + nm + ".new.scn"; var er := ResourceSaver.save(ps, tmp, ResourceSaver.FLAG_COMPRESS); DirAccess.rename_absolute(ProjectSettings.globalize_path(tmp), ProjectSettings.globalize_path(DIR + nm + ".scn"))
	print("СБОРКА ", nm, ": сеток ", meshes.size(), ", материалов ", mats.size(), ", граней ", tri, ", запись ", er, ", МБ ", snappedf(FileAccess.get_file_as_bytes(DIR + nm + ".scn").size() / 1048576.0, 0.1), ", ", Time.get_ticks_msec() - t0, " мс"); quit()
