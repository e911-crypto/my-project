extends RefCounted
## Разовая правка уже собранного мира: щётки с именами @MeshInstance3D@… получают ту же чистку, что и первая
static func run(m, _a) -> void:
	var n: int = 0
	for g: MeshInstance3D in m.get_tree().root.find_children("*", "MeshInstance3D", true, false):
		var par: Node = g.get_parent()
		if not String(g.name).begins_with("@") or not (par is MeshInstance3D) or not ("glass" in String(par.name)) or not par.has_node("wiper"):
			continue
		var d: Variant = g.get_instance_shader_parameter("dirt_v")
		if d is Vector4 and (d as Vector4).x > 0.0:
			var v: Vector4 = d
			v.x *= 0.22
			g.set_instance_shader_parameter("dirt_v", v)
			n += 1
	print("ЩЁТКИ ОЧИЩЕНЫ: ", n)
