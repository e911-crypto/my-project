extends SceneTree
func _init() -> void:
	await process_frame
	var b: MeshInstance3D = TruckV2.part("body")
	for c: Node in b.get_children():
		b.remove_child(c)
		c.free()
	var t: int = Time.get_ticks_msec()
	var m: ArrayMesh = BedLinerBake.bake(b, Vector3(-2.95, -0.75, -2.70), Vector3(2.95, 1.60, 5.00))
	print("ОБШИВКА граней ", m.surface_get_array_index_len(0) / 3 if m.get_surface_count() > 0 else 0, " рамка ", m.get_aabb(), " за ", Time.get_ticks_msec() - t, " мс")
	var A: Array = m.surface_get_arrays(0)
	var st: Array = [0, 0, 0]
	var lo: Vector3 = Vector3.INF
	for i: int in A[0].size():
		var n: Vector3 = A[1][i]
		st[0 if n.y > 0.5 else (1 if n.z < -0.6 else 2)] += 1
	print("вершин: днище ", st[0], ", передняя стенка ", st[1], ", борта ", st[2])
	DirAccess.make_dir_recursive_absolute("res://assets/bedliner")
	ResourceSaver.save(m, "res://assets/bedliner/haul.res", ResourceSaver.FLAG_COMPRESS)
	# разрез по оси: высота днища через 0,5 м
	var o: String = ""
	for z: int in 16:
		var y: float = -9.0
		for i: int in A[0].size():
			if absf(A[0][i].x) < 0.05 and absf(A[0][i].z - (-2.5 + z * 0.5)) < 0.04 and A[1][i].y > 0.2:
				y = maxf(y, A[0][i].y)
		o += " %.2f" % y
	print("профиль днища:", o)
	quit()
