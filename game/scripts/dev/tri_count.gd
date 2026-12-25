extends RefCounted
## Отладка (--tris=вид;вид): из чего складывается число треугольников кадра. Вид — как у season_shots. Считает сетки в пределах их дальности; ×4 — карты теней солнца
static func run(m, q: String) -> void:
	for s in q.split(";", false):
		var c := s.split(","); var x := float(c[0]); var z := float(c[2]); m.rig.set_process(false); m.rig.set_physics_process(false); m.rig.set_view(Vector3(x, m.terrain.height_at(x, z) + 1000.0 + float(c[1]) if float(c[1]) < -900.0 else float(c[1]), z), deg_to_rad(float(c[3])), deg_to_rad(float(c[4])), float(c[5]))
		for i in 30: await m.get_tree().process_frame
		report(m, s)
static func report(m, s: String) -> void:
		var cam: Camera3D = m.rig.cam; var fr := cam.get_frustum(); var by := {}; var tot := [0, 0]
		for n: GeometryInstance3D in m.find_children("*", "GeometryInstance3D", true, false):
			if not n.is_visible_in_tree(): continue
			var me: Mesh = null; var k := 1
			if n is MeshInstance3D: me = n.mesh
			elif n is MultiMeshInstance3D and n.multimesh != null: me = n.multimesh.mesh; k = n.multimesh.visible_instance_count if n.multimesh.visible_instance_count >= 0 else n.multimesh.instance_count
			elif n is GPUParticles3D and n.emitting: me = n.draw_pass_1; k = n.amount
			if me == null: continue
			var bb: AABB = n.global_transform * n.get_aabb(); var ctr := bb.get_center(); var d := ctr.distance_to(cam.global_position); if (n.visibility_range_end > 0.0 and d > n.visibility_range_end) or d < n.visibility_range_begin: continue
			var t := 0; for i in me.get_surface_count(): t += (me.surface_get_array_index_len(i) if me is ArrayMesh and me.surface_get_array_index_len(i) > 0 else (me.surface_get_array_len(i) if me is ArrayMesh else me.get_faces().size())) / 3
			t *= k; var see := true
			for p: Plane in fr: if p.is_point_over(bb.get_support(-p.normal)): see = false; break
			var only := n.cast_shadow == GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY; var a := t if see and not only else 0; var b := t if n.cast_shadow != GeometryInstance3D.SHADOW_CASTING_SETTING_OFF and d < 700.0 else 0; tot[0] += a; tot[1] += b
			var pth := str(n.get_path()).trim_prefix("/root/"); var P := pth.split("/"); var key := "/".join(P.slice(1, 4)).rstrip("0123456789@"); var mt: Material = n.material_override; if mt is ShaderMaterial and mt.shader != null: key += " [" + mt.shader.resource_path.get_file() + "]"
			if not by.has(key): by[key] = [0, 0, 0]
			by[key][0] += a; by[key][1] += b; by[key][2] += 1
		var K := by.keys(); K.sort_custom(func(a, b): return by[a][0] + by[a][1] > by[b][0] + by[b][1]); print("ТРЕУГОЛЬНИКИ ", s, ": в кадре ", tot[0], ", бросают тень ", tot[1])
		for k in K.slice(0, 26): print("   ", k, "  кадр ", by[k][0], "  тень ", by[k][1], "  узлов ", by[k][2])
