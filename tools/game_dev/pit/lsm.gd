extends SceneTree
func _init() -> void:
	for p: String in OS.get_cmdline_user_args():
		var sc: Node = (load(p) as PackedScene).instantiate(); print("== ", p)
		for mi: MeshInstance3D in sc.find_children("*", "MeshInstance3D", true, false):
			var t := 0; var f := 0; var lod := 0
			for i: int in mi.mesh.get_surface_count(): t += (mi.mesh as ArrayMesh).surface_get_array_index_len(i) / 3; f = f | (mi.mesh as ArrayMesh).surface_get_format(i)
			print("%-28s граней %9d поверхностей %3d формат %x %s" % [mi.name, t, mi.mesh.get_surface_count(), f, mi.mesh.get_aabb().size.snappedf(0.1)])
		sc.free()
	quit()
