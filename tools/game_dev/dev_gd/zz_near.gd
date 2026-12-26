extends SceneTree
## Что стоит у точки: --script … -- вид x y z r (оси машины)
func _init() -> void:
	var a: PackedStringArray = OS.get_cmdline_user_args()
	await process_frame
	var v: Node3D = load("res://scripts/sim/aux_vehicle.gd").create({"number": "П-1", "model": a[0], "kind": a[0]})
	root.add_child(v)
	await process_frame
	var p: Vector3 = Vector3(float(a[1]), float(a[2]), float(a[3]))
	var r: float = float(a[4])
	for g: MeshInstance3D in v.find_children("*", "MeshInstance3D", true, false):
		if g.mesh == null: continue
		var t: Transform3D = g.global_transform
		for i: int in g.mesh.get_surface_count():
			var V: PackedVector3Array = g.mesh.surface_get_arrays(i)[Mesh.ARRAY_VERTEX]
			var n: int = 0
			var lo: Vector3 = Vector3.INF
			var hi: Vector3 = -Vector3.INF
			for q: Vector3 in V:
				var w: Vector3 = t * q
				if w.distance_to(p) < r:
					n += 1
					lo = lo.min(w)
					hi = hi.max(w)
			if n > 0:
				var mt: Material = g.get_active_material(i)
				print("РЯДОМ %s [%s] вершин %d из %d, %v … %v" % [v.get_path_to(g), mt.resource_name if mt != null else "-", n, V.size(), lo, hi])
	quit()
