extends RefCounted
static func _t(vp: Viewport, n: String) -> void:
	await RenderingServer.frame_post_draw; await RenderingServer.frame_post_draw; print("ОПЫТ ", n, ": ", snappedf(RenderingServer.viewport_get_measured_render_time_gpu(vp.get_viewport_rid()), 1), " мс")
static func run(m, a: PackedStringArray) -> void:
	var vp: Viewport = m.get_viewport(); var cam: Camera3D = m.rig.cam; var C = load("res://scripts/dev/shot_cull.gd"); var s: DirectionalLight3D = m.env_ctrl.sun
	vp.scaling_3d_scale = float(a[0]); vp.msaa_3d = Viewport.MSAA_DISABLED; RenderingServer.viewport_set_measure_render_time(vp.get_viewport_rid(), true); C.on(m, cam); s.shadow_enabled = true
	await _t(vp, "как есть"); vp.anisotropic_filtering_level = Viewport.ANISOTROPY_DISABLED; await _t(vp, "без 16x"); vp.anisotropic_filtering_level = Viewport.ANISOTROPY_16X
	load("res://scripts/dev/tex_unpack.gd").visible(C.L, C.CAM); await _t(vp, "распаковано 16x"); vp.anisotropic_filtering_level = Viewport.ANISOTROPY_4X; await _t(vp, "распаковано 4x"); vp.anisotropic_filtering_level = Viewport.ANISOTROPY_16X
	s.shadow_enabled = false; await _t(vp, "распаковано, без тени солнца"); s.shadow_enabled = true
	vp.scaling_3d_scale = 0.1; await _t(vp, "распаковано, размер 0.1"); C.off(m, cam); print("ОПЫТ конец")
