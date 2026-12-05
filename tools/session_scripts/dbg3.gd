extends SceneTree
var sk: Skeleton3D
func wr(n: String, r: Basis) -> void:
	var i := sk.find_bone(n); var par := sk.get_bone_parent(i)
	var pg: Basis = sk.get_bone_global_rest(par).basis if par >= 0 else Basis.IDENTITY
	var rb: Basis = sk.get_bone_rest(i).basis
	sk.set_bone_pose_rotation(i, (rb.inverse() * pg.inverse() * r * pg * rb).get_rotation_quaternion())
func _init():
	var sc: Node3D = load("res://assets/bodies/male_itr.glb").instantiate(); root.add_child(sc)
	sk = sc.find_children("*", "Skeleton3D", true, false)[0]
	await process_frame
	wr("thigh.L", Basis.from_euler(Vector3(0.3,0,0)))
	wr("upperarm.L", Basis.from_euler(Vector3(0,0,0.1)))
	await process_frame
	for n in ["thigh.L","shin.L","foot.L","upperarm.L","hand.L"]:
		print("posed ", n, " ", sk.get_bone_global_pose(sk.find_bone(n)).origin)
	wr("thigh.L", Basis.from_euler(Vector3(0.3,0,0))); wr("shin.L", Basis.from_euler(Vector3(0.2,0,0)))
	await process_frame
	print("with shin: foot ", sk.get_bone_global_pose(sk.find_bone("foot.L")).origin)
	quit()
