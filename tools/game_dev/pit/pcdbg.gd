extends RefCounted
## Чем отличается окраска корпуса и стрелы экскаватора; проверка дворников
static func run(m: Node, _a: PackedStringArray) -> void:
	for e: Node in m.vehicles:
		if not (e is Excavator): continue
		for q: MeshInstance3D in e.find_children("*", "MeshInstance3D", true, false):
			if not (str(q.name) in ["pc_upper", "pc_boom", "pc_under"] or q.get_parent() == null): continue
			var t: Material = q.get_active_material(0)
			print("ЧАСТЬ ", e.name, " ", q.name, " y ", q.global_position.y - e.global_position.y, " k ", q.get_instance_shader_parameter("dirt_k"), " y0 ", q.get_instance_shader_parameter("dirt_y0"), " h ", q.get_instance_shader_parameter("dirt_h"), " film ", q.get_instance_shader_parameter("soil_film"), " слой ", q.material_overlay)
			for s: int in q.mesh.get_surface_count():
				t = q.get_active_material(s)
				if t is ShaderMaterial: print("    ", s, " ", t.shader.resource_path.get_file(), " ", t.resource_name, " цвет ", t.get_shader_parameter("albedo"), " выгор ", t.get_shader_parameter("fade"), " скол ", t.get_shader_parameter("chip"), " ржа ", t.get_shader_parameter("rust"))
				else: print("    ", s, " ", t)
		break
	print("ДВОРНИКИ ", Wipers.all.size(), " машин ", m.vehicles.size())
	for w: Wipers in Wipers.all: print("Д ", w.host.name, " щёток ", w.items.map(func(q: Array) -> int: return q[0].size()))
