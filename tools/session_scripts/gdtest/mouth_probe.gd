extends SceneTree
func _chain(n: Node, root: Node) -> Transform3D:
	var t := Transform3D.IDENTITY
	while n != null and n != root:
		if n is Node3D: t = (n as Node3D).transform * t
		n = n.get_parent()
	return t
func _init() -> void:
	for hid in ["head_b", "head_a"]:
		var hd: Node3D = (load("res://assets/heads/%s.glb" % hid) as PackedScene).instantiate()
		var face: MeshInstance3D = null; var mouth: MeshInstance3D = null
		for mi in hd.find_children("*", "MeshInstance3D", true, false):
			if String(mi.name).begins_with("face"): face = mi
			if String(mi.name).begins_with("mouth_in"): mouth = mi
		var fm: ArrayMesh = face.mesh
		print(hid, " лицо: поверхностей ", fm.get_surface_count(), " морфов ", fm.get_blend_shape_count(), " режим ", fm.blend_shape_mode, " ", [fm.get_blend_shape_name(0), fm.get_blend_shape_name(1)])
		var rel := _chain(face, hd).affine_inverse() * _chain(mouth, hd)
		var ab: AABB = rel * mouth.mesh.get_aabb()
		print("  рот (в осях лица): центр ", ab.get_center(), " размер ", ab.size)
		var arr := fm.surface_get_arrays(0); var v: PackedVector3Array = arr[Mesh.ARRAY_VERTEX]
		var bs := fm.surface_get_blend_shape_arrays(0); var bv: PackedVector3Array = bs[1][Mesh.ARRAY_VERTEX]
		var dsum := 0.0; var bsum := 0.0
		for i in range(0, v.size(), 37): dsum += (bv[i] - v[i]).length(); bsum += bv[i].length()
		print("  морф 'jaw': среднее |морф − база| ", dsum / (v.size() / 37), " среднее |морф| ", bsum / (v.size() / 37))
		var c := ab.get_center(); var n := 0
		for i in v.size(): if (v[i] - c).length() < 0.03: n += 1
		print("  вершин лица в 3 см от рта: ", n, "; лицо AABB ", fm.get_aabb())
	quit()
