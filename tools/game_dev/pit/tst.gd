extends RefCounted
## run tst.gd <имя> <ss> <msaa 0|1> <отсев 0|1> [кадров] — тот же вид другим способом, время и картинка
static func run(m, a: PackedStringArray) -> void:
	var vp: Viewport = m.get_viewport(); var cam: Camera3D = m.rig.cam; var C = load("res://scripts/dev/shot_cull.gd"); var t0 := Time.get_ticks_msec()
	vp.msaa_3d = Viewport.MSAA_4X if a[2] == "1" else Viewport.MSAA_DISABLED; m.env_ctrl.sun.shadow_enabled = true
	if a[3] == "1": await C.aim(m, cam, float(vp.size.x)); C.on(m, cam)
	for v: VisualInstance3D in m.find_children("*", "VisualInstance3D", true, false): if not v is GeometryInstance3D and v.layers & int(cam.get_meta("cm0", 0)) != 0: v.layers |= C.CAM
	vp.scaling_3d_scale = float(a[1]); var t1 := Time.get_ticks_msec(); var s := []
	for i in (int(a[4]) if a.size() > 4 else 1): var t := Time.get_ticks_msec(); await RenderingServer.frame_post_draw; s.append((Time.get_ticks_msec() - t) / 1000.0)
	vp.get_texture().get_image().save_png("%s/t_%s.png" % [str(m.args.seasons), a[0]]); C.off(m, cam)
	print("ПРОБА ", a, " подготовка ", (t1 - t0) / 1000.0, " с, кадры ", s, " граней ", RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_PRIMITIVES_IN_FRAME))
