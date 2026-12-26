extends RefCounted
static func run(_m: Node, _a: PackedStringArray) -> void:
	var k := 0
	for r in RoomSet.all:
		for mat: ShaderMaterial in r.mats:
			var n: String = mat.resource_name
			if n.ends_with("_tv"): mat.set_shader_parameter("glow_k", 0.05); k += 1
			elif n.ends_with("_lit"): mat.set_shader_parameter("glow_k", 0.045); k += 1
			elif n.begins_with("leather_"): mat.set_shader_parameter("scale", 2.5); mat.set_shader_parameter("nk", 0.3); k += 1
	print("ПОДСТРОЕНО материалов: ", k)
