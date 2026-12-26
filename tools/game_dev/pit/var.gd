extends RefCounted
## Поиск причины тёмного корпуса: var.gd <0…4>
static func run(m: Node, a: PackedStringArray) -> void:
	var k: int = int(a[0]) if a.size() > 0 else 0
	var env: Environment = m.env_ctrl.env
	env.ssao_enabled = k != 1
	for e: Node in m.vehicles:
		if not (e is Excavator): continue
		for q: MeshInstance3D in e.find_children("*", "MeshInstance3D", true, false):
			q.set_instance_shader_parameter("dirt_k", 0.0 if k == 2 else 1.15)
			if k == 3: q.set_instance_shader_parameter("soil_film", 0.0)
	print("ВАРИАНТ ", k, " ssao ", env.ssao_radius, " ", env.ssao_intensity, " ", env.ssao_power, " ", env.ssao_light_affect)
