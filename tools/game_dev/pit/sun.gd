extends RefCounted
static func run(m, a: PackedStringArray) -> void:
	var vp: Viewport = m.get_viewport(); var cam: Camera3D = m.rig.cam; var C = load("res://scripts/dev/shot_cull.gd"); var s: DirectionalLight3D = m.env_ctrl.sun
	s.shadow_enabled = true; vp.scaling_3d_scale = 0.25; vp.msaa_3d = Viewport.MSAA_DISABLED
	print("СОЛНЦЕ видно ", s.visible, " сила ", s.light_energy, " дальность ", s.directional_shadow_max_distance, " слои ", s.layers, " cull ", s.light_cull_mask, " cast ", s.shadow_caster_mask, " режим ", s.directional_shadow_mode, " непрозрачность ", s.shadow_opacity, " bake ", s.light_bake_mode)
	for l: DirectionalLight3D in m.get_tree().root.find_children("*", "DirectionalLight3D", true, false): print("  свет ", l.get_path(), " вид ", l.is_visible_in_tree(), " E ", l.light_energy, " тень ", l.shadow_enabled, " даль ", l.directional_shadow_max_distance)
	for st: String in ["on", "all"]:
		C.on(m, cam); if st == "all": s.shadow_caster_mask = 0xFFFFFFFF
		if a.size() > 1 and a[1] == "atlas": RenderingServer.directional_shadow_atlas_set_size(8192, true)
		for i in 2: await RenderingServer.frame_post_draw
		vp.get_texture().get_image().save_png("%s/sun_%s_%s.png" % [str(m.args.seasons), a[0], st]); print("СОЛНЦЕ ", st, " граней ", RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_PRIMITIVES_IN_FRAME)); C.off(m, cam)
