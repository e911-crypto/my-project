extends SceneTree
## Проверка фильтра перегоревших точек: бесконечность, не-число, 1e6 в одной точке и настоящая лампа 30 × 30 точек
func _init() -> void:
	_go.call_deferred()
func _go() -> void:
	var w: Node3D = Node3D.new(); root.add_child(w)
	var env: Environment = Environment.new(); env.background_mode = Environment.BG_COLOR; env.background_color = Color(0.2, 0.2, 0.2); env.tonemap_mode = Environment.TONE_MAPPER_AGX; env.glow_enabled = true; env.glow_intensity = 0.4; env.glow_bloom = 0.02; env.glow_hdr_threshold = 1.2
	var we: WorldEnvironment = WorldEnvironment.new(); we.environment = env; w.add_child(we)
	var cam: Camera3D = Camera3D.new(); cam.projection = Camera3D.PROJECTION_ORTHOGONAL; cam.size = 4.5; w.add_child(cam); cam.position.z = 3
	var q: MeshInstance3D = MeshInstance3D.new(); var pm: QuadMesh = QuadMesh.new(); pm.size = Vector2(8, 4.5); q.mesh = pm; w.add_child(q)
	var sh: Shader = Shader.new(); sh.code = "shader_type spatial; render_mode unshaded; void fragment() { ivec2 p = ivec2(FRAGCOORD.xy); vec3 c = vec3(0.2); float z = 0.0 * TIME; if (p == ivec2(200, 200)) c = vec3(1.0 / z); if (p == ivec2(400, 200)) c = vec3(sqrt(z - 1.0)); if (p == ivec2(600, 200)) c = vec3(50000.0); if (abs(p.x - 300) < 15 && abs(p.y - 350) < 15) c = vec3(40.0); ALBEDO = c; }"
	var mt: ShaderMaterial = ShaderMaterial.new(); mt.shader = sh; q.material_override = mt; cam.make_current()
	for k: int in 2:
		if k == 1: FireflyGuard.attach(we)
		for i: int in 8: await process_frame
		var im: Image = root.get_texture().get_image(); var o: String = "ФИЛЬТР " if k == 1 else "БЕЗ "
		for x: Vector2i in [Vector2i(200, 200), Vector2i(206, 200), Vector2i(400, 200), Vector2i(406, 200), Vector2i(600, 200), Vector2i(606, 200), Vector2i(300, 350), Vector2i(700, 400)]: o += "%s %.3f  " % [x, im.get_pixelv(x).r]
		print(o)
	quit()
