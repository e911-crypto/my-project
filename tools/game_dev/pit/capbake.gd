extends RefCounted
static func run(m: Node, only: Array) -> void:
	DirAccess.make_dir_recursive_absolute("res://assets/snowcap")
	var done: Dictionary = {}
	for v: Variant in m.vehicles:
		if not is_instance_valid(v) or not (v is Node3D) or done.has(str(v.get("kind"))) or (not only.is_empty() and not only.has(str(v.get("kind")))):
			continue
		var t: int = Time.get_ticks_msec()
		done[str(v.get("kind"))] = true
		var R: Array = SnowCapBake.bake(v)
		var o: SnowCapSet = SnowCapSet.new()
		var tri: int = 0
		for q: Array in R:
			o.paths.append(q[0])
			o.meshes.append(q[1])
			tri += (q[1] as ArrayMesh).surface_get_array_index_len(0) / 3
		if not R.is_empty():
			ResourceSaver.save(o, "res://assets/snowcap/%s.res" % str(v.get("kind")), ResourceSaver.FLAG_COMPRESS)
		print("ШАПКА ", v.get("kind"), " частей ", R.size(), " ", o.paths, " граней ", tri, " за ", Time.get_ticks_msec() - t, " мс")
	print("ШАПКИ — всё")
