extends SceneTree
## Проводка площадки в отделанном помещении — выгрузка для проверки пересечений: --script … -- <файл> <комната .scn> <функция плана> ox oz
func _init() -> void:
	var a: PackedStringArray = OS.get_cmdline_user_args()
	await process_frame
	var src: GDScript = GDScript.new()
	src.source_code = "extends SiteCables\nfunc g(_x: float, _z: float) -> float:\n\treturn 0.0\n"
	src.reload()
	var s: Node3D = src.new()
	s.set("M", (load("res://scripts/models/kit.gd") as GDScript).call("mats"))
	root.add_child(s)
	(load("res://scripts/world/site_cables_plan.gd") as GDScript).call(a[2], s)
	s.call("flush")
	s.position = -Vector3(float(a[3]), 0.0, float(a[4]))
	var r: Node3D = (load("res://assets/rooms/%s.scn" % a[1]) as PackedScene).instantiate()
	root.add_child(r)
	await process_frame
	var f: FileAccess = FileAccess.open(a[0], FileAccess.WRITE)
	var n: int = 0
	for z: Array in [["shop/", r], ["job/", s]]:
		for g: MeshInstance3D in (z[1] as Node).find_children("*", "MeshInstance3D", true, false):
			if g.mesh == null:
				continue
			for i: int in g.mesh.get_surface_count():
				var A: Array = g.mesh.surface_get_arrays(i)
				if A.is_empty() or A[Mesh.ARRAY_VERTEX] == null:
					continue
				var V: PackedVector3Array = g.global_transform * (A[Mesh.ARRAY_VERTEX] as PackedVector3Array)
				var I: PackedInt32Array = A[Mesh.ARRAY_INDEX] if A[Mesh.ARRAY_INDEX] != null else PackedInt32Array(range(V.size()))
				var mt: Material = g.get_active_material(i)
				f.store_pascal_string("%s%s/%d|%s" % [z[0], g.name, i, mt.resource_name if mt != null else "-"])
				f.store_32(V.size())
				f.store_32(I.size())
				f.store_buffer(V.to_byte_array())
				f.store_buffer(I.to_byte_array())
				n += 1
	f.close()
	print("ВЫГРУЖЕНО поверхностей: ", n)
	quit()
