extends SceneTree
## Разовая проверка: какие поверхности abk_c попадают в заданные объёмы.

func _init() -> void:
	var sc: Node3D = (load("res://assets/rooms/abk_c.scn") as PackedScene).instantiate()
	var boxes: Dictionary = {
		"авт1": AABB(Vector3(-2.449, 0.416, 2.83), Vector3(0.80, 2.0, 0.94)),
		"авт2": AABB(Vector3(-2.449, 0.416, 3.88), Vector3(0.80, 2.0, 0.94)),
		"диван": AABB(Vector3(1.35, 0.416, -4.45), Vector3(1.099, 1.0, 2.2)),
		"раст1": AABB(Vector3(1.6, 0.416, -2.3), Vector3(0.849, 1.6, 0.65)),
		"раст2": AABB(Vector3(1.5, 0.416, -5.2), Vector3(0.949, 2.4, 0.9)),
		"табло": AABB(Vector3(2.38, 1.4, -4.4), Vector3(0.069, 1.5, 2.2)),
		"розетки": AABB(Vector3(-2.46, 0.6, 0.95), Vector3(0.05, 0.4, 5.0)),
	}
	for c: Node in sc.get_children():
		if not c is MeshInstance3D:
			continue
		var mi: MeshInstance3D = c
		for i: int in mi.mesh.get_surface_count():
			var a: Array = mi.mesh.surface_get_arrays(i)
			var v: PackedVector3Array = a[Mesh.ARRAY_VERTEX]
			var idx: PackedInt32Array = a[Mesh.ARRAY_INDEX]
			var m: Material = mi.mesh.surface_get_material(i)
			for k: String in boxes:
				var b: AABB = boxes[k]
				var n: int = 0
				var lo: Vector3 = Vector3.ONE * 99.0
				var hi: Vector3 = Vector3.ONE * -99.0
				for t: int in range(0, idx.size(), 3):
					if b.has_point(v[idx[t]]) and b.has_point(v[idx[t + 1]]) and b.has_point(v[idx[t + 2]]):
						n += 1
						for q: int in 3:
							lo = lo.min(v[idx[t + q]])
							hi = hi.max(v[idx[t + q]])
				if n > 0:
					print("%s | %s | %s | граней %d | %.3v … %.3v" % [k, mi.name, m.resource_name if m else "-", n, lo, hi])
	print("пересчёт ", sc.get_meta("e_avg"), " ламп ", sc.get_meta("lamps"))
	quit()
