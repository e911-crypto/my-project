extends RefCounted
## Разовая правка собранного мира: цвета салонов с картой зерна — в настоящие; следы эксплуатации — накладкой
static func run(m, _a) -> void:
	var done: Dictionary = {}
	var W: Script = load("res://scripts/render/cab_wear.gd")
	var nw: int = 0
	for g: MeshInstance3D in m.get_tree().root.find_children("*", "MeshInstance3D", true, false):
		if g.mesh == null or not (g.layers & CabinLight.LAYER):
			continue
		for i: int in g.mesh.get_surface_count():
			var s: StandardMaterial3D = g.get_active_material(i) as StandardMaterial3D
			if s == null or done.has(s) or s.albedo_texture == null or s.has_meta("real2"):
				continue
			if s.albedo_texture.resource_path.contains("props/cabin/mat/") and s.has_meta("real"):
				done[s] = true
				s.set_meta("real2", true)
				s.albedo_color = s.albedo_color.linear_to_srgb()
		var r: Node = g
		while r != null and r.get("kind") == null:
			r = r.get_parent()
		if r is Node3D and float(g.get_meta("dirt_wall", 1.0)) < 1.5 and not ("glass" in String(g.name)) and g.material_overlay != null:
			if W.dress(g, r, str(r.get("kind"))):
				nw += 1
	print("САЛОНЫ: материалов ", done.size(), ", деталей с износом ", nw)
