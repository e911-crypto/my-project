extends SceneTree
## Выгрузка обстановки помещения и добавленных предметов в осях здания: --script … -- <файл> <комната .scn> <набор предметов> x0 x1 y0 y1 z0 z1; разбор — tools_py/clash.py <файл> job/
func _init() -> void:
	var a: PackedStringArray = OS.get_cmdline_user_args()
	await process_frame
	var f: FileAccess = FileAccess.open(a[0], FileAccess.WRITE)
	var r: Node3D = (load("res://assets/rooms/%s.scn" % a[1]) as PackedScene).instantiate()
	root.add_child(r)
	var h: Node3D = Node3D.new()
	root.add_child(h)
	load("res://scripts/world/shop_job.gd").build(h, Vector3(0, 0.205, 0), a[2])
	await process_frame
	var n: int = 0
	var zone: AABB = AABB(Vector3(float(a[3]), float(a[5]), float(a[7])), Vector3(float(a[4]) - float(a[3]), float(a[6]) - float(a[5]), float(a[8]) - float(a[7])))
	for z: Array in [["shop/", r], ["job/", h]]:
		for g: MeshInstance3D in (z[1] as Node).find_children("*", "MeshInstance3D", true, false):
			if g.mesh == null or str(g.name) == "shop_shade":
				continue
			for i: int in g.mesh.get_surface_count():
				if g.mesh is ArrayMesh and (g.mesh as ArrayMesh).surface_get_primitive_type(i) != Mesh.PRIMITIVE_TRIANGLES:
					continue
				var A: Array = g.mesh.surface_get_arrays(i)
				var V: PackedVector3Array = g.global_transform * (A[Mesh.ARRAY_VERTEX] as PackedVector3Array)
				var I: PackedInt32Array = A[Mesh.ARRAY_INDEX] if A[Mesh.ARRAY_INDEX] != null else PackedInt32Array(range(V.size()))
				if z[0] == "shop/":
					var J: PackedInt32Array = PackedInt32Array()
					for k: int in range(0, I.size(), 3):
						var b: AABB = AABB(V[I[k]], Vector3.ZERO).expand(V[I[k + 1]]).expand(V[I[k + 2]])
						if b.intersects(zone):
							J.append_array([I[k], I[k + 1], I[k + 2]])
					I = J
				if I.is_empty():
					continue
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
