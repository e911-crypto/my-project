extends RefCounted
static func run(m: Node, _a: PackedStringArray) -> void:
	var seen := {}
	for r in RoomSet.all:
		for mat: ShaderMaterial in r.mats:
			var g = mat.get_shader_parameter("glow_k")
			if g == null or float(g) <= 0.0 or seen.has(mat): continue
			seen[mat] = true
			var t = mat.get_shader_parameter("t_d")
			print("СВЕЧЕНИЕ ", r.name, " glow=", g, " k_lamp=", mat.get_shader_parameter("k_lamp"), " tint=", mat.get_shader_parameter("tint"), " tex=", t.resource_path.get_file() if t != null else "-", " имя=", mat.resource_name)
	var chairs := {}
	for r in RoomSet.all:
		if not str(r.name).contains("abk_2"): continue
		for c in r.get_children():
			if not (c is MeshInstance3D): continue
			for i in c.mesh.get_surface_count():
				var mm = c.mesh.surface_get_material(i)
				if mm is ShaderMaterial and not chairs.has(mm) and float(mm.get_shader_parameter("nk") if mm.get_shader_parameter("nk") != null else 1.0) > 0.0 and mm.get_shader_parameter("uv_mode") == 2:
					chairs[mm] = true
					var t2 = mm.get_shader_parameter("t_d")
					print("СКАН ", r.name, " ", c.name, " nk=", mm.get_shader_parameter("nk"), " scale=", mm.get_shader_parameter("scale"), " tex=", t2.resource_path.get_file() if t2 != null else "-", " имя=", mm.resource_name)
