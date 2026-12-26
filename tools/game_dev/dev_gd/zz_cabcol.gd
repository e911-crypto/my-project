extends SceneTree
## Твёрдые поверхности кабины для вещей, которые в ней лежат (CabPhys): --script … -- <вид> [вид …]
## Треугольники торпедо, стекла, пола и сидений в осях кабины; вершины сведены по ячейкам (у торпедо 5 мм, дальше 30 мм) к настоящей вершине ячейки, поэтому поверхность не ступенчатая. Итог — props/cabin/col_<вид>.res
func _init() -> void:
	await process_frame
	for kd: String in OS.get_cmdline_user_args():
		var v: Node3D = load("res://scripts/sim/aux_vehicle.gd").create({"number": "П-1", "model": kd, "kind": kd})
		root.add_child(v)
		await process_frame
		await process_frame
		var c: Node3D = v.find_child("CabinThings", true, false)
		if c == null:
			print("КАБИНА ", kd, ": вещей нет")
			continue
		var cab: Node3D = c.get_parent()
		var inv: Transform3D = cab.global_transform.affine_inverse()
		var P: Vector3 = Vector3.ZERO
		var n: int = 0
		for q: Node in c.get_children():
			if str(q.name) in ["journal", "gloves"]:
				P += inv * (q as Node3D).global_position
				n += 1
		P /= maxf(n, 1.0)
		var zone: AABB = AABB(Vector3(-1.15, P.y - 0.95, P.z - 0.95), Vector3(2.3, 1.45, 1.75))
		var fine: AABB = AABB(Vector3(-1.0, P.y - 0.10, P.z - 0.30), Vector3(2.0, 0.55, 0.75))
		var F: PackedVector3Array = PackedVector3Array()
		var all: int = 0
		var by: Dictionary = {}
		for g: MeshInstance3D in cab.find_children("*", "MeshInstance3D", true, false):
			var nm: String = str(cab.get_path_to(g))
			if g.mesh == null or not g.is_visible_in_tree() or g.has_meta("decal") or nm.contains("CabinThings/journal") or nm.contains("CabinThings/gloves") or nm.contains("CabinThings/pen") or nm.contains("thing_") and (nm.contains("cord") or nm.contains("fan_rot")) or nm.contains("wiper") or nm.contains("Wiper") or nm.contains("steer") or nm.contains("charm") or nm.contains("Charm") or nm.contains("lag") or nm.contains("elt"):
				continue
			var t: Transform3D = inv * g.global_transform
			if not (t * g.get_aabb()).intersects(zone):
				continue
			var seen: Dictionary = {}
			var cells: Dictionary = {}
			for i: int in g.mesh.get_surface_count():
				if g.mesh is ArrayMesh and (g.mesh as ArrayMesh).surface_get_primitive_type(i) != Mesh.PRIMITIVE_TRIANGLES:
					continue
				var A: Array = g.mesh.surface_get_arrays(i)
				var V: PackedVector3Array = t * (A[Mesh.ARRAY_VERTEX] as PackedVector3Array)
				var I: PackedInt32Array = A[Mesh.ARRAY_INDEX] if A[Mesh.ARRAY_INDEX] != null else PackedInt32Array(range(V.size()))
				for k: int in range(0, I.size(), 3):
					var a: Vector3 = V[I[k]]
					var b: Vector3 = V[I[k + 1]]
					var d: Vector3 = V[I[k + 2]]
					if not zone.has_point((a + b + d) / 3.0):
						continue
					all += 1
					var s: float = 0.005 if fine.has_point((a + b + d) / 3.0) else 0.030
					a = _cell(cells, a, s)
					b = _cell(cells, b, s)
					d = _cell(cells, d, s)
					if (b - a).cross(d - a).length_squared() < 1e-14:
						continue
					var key: Array = [a, b, d]
					key.sort()
					if seen.has(key):
						continue
					seen[key] = true
					F.append_array([a * 50.0, b * 50.0, d * 50.0])
			by[nm] = seen.size()
		var sh: ConcavePolygonShape3D = ConcavePolygonShape3D.new()
		sh.set_faces(F)
		sh.backface_collision = true
		var e: int = ResourceSaver.save(sh, "res://assets/models/props/cabin/col_%s.res" % kd, ResourceSaver.FLAG_COMPRESS)
		var top: Array = by.keys()
		top.sort_custom(func(x: String, y: String) -> bool: return by[x] > by[y])
		print("КАБИНА ", kd, ": граней ", all, " → ", F.size() / 3, ", запись ", e, "; ", top.slice(0, 9).map(func(x: String) -> String: return "%s %d" % [x, by[x]]))
		v.queue_free()
	quit()

func _cell(c: Dictionary, p: Vector3, s: float) -> Vector3:
	var k: Vector4i = Vector4i(roundi(p.x / s), roundi(p.y / s), roundi(p.z / s), roundi(s * 1000.0))
	if not c.has(k):
		c[k] = p
	return c[k]
