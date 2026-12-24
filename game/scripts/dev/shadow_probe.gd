class_name ShadowProbe
extends RefCounted
## Отладка рассеянного света: солнце погашено, что даёт небо. Вызов из season_shots при --probe
static func run(m, dir: String, name: String) -> void:
	var e = m.env_ctrl; var vp: Viewport = m.get_viewport(); var s: DirectionalLight3D = e.sun; var env: Environment = e.env; var cam: Camera3D = m.rig.cam; var cm := cam.cull_mask
	e.process_mode = Node.PROCESS_MODE_DISABLED; WeatherFront.me.process_mode = Node.PROCESS_MODE_DISABLED; s.light_energy = 0.0001
	var ps := Sky.new(); ps.sky_material = ProceduralSkyMaterial.new(); ps.radiance_size = Sky.RADIANCE_SIZE_128; var my := env.sky
	for q in ["nebo", "cvet", "proc", "realtime", "ssil0"]:
		env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR if q == "cvet" else Environment.AMBIENT_SOURCE_SKY; env.ambient_light_color = Color.WHITE; env.ambient_light_energy = 1.0
		env.sky = ps if q == "proc" else my; if q == "realtime": my.radiance_size = Sky.RADIANCE_SIZE_256; my.process_mode = Sky.PROCESS_MODE_REALTIME
		if q == "ssil0": env.ssil_enabled = false; env.ssao_enabled = false
		cam.cull_mask = 0; for i in 14: await RenderingServer.frame_post_draw
		cam.cull_mask = cm; for i in 2: await RenderingServer.frame_post_draw
		var im := vp.get_texture().get_image(); im.save_png("%s/%s_%s.png" % [dir, name, q]); var c := 0.0; for y in range(im.get_height() * 6 / 10, im.get_height(), 7): for x in range(0, im.get_width(), 11): c += im.get_pixel(x, y).get_luminance()
		print("ПРОБА ", q, " сумма ", snappedf(c, 0.1), " тень-ист ", env.ambient_light_source)
