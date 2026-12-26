extends RefCounted
## run heavy.gd <масштаб> <секунд> — цена каждого материала в кадре: спрятать и измерить
static func _t(vp: Viewport) -> float:
	await RenderingServer.frame_post_draw; await RenderingServer.frame_post_draw
	return RenderingServer.viewport_get_measured_render_time_gpu(vp.get_viewport_rid())
static func run(m, a: PackedStringArray) -> void:
	var vp: Viewport = m.get_viewport(); var cam: Camera3D = m.rig.cam; var C = load("res://scripts/dev/shot_cull.gd"); var s: DirectionalLight3D = m.env_ctrl.sun; var t0 := Time.get_ticks_msec()
	s.shadow_enabled = false; vp.scaling_3d_scale = float(a[0]); vp.msaa_3d = Viewport.MSAA_DISABLED; RenderingServer.viewport_set_measure_render_time(vp.get_viewport_rid(), true); C.on(m, cam)
	var om := []
	for l: Light3D in m.get_tree().root.find_children("*", "Light3D", true, false):
		if not l is DirectionalLight3D and l.is_visible_in_tree() and l.shadow_enabled and l.global_position.distance_to(cam.global_position) < 60.0:
			om.append(l); print("ЛАМПА С ТЕНЬЮ ", l.get_class(), " ", str(l.get_path()).right(90), " до камеры ", snappedf(l.global_position.distance_to(cam.global_position), 0.1), " радиус ", l.omni_range if l is OmniLight3D else l.spot_range)
	var b0: float = await _t(vp); for l in om: l.shadow_enabled = false
	var b: float = await _t(vp); print("ЦЕНА всё с тенями ламп ", snappedf(b0, 1), " мс, без них ", snappedf(b, 1), " мс")
	var I := cam.global_transform.affine_inverse(); var by := {}
	for e: Array in C.L:
		if not is_instance_valid(e[0]) or e[0].layers & C.CAM == 0: continue
		var g: GeometryInstance3D = e[0]; var bb: AABB = g.global_transform * g.get_aabb(); var d := maxf(-(I * bb.get_center()).z, 0.5); var mt: Material = g.material_override
		if mt == null: mt = (g as MeshInstance3D).get_active_material(0) if g is MeshInstance3D and g.mesh != null and g.mesh.get_surface_count() > 0 else (g.multimesh.mesh.surface_get_material(0) if g is MultiMeshInstance3D else null)
		if not by.has(mt): by[mt] = [0.0, [], 0]
		by[mt][0] += pow(minf(bb.size.length() / d, 3.0), 2.0); by[mt][1].append(g); by[mt][2] += e[4]
	var ks := by.keys(); ks.sort_custom(func(x, y): return by[x][0] > by[y][0]); var out := []
	for k in ks:
		if Time.get_ticks_msec() - t0 > float(a[1]) * 1000.0: break
		for g in by[k][1]: g.layers &= ~C.CAM
		var t: float = await _t(vp); for g in by[k][1]: g.layers |= C.CAM
		out.append([b - t, by[k][2], by[k][1].size(), (k.shader.resource_path.get_file() if k is ShaderMaterial else ("Standard " + str(k.resource_name if k else "")) ), str(by[k][1][0].name)])
	out.sort_custom(func(x, y): return x[0] > y[0]); print("МАТЕРИАЛОВ ", ks.size(), " измерено ", out.size())
	for o in out.slice(0, 16): print("  ЦЕНА ", snappedf(o[0], 1), " мс, граней ", o[1], ", предметов ", o[2], ": ", o[3], " / ", o[4])
	for l in om: l.shadow_enabled = true
	C.off(m, cam); print("ЦЕНА конец ", (Time.get_ticks_msec() - t0) / 1000.0)
