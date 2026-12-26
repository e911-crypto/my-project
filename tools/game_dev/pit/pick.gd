extends RefCounted
## run pit/pick.gd <вид> u,v u,v … — что видно в точках кадра 2560×1440: первые попадания луча, материал, высота рельефа и вода
static func run(m, a: PackedStringArray) -> void:
	var c := a[0].split(","); var x := float(c[0]); var z := float(c[2]); var y: float = float(c[1]) if float(c[1]) > -900.0 else m.terrain.height_at(x, z) + 1000.0 + float(c[1])
	m.rig.set_view(Vector3(x, y, z), deg_to_rad(float(c[3])), deg_to_rad(float(c[4])), float(c[5])); var cam: Camera3D = m.rig.cam; cam.force_update_transform(); print("КАМЕРА ", cam.global_position, " fov ", cam.fov)
	var L: Array = m.find_children("*", "GeometryInstance3D", true, false)
	for i in range(1, a.size()):
		var q := a[i].split(","); var p := Vector2(float(q[0]), float(q[1])) * Vector2(m.get_viewport().get_visible_rect().size) / Vector2(2560, 1440); var o := cam.project_ray_origin(p); var d := cam.project_ray_normal(p); var H: Array = []
		for g: GeometryInstance3D in L:
			if not g.is_visible_in_tree() or g is Label3D or g is GPUParticles3D: continue
			var bb := g.global_transform * g.get_aabb(); if bb.intersects_ray(o, d) == null and not bb.has_point(o): continue
			var me: Mesh = null; var X: Array = []
			if g is MeshInstance3D: me = g.mesh; X = [g.global_transform]
			elif g is MultiMeshInstance3D and g.multimesh != null and g.multimesh.instance_count < 20000:
				me = g.multimesh.mesh; if me == null: continue
				var ab := me.get_aabb()
				for k in (g.multimesh.visible_instance_count if g.multimesh.visible_instance_count >= 0 else g.multimesh.instance_count): var t: Transform3D = g.global_transform * g.multimesh.get_instance_transform(k); if (t * ab).intersects_ray(o, d) != null: X.append(t)
			if me == null or X.is_empty(): continue
			var F := me.get_faces()
			for t: Transform3D in X:
				var I := t.affine_inverse(); var lo := I * o; var ld := (I.basis * d); var best := INF
				for f in range(0, F.size(), 3): var h = Geometry3D.ray_intersects_triangle(lo, ld, F[f], F[f + 1], F[f + 2]); if h != null: best = minf(best, (t * (h as Vector3) - o).length())
				if best < INF: H.append([best, str(m.get_path_to(g)), g])
		H.sort_custom(func(u, v): return u[0] < v[0]); print("ТОЧКА ", a[i])
		for h: Array in H.slice(0, 5):
			var P := o + d * float(h[0]); var g: GeometryInstance3D = h[2]; var mt: Material = g.material_override; if mt == null and g is MeshInstance3D: mt = g.get_active_material(0)
			print("   %.2f м  %s  (%.2f, %.2f, %.2f)  рельеф %.2f  материал %s  тень %d" % [h[0], h[1], P.x, P.y, P.z, m.terrain.height_at(P.x, P.z), mt.shader.resource_path if mt is ShaderMaterial and mt.shader else str(mt), g.cast_shadow])
		if not H.is_empty() and GroundState.get_me() != null: var P := o + d * float(H[0][0]); print("   вода на грунте ", GroundState.get_me().depth(P.x, P.z), " влажность ", GroundState.get_me().wet(P.x, P.z))
