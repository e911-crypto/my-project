extends SceneTree
## Разовый перевод boots/out/boot.bin в assets/wear/boot.res (с касательными).

func _init() -> void:
	var f: FileAccess = FileAccess.open(OS.get_cmdline_user_args()[0], FileAccess.READ)
	var hl: int = f.get_32()
	var head: Array = JSON.parse_string(f.get_buffer(hl).get_string_from_utf8())
	var blob: PackedByteArray = f.get_buffer(f.get_length() - 4 - hl)
	var imp: ImporterMesh = ImporterMesh.new()
	for d: Dictionary in head:
		var nv: int = int(d.nv)
		var ni: int = int(d.ni)
		var o: int = int(d.off)
		var v: PackedFloat32Array = blob.slice(o, o + nv * 12).to_float32_array()
		var n: PackedFloat32Array = blob.slice(o + nv * 12, o + nv * 24).to_float32_array()
		var u: PackedFloat32Array = blob.slice(o + nv * 24, o + nv * 32).to_float32_array()
		var t: PackedInt32Array = blob.slice(o + nv * 32, o + nv * 32 + ni * 4).to_int32_array()
		var st: SurfaceTool = SurfaceTool.new()
		st.begin(Mesh.PRIMITIVE_TRIANGLES)
		for i: int in nv:
			st.set_normal(Vector3(n[i * 3], n[i * 3 + 1], n[i * 3 + 2]))
			st.set_uv(Vector2(u[i * 2], u[i * 2 + 1]))
			st.add_vertex(Vector3(v[i * 3], v[i * 3 + 1], v[i * 3 + 2]))
		for k: int in t:
			st.add_index(k)
		st.generate_tangents()
		imp.add_surface(Mesh.PRIMITIVE_TRIANGLES, st.commit_to_arrays(), [], {}, null, str(d.name))
	imp.generate_lods(25.0, 60.0, [])
	for i: int in imp.get_surface_count():
		print("  ", imp.get_surface_name(i), " упрощений ", imp.get_surface_lod_count(i))
	var mesh: ArrayMesh = imp.get_mesh()
	print("поверхностей ", mesh.get_surface_count(), " запись ", ResourceSaver.save(mesh, "res://assets/wear/boot.res", ResourceSaver.FLAG_COMPRESS))
	quit()
