extends SceneTree
## Выгрузка всех сеток машины в осях мира для проверки взаимных пересечений: --script … -- <вид> <файл>; разбор — tools_py/clash.py
func _init() -> void:
	var a: PackedStringArray = OS.get_cmdline_user_args()
	await process_frame
	var v: Node3D = load("res://scripts/sim/aux_vehicle.gd").create({"number": "П-1", "model": a[0], "kind": a[0]})
	root.add_child(v)
	for i: int in 4:
		await process_frame
	if v.find_child("Wipers", true, false) == null:
		var w: Node = load("res://scripts/world/wipers.gd").fit(v)
		if w != null:
			w.pose(0.0)
	var f: FileAccess = FileAccess.open(a[1], FileAccess.WRITE)
	var n: int = 0
	for g: MeshInstance3D in v.find_children("*", "MeshInstance3D", true, false):
		if g.mesh == null or not g.is_visible_in_tree() or g.has_meta("decal"):
			continue
		for i: int in g.mesh.get_surface_count():
			var A: Array = g.mesh.surface_get_arrays(i)
			var V: PackedVector3Array = g.global_transform * (A[Mesh.ARRAY_VERTEX] as PackedVector3Array)
			var I: PackedInt32Array = A[Mesh.ARRAY_INDEX] if A[Mesh.ARRAY_INDEX] != null else PackedInt32Array(range(V.size()))
			var mt: Material = g.get_active_material(i)
			f.store_pascal_string("%s|%s" % [v.get_path_to(g), mt.resource_name if mt != null else "-"])
			f.store_32(V.size())
			f.store_32(I.size())
			f.store_buffer(V.to_byte_array())
			f.store_buffer(I.to_byte_array())
			n += 1
	f.close()
	print("ВЫГРУЖЕНО поверхностей: ", n)
	quit()
