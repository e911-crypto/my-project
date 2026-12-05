extends SceneTree
func _init():
	var sc: Node3D = load("res://assets/bodies/male_itr.glb").instantiate()
	var sk: Skeleton3D = sc.find_children("*", "Skeleton3D", true, false)[0]
	print("skel xform ", sk.transform, " parent ", sk.get_parent().name, sk.get_parent().transform)
	for n in ["pelvis","spine","thigh.L","shin.L","upperarm.L","forearm.L","head"]:
		var i := sk.find_bone(n)
		print(n, " par=", sk.get_bone_parent(i), " rest.o=", sk.get_bone_rest(i).origin, " rest.basis.scale=", sk.get_bone_rest(i).basis.get_scale(), " global.o=", sk.get_bone_global_rest(i).origin, " global y-axis=", sk.get_bone_global_rest(i).basis.y)
	quit()
