extends RefCounted
## Что рисуется внутри коробки x0 z0 x1 z1 на высотах y0…y1: имена узлов, рамки, путь (поиск грунта сквозь пол)
static func run(m: Node, a: PackedStringArray) -> void:
	var box: AABB = AABB(Vector3(float(a[0]), float(a[4]), float(a[1])), Vector3(float(a[2]) - float(a[0]), float(a[5]) - float(a[4]), float(a[3]) - float(a[1])))
	for g: GeometryInstance3D in m.find_children("*", "GeometryInstance3D", true, false):
		if not g.is_visible_in_tree():
			continue
		var n: int = 0
		var hi: float = -INF
		if g is MeshInstance3D and (g as MeshInstance3D).mesh != null and (g.global_transform * g.get_aabb()).intersects(box):
			var mi: MeshInstance3D = g
			for s: int in mi.mesh.get_surface_count():
				var A: Array = mi.mesh.surface_get_arrays(s)
				if A.is_empty() or A[Mesh.ARRAY_VERTEX] == null or not A[Mesh.ARRAY_VERTEX] is PackedVector3Array or (A[Mesh.ARRAY_VERTEX] as PackedVector3Array).size() > 600000:
					continue
				for p: Vector3 in A[Mesh.ARRAY_VERTEX]:
					var q: Vector3 = mi.global_transform * p
					if box.has_point(q):
						n += 1
						hi = maxf(hi, q.y)
		elif g is MultiMeshInstance3D and (g as MultiMeshInstance3D).multimesh != null and (g.global_transform * g.get_aabb()).intersects(box):
			var mm: MultiMesh = (g as MultiMeshInstance3D).multimesh
			for i: int in (mm.instance_count if mm.visible_instance_count < 0 else mm.visible_instance_count):
				var q: Vector3 = g.global_transform * mm.get_instance_transform(i).origin
				if box.has_point(q):
					n += 1
					hi = maxf(hi, q.y)
		if n > 0:
			var mt: Material = g.material_override
			if mt == null and g is MeshInstance3D:
				mt = (g as MeshInstance3D).get_active_material(0)
			var sh: String = (mt as ShaderMaterial).shader.resource_path.get_file() if mt is ShaderMaterial and (mt as ShaderMaterial).shader != null else str(mt)
			print("ВНУТРИ ", m.get_path_to(g), " ", g.get_class(), " точек ", n, " верх ", snappedf(hi, 0.01), " | ", sh)
	print("ВНУТРИ конец")
