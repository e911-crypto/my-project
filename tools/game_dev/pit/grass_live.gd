extends RefCounted
## Новая трава в уже запущенном сервере: светлее, тень — проекцией на землю
static func run(m: Node, _a: PackedStringArray) -> void:
	var g = TownGreen.me
	var sh := Shader.new()
	sh.code = "#define PSHADOW\n" + (load("res://shaders/town_leaf.gdshader") as Shader).code
	var ms := ShaderMaterial.new()
	ms.shader = sh
	for u: Dictionary in g._gm.shader.get_shader_uniform_list():
		ms.set_shader_parameter(u.name, g._gm.get_shader_parameter(u.name))
	ms.set_shader_parameter("psh_k", 0.4)
	RenderingServer.render_loop_enabled = false
	m.rig.set_view(Vector3(271.5, m.terrain.height_at(271.5, 178.5) + 0.1, 178.5), deg_to_rad(230.0), deg_to_rad(28.0), 3.0)
	for i in 20:
		await m.get_tree().process_frame
	RenderingServer.render_loop_enabled = true
	var k := 0
	for nd: Node3D in g._chunks.values():
		for c: Node in nd.get_children():
			if c is MultiMeshInstance3D and c.material_override == g._gm and not c.has_node("Shadow"):
				c.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
				var s := MultiMeshInstance3D.new()
				s.name = "Shadow"
				s.multimesh = c.multimesh
				s.material_override = ms
				s.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
				s.set_meta("rt", false)
				c.add_child(s)
				ParticleShadows.register(ms, s)
				k += 1
	print("ТРАВА переделана, участков: ", k)
