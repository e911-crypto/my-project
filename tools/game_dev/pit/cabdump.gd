extends RefCounted
## Цвета деталей салона (линейные) и уровень ламп
static func run(_m: Node, _a: Array) -> void:
	print("СВЕТ lum ", G.world.env_ctrl.lum_now)
	for c: CabinLight in CabinLight.all:
		var v: Node = c.get_parent()
		print("САЛОН ", v.get_path(), " g ", c.gain, " e ", c._om[0].light_energy, " vis ", c.visible)
		var seen: Dictionary = {}
		for g: MeshInstance3D in v.find_children("*", "MeshInstance3D", true, false):
			if not (g.layers & CabinLight.LAYER) or g.mesh == null:
				continue
			for i: int in g.mesh.get_surface_count():
				var mt: Material = g.get_active_material(i)
				if mt == null or seen.has(mt):
					continue
				seen[mt] = true
				if mt is StandardMaterial3D:
					var s: StandardMaterial3D = mt
					var l: Color = s.albedo_color.srgb_to_linear()
					print("ЦВЕТ ", g.name, " #", i, " ", mt.resource_name, " лин ", "%.4f %.4f %.4f" % [l.r, l.g, l.b], " тек ", s.albedo_texture != null, " мет ", s.metallic, " эм ", s.emission_enabled)
				else:
					print("ЦВЕТ ", g.name, " #", i, " шейдер ", (mt as ShaderMaterial).shader.resource_path if mt is ShaderMaterial and (mt as ShaderMaterial).shader != null else "?")
