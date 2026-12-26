extends RefCounted
## Разведка для дворников: у каждой машины — остекление, смотрящее вперёд: плоскость, середина, полуширина и высота в осях машины
static func run(m: Node, _a: PackedStringArray) -> void:
	var seen: Dictionary = {}
	for v: Node in m.vehicles:
		if not is_instance_valid(v) or not (v is Node3D):
			continue
		var key: String = str(v.get("kind")) + "|" + (v.get_script().resource_path as String).get_file() + "|" + str(v.name).rstrip("0123456789-")
		if seen.has(key):
			continue
		seen[key] = true
		var inv: Transform3D = (v as Node3D).global_transform.affine_inverse()
		var fw: Vector3 = inv.basis * (v.fwd() if v.has_method("fwd") else -(v as Node3D).global_basis.z)
		print("МАШИНА ", key, " имя ", v.name, " вперёд ", fw.snappedf(0.01))
		for mi: MeshInstance3D in v.find_children("*", "MeshInstance3D", true, false):
			if mi.mesh == null:
				continue
			for s: int in mi.mesh.get_surface_count():
				var mt: Material = mi.get_active_material(s)
				var nm: String = ""
				if mt is ShaderMaterial and mt.shader != null:
					nm = mt.shader.resource_path.get_file()
				elif mt is StandardMaterial3D and mt.transparency != BaseMaterial3D.TRANSPARENCY_DISABLED:
					nm = "прозрачный " + mt.resource_name
				elif mt != null and (mt.resource_name.to_lower().contains("glass") or mt == Kit.mats().get("glass")):
					nm = "стекло-непрозрачное " + mt.resource_name
				if not (nm.contains("glass") or nm.begins_with("прозр") or nm.begins_with("стек")):
					continue
				var A: Array = mi.mesh.surface_get_arrays(s)
				var X: Transform3D = Transform3D(Basis.from_scale(mi.global_basis.get_scale()), Vector3.ZERO)
				var fw0: Vector3 = fw
				fw = ((mi.global_basis.orthonormalized().inverse()) * ((v as Node3D).global_basis * fw0)).normalized()
				var V: PackedVector3Array = A[Mesh.ARRAY_VERTEX]
				var I: PackedInt32Array = A[Mesh.ARRAY_INDEX] if A[Mesh.ARRAY_INDEX] != null else PackedInt32Array(range(V.size()))
				var C: Dictionary = {}
				for t: int in range(0, I.size() - 2, 3):
					var p0: Vector3 = X * V[I[t]]
					var p1: Vector3 = X * V[I[t + 1]]
					var p2: Vector3 = X * V[I[t + 2]]
					var c: Vector3 = (p1 - p0).cross(p2 - p0) * 0.5
					var ar: float = c.length()
					if ar < 1e-6 or absf(c.dot(fw)) / ar < 0.35:
						continue
					var n: Vector3 = c / ar * signf(c.dot(fw))
					if n.y > 0.94:
						continue
					var k: Vector3i = Vector3i(roundi(n.y * 5.0), roundi(n.x * 5.0), roundi(n.dot((p0 + p1 + p2) / 3.0) * 7.0))
					if not C.has(k):
						C[k] = [0.0, Vector3.ZERO, Vector3(1e9, 1e9, 1e9), Vector3(-1e9, -1e9, -1e9)]
					C[k][0] += ar
					C[k][1] += n * ar
					for p: Vector3 in [p0, p1, p2]:
						C[k][2] = (C[k][2] as Vector3).min(p)
						C[k][3] = (C[k][3] as Vector3).max(p)
				fw = fw0
				for k: Vector3i in C:
					if C[k][0] > 0.12 and not str(v.get_path_to(mi)).contains("far") and not str(mi.name).contains("shade"):
						print("  ", v.get_path_to(mi), " vis ", mi.is_visible_in_tree(), " масштаб ", mi.global_basis.get_scale().snappedf(0.01), " #", s, " ", nm, " d=", snappedf((C[k][1] / C[k][0] as Vector3).normalized().dot(((C[k][2] as Vector3) + (C[k][3] as Vector3)) * 0.5), 0.001), " S=", snappedf(C[k][0], 0.01), " n=", (C[k][1] / C[k][0] as Vector3).snappedf(0.01), " от ", (C[k][2] as Vector3).snappedf(0.01), " до ", (C[k][3] as Vector3).snappedf(0.01))
