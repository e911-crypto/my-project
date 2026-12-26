extends RefCounted
## run pit/sunpick.gd <вид> u,v … — кто заслоняет Солнце в точке кадра (все сетки и множества, которые дают тень)
static func tri(g: GeometryInstance3D, o: Vector3, d: Vector3, far: float) -> float:
	var bb := g.global_transform * g.get_aabb(); if bb.intersects_ray(o, d) == null and not bb.has_point(o): return INF
	var me: Mesh = null; var X: Array = []
	if g is MeshInstance3D: me = g.mesh; X = [g.global_transform]
	elif g is MultiMeshInstance3D and g.multimesh != null:
		me = g.multimesh.mesh; if me == null: return INF
		var ab := me.get_aabb(); var N: int = g.multimesh.visible_instance_count if g.multimesh.visible_instance_count >= 0 else g.multimesh.instance_count; if N > 60000: return INF
		for k in N: var t: Transform3D = g.global_transform * g.multimesh.get_instance_transform(k); if (t * ab).intersects_ray(o, d) != null: X.append(t)
	if me == null or X.is_empty(): return INF
	var F := me.get_faces(); var best := INF
	for t: Transform3D in X:
		var I := t.affine_inverse(); var lo := I * o; var ld := I.basis * d
		for f in range(0, F.size(), 3): var h = Geometry3D.ray_intersects_triangle(lo, ld, F[f], F[f + 1], F[f + 2]); if h != null: best = minf(best, (t * (h as Vector3) - o).length())
	return best
static func run(m, a: PackedStringArray) -> void:
	var c := a[0].split(","); var x := float(c[0]); var z := float(c[2]); var y: float = float(c[1]) if float(c[1]) > -900.0 else m.terrain.height_at(x, z) + 1000.0 + float(c[1])
	m.rig.set_view(Vector3(x, y, z), deg_to_rad(float(c[3])), deg_to_rad(float(c[4])), float(c[5])); var cam: Camera3D = m.rig.cam; cam.force_update_transform()
	var sd: Vector3 = m.env_ctrl.sun.global_basis.z.normalized()
	if a[1].begins_with("s="): var q := a[1].substr(2).split(","); sd = Vector3(float(q[0]), float(q[1]), float(q[2])).normalized()
	print("СОЛНЦЕ высота ", rad_to_deg(asin(sd.y)), " направление ", sd)
	var L: Array = m.find_children("*", "GeometryInstance3D", true, false); var vs := Vector2(m.get_viewport().get_visible_rect().size)
	for i in range(1, a.size()):
		if a[i].begins_with("s="): continue
		var q := a[i].split(","); var p := Vector2(float(q[0]), float(q[1])) * vs / Vector2(2560, 1440); var o := cam.project_ray_origin(p); var d := cam.project_ray_normal(p); var b := INF; var who: GeometryInstance3D = null
		for g: GeometryInstance3D in L:
			if not g.is_visible_in_tree() or g is Label3D or g is GPUParticles3D or g.cast_shadow == 3: continue
			var h := tri(g, o, d, b); if h < b: b = h; who = g
		if who == null: print("ТОЧКА ", a[i], " пусто"); continue
		var P := o + d * b; print("ТОЧКА ", a[i], "  %.2f м %s (%.2f, %.2f, %.2f) рельеф %.2f" % [b, m.get_path_to(who), P.x, P.y, P.z, m.terrain.height_at(P.x, P.z)])
		var H: Array = []
		for g: GeometryInstance3D in L:
			if g is Label3D or g is GPUParticles3D or g.cast_shadow == 0 or not g.is_inside_tree(): continue
			var h := tri(g, P + sd * 0.05, sd, INF); if h < INF: H.append([h, "%.2f м  %s  вид %s тень %d слои %d" % [h, m.get_path_to(g), g.is_visible_in_tree(), g.cast_shadow, g.layers]])
		H.sort_custom(func(u, v): return u[0] < v[0]); for h: Array in H.slice(0, 5): print("      к солнцу: ", h[1])
		if H.is_empty(): print("      к солнцу: свободно")
