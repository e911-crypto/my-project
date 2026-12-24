extends SceneTree
## Проверка сборки шейдеров без запуска игры: -s scripts/dev/shader_check.gd -- res://shaders/a.gdshader … Кубики с материалами рисуются: так собираются и варианты движка
func _init() -> void:
	var r := Node3D.new(); root.add_child(r); var c := Camera3D.new(); r.add_child(c); c.position = Vector3(0, 0, 8); var we := WorldEnvironment.new(); we.environment = Environment.new(); we.environment.ssr_enabled = true; we.environment.ssil_enabled = true; r.add_child(we); r.add_child(DirectionalLight3D.new()); var i := 0
	for p in OS.get_cmdline_user_args():
		var s: Shader = load(p); var m := ShaderMaterial.new(); m.shader = s; print("ШЕЙДЕР ", p, " параметров ", s.get_shader_uniform_list().size())
		if s.get_mode() == Shader.MODE_SPATIAL: var b := MeshInstance3D.new(); b.mesh = BoxMesh.new(); b.material_override = m; b.position = Vector3(i % 5 * 1.5 - 3.0, i / 5 * 1.5, 0); r.add_child(b); i += 1
	for k in 4: await process_frame
	print("ШЕЙДЕР конец"); OS.kill(OS.get_process_id())
