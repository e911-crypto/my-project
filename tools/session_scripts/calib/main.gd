extends Node3D
const N := 25
func _ready() -> void:
	var sv := SubViewport.new(); sv.size = Vector2i(1000, 1000); sv.own_world_3d = true; sv.render_target_update_mode = SubViewport.UPDATE_ALWAYS; add_child(sv)
	var env := Environment.new(); env.background_mode = Environment.BG_COLOR; env.background_color = Color(0, 0, 0)
	env.tonemap_mode = Environment.TONE_MAPPER_AGX; env.tonemap_exposure = 0.72; env.tonemap_white = 16.0
	var we := WorldEnvironment.new(); we.environment = env; sv.add_child(we)
	var img := Image.create(125, 125, false, Image.FORMAT_RGB8)
	for i in N * N * N:
		var r := i % N; var g := (i / N) % N; var b := i / (N * N)
		img.set_pixel(i % 125, i / 125, Color8(roundi(r * 255.0 / (N - 1)), roundi(g * 255.0 / (N - 1)), roundi(b * 255.0 / (N - 1))))
	img.save_png("user://chart_in.png")
	var m := StandardMaterial3D.new(); m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED; m.albedo_texture = ImageTexture.create_from_image(img)
	m.texture_filter = BaseMaterial3D.TEXTURE_FILTER_NEAREST
	var q := MeshInstance3D.new(); var qm := QuadMesh.new(); qm.size = Vector2(2, 2); q.mesh = qm; q.material_override = m; sv.add_child(q)
	var cam := Camera3D.new(); cam.projection = Camera3D.PROJECTION_ORTHOGONAL; cam.size = 2.0; cam.position = Vector3(0, 0, 2); sv.add_child(cam); cam.current = true
	for i in 6: await get_tree().process_frame
	await RenderingServer.frame_post_draw
	var out := sv.get_texture().get_image(); out.save_png(OS.get_cmdline_user_args()[0]); print("CALIB_OK ", out.get_size())
	get_tree().quit()
