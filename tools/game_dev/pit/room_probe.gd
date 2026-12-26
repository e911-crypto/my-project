extends SceneTree
func _init() -> void:
	var sc: Node = (load("res://assets/rooms/room_living_a.scn") as PackedScene).instantiate()
	for c: Node in sc.get_children():
		if c is MeshInstance3D:
			var names := []
			for i in c.mesh.get_surface_count():
				var m: Material = c.mesh.surface_get_material(i)
				names.append("%s(%d)" % [m.resource_name, c.mesh.surface_get_array_len(i)])
			print("УЗЕЛ ", c.name, " : ", " ".join(names))
	quit()
