extends RefCounted
## Проба в запущенном мире: цвета салонов — настоящие (числа в коде линейные), лампы слабее в K раз. cabreal.gd <K>
static func run(m: Node, a: Array) -> void:
	var kk: float = float(a[0]) if a.size() > 0 else 10.0
	for c: CabinLight in CabinLight.all:
		var par: Node = c.get_parent()
		if not c.has_meta("done"):
			c.set_meta("done", true)
			c.set_meta("g0", c.gain)
			_real(par)
			for v: Variant in m.vehicles:
				if is_instance_valid(v) and (v as Node).is_ancestor_of(c):
					for l: Node in (v as Node).find_children("*", "OmniLight3D", true, false):
						if l.get_parent() is InteriorLights:
							l.free()
							print("САЛОН лампа водителя снята ", v.get("number"))
		c.gain = float(c.get_meta("g0")) / kk
	CabinLight.settle()
	print("САЛОНЫ НАСТОЯЩИЕ k ", kk)

static func _real(par: Node) -> void:
	var outer: Dictionary = {}
	var L: Array[Node] = par.find_children("*", "MeshInstance3D", true, false)
	for g: MeshInstance3D in L:
		if g.mesh != null and not (g.layers & CabinLight.LAYER):
			for i: int in g.mesh.get_surface_count():
				outer[g.get_active_material(i)] = true
	var twin: Dictionary = {}
	for g: MeshInstance3D in L:
		if g.mesh == null or not (g.layers & CabinLight.LAYER) or str(g.name).begins_with("thing_") or g.get_parent() is MirrorCharm or g.get_parent().get_parent() is MirrorCharm:
			continue
		for i: int in g.mesh.get_surface_count():
			var s: StandardMaterial3D = g.get_active_material(i) as StandardMaterial3D
			if s == null or s.has_meta("real"):
				continue
			if outer.has(s):
				if not twin.has(s):
					twin[s] = s.duplicate()
				s = twin[s]
				if g.material_override != null:
					g.material_override = s
				else:
					g.set_surface_override_material(i, s)
				if s.has_meta("real"):
					continue
			s.set_meta("real", true)
			if s.albedo_texture == null:
				s.albedo_color = s.albedo_color.linear_to_srgb()
			else:
				var f: float = {"seat_a": 2.4, "stud_a": 3.0, "cheq_a": 1.5}.get(s.albedo_texture.resource_path.get_file().get_basename(), 1.0)
				s.albedo_color = Color(f, f, f).linear_to_srgb() if f > 1.0 else s.albedo_color
