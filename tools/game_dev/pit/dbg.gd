extends RefCounted
## run pit/dbg.gd tree | vis <путь> 0|1 | sun <свойство> <число> | set <путь> <свойство> <число>
static func run(m, a: PackedStringArray) -> void:
	match a[0]:
		"tree":
			for n in m.get_children():
				print("УЗЕЛ ", n.name, " ", n.get_class(), " детей ", n.get_child_count())
				if str(n.name) in ["Terrain", "Roads"]: for c in n.get_children(): print("     ", c.name, " ", c.get_class(), " детей ", c.get_child_count(), " вид ", c.get("visible"))
		"vis": var n: Node = m.get_node_or_null(a[1]); print("ВИД ", a[1], " ", n != null); if n != null: n.set("visible", a[2] == "1"); n.process_mode = Node.PROCESS_MODE_DISABLED if a[2] == "0" else Node.PROCESS_MODE_INHERIT
		"sun": m.env_ctrl.sun.set(a[1], float(a[2])); print("СОЛНЦЕ ", a[1], " = ", m.env_ctrl.sun.get(a[1]))
		"set": var n: Node = m.get_node_or_null(a[1]); if n != null: n.set(a[2], float(a[3])); print("СВОЙСТВО ", a[1], ".", a[2], " = ", n.get(a[2]))
		"nr0": m.terrain.material.set_shader_parameter("nr_area", Vector4.ZERO); print("nr_area = 0")
