class_name WhoAt
extends RefCounted
## Отладка (--who=x,z[;x,z]): какие сетки лежат в этой точке плана — узел, высота, материал. Печатает сверху вниз
static func run(m, q: String) -> void:
	for s in q.split(";", false):
		var c := s.split(","); var x := float(c[0]); var z := float(c[1]); var L := []
		for n: GeometryInstance3D in m.find_children("*", "GeometryInstance3D", true, false):
			var me: Mesh = n.mesh if n is MeshInstance3D else null
			if me == null: continue
			var bb: AABB = n.global_transform * me.get_aabb(); if x < bb.position.x or x > bb.end.x or z < bb.position.z or z > bb.end.z: continue
			for i in me.get_surface_count():
				var A := me.surface_get_arrays(i); var v: PackedVector3Array = A[0]; var ix: PackedInt32Array = A[Mesh.ARRAY_INDEX] if A[Mesh.ARRAY_INDEX] != null else PackedInt32Array(); var cnt := ix.size() if not ix.is_empty() else v.size()
				if cnt > 1500000: continue
				for t in cnt / 3:
					var a := n.global_transform * v[ix[t * 3] if not ix.is_empty() else t * 3]; var b := n.global_transform * v[ix[t * 3 + 1] if not ix.is_empty() else t * 3 + 1]; var d := n.global_transform * v[ix[t * 3 + 2] if not ix.is_empty() else t * 3 + 2]
					var p := Vector2(x, z); var pa := Vector2(a.x, a.z); var pb := Vector2(b.x, b.z); var pc := Vector2(d.x, d.z); if not Geometry2D.point_is_inside_triangle(p, pa, pb, pc): continue
					var nn := (b - a).cross(d - a); if absf(nn.y) < 1e-9: continue
					var y := a.y - ((x - a.x) * nn.x + (z - a.z) * nn.z) / nn.y; var mt: Material = n.material_override if n.material_override != null else n.get_active_material(i) if n is MeshInstance3D else null
					L.append([y, str(n.get_path()).right(70), n.is_visible_in_tree(), mt.shader.resource_path.get_file() if mt is ShaderMaterial and mt.shader != null else (str(mt.albedo_color) if mt is StandardMaterial3D else str(mt)), str(mt.get_shader_parameter("kind")) if mt is ShaderMaterial else ""])
		L.sort_custom(func(a, b): return a[0] > b[0]); print("ТОЧКА ", x, ", ", z, " рельеф ", snappedf(m.terrain.height_at(x, z), 0.001))
		for e in L: print("  ", e)
