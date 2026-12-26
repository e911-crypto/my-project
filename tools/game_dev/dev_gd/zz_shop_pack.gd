extends SceneTree
## Разовый перевод сеток make_vending.py / make_atm.py (.bin) в assets/shop/<имя>.res с упрощениями по дальности.

func _init() -> void:
	for path: String in OS.get_cmdline_user_args():
		_one(path)
	quit()

func _one(path: String) -> void:
	var f: FileAccess = FileAccess.open(path, FileAccess.READ)
	var hl: int = f.get_32()
	var head: Array = JSON.parse_string(f.get_buffer(hl).get_string_from_utf8())
	var blob: PackedByteArray = f.get_buffer(f.get_length() - 4 - hl)
	var imp: ImporterMesh = ImporterMesh.new()
	var flags: int = Mesh.ARRAY_CUSTOM_RGBA8_UNORM << Mesh.ARRAY_FORMAT_CUSTOM0_SHIFT
	for d: Dictionary in head:
		var nv: int = int(d.nv)
		var ni: int = int(d.ni)
		var o: Array = d.off
		var a: Array = []
		a.resize(Mesh.ARRAY_MAX)
		a[Mesh.ARRAY_VERTEX] = _v3(blob, int(o[0]), nv)
		a[Mesh.ARRAY_NORMAL] = _v3(blob, int(o[1]), nv)
		a[Mesh.ARRAY_TEX_UV] = _v2(blob, int(o[2]), nv)
		a[Mesh.ARRAY_TEX_UV2] = _v2(blob, int(o[3]), nv)
		var c: PackedFloat32Array = blob.slice(int(o[4]), int(o[4]) + nv * 16).to_float32_array()
		var col: PackedColorArray = PackedColorArray()
		col.resize(nv)
		for i: int in nv:
			col[i] = Color(c[i * 4], c[i * 4 + 1], c[i * 4 + 2], c[i * 4 + 3])
		a[Mesh.ARRAY_COLOR] = col
		a[Mesh.ARRAY_CUSTOM0] = blob.slice(int(o[5]), int(o[5]) + nv * 4)
		a[Mesh.ARRAY_INDEX] = blob.slice(int(o[6]), int(o[6]) + ni * 4).to_int32_array()
		imp.add_surface(Mesh.PRIMITIVE_TRIANGLES, a, [], {}, null, str(d.name), flags)
	imp.generate_lods(25.0, 60.0, [])
	var info: String = ""
	for i: int in imp.get_surface_count():
		info += " %s:" % imp.get_surface_name(i)
		for k: int in imp.get_surface_lod_count(i):
			info += " %d" % (imp.get_surface_lod_indices(i, k).size() / 3)
	var mesh: ArrayMesh = imp.get_mesh()
	var out: String = "res://assets/shop/%s.res" % path.get_file().get_basename()
	print("УПАКОВКА ", out, " запись ", ResourceSaver.save(mesh, out, ResourceSaver.FLAG_COMPRESS), " упрощения", info)

func _v3(b: PackedByteArray, o: int, n: int) -> PackedVector3Array:
	return b.slice(o, o + n * 12).to_vector3_array()

func _v2(b: PackedByteArray, o: int, n: int) -> PackedVector2Array:
	return b.slice(o, o + n * 8).to_vector2_array()
