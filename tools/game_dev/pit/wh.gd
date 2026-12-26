extends SceneTree
func _init() -> void:
	for f: String in ["hd785_wheel_outer", "hd785_wheel_front", "hd785_wheel_inner"]:
		var p: String = "res://assets/models/hd785/%s.glb" % f
		if not ResourceLoader.exists(p):
			print("НЕТ ", f)
			continue
		var n: Node = (load(p) as PackedScene).instantiate()
		_w(n, f)
	quit()
func _w(n: Node, f: String) -> void:
	if n is MeshInstance3D:
		var m: Mesh = (n as MeshInstance3D).mesh
		var s: String = ""
		for i: int in m.get_surface_count():
			var mt: Material = m.surface_get_material(i)
			s += "%s:%d%s " % [mt.resource_name if mt != null else "-", m.surface_get_array_index_len(i) / 3, str((mt as BaseMaterial3D).albedo_color.to_html()) if mt is BaseMaterial3D else ""]
		print("СЕТКА ", f, " ", n.name, " ", (n as MeshInstance3D).position, " ", m.get_aabb(), " ", s)
	for c: Node in n.get_children():
		_w(c, f)
