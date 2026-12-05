extends SceneTree
var sk: Skeleton3D
func wr(n: String, r: Basis) -> void:
	var i := sk.find_bone(n); var par := sk.get_bone_parent(i)
	var pg: Basis = sk.get_bone_global_rest(par).basis if par >= 0 else Basis.IDENTITY
	var rb: Basis = sk.get_bone_rest(i).basis
	sk.set_bone_pose_rotation(i, (rb.inverse() * pg.inverse() * r * pg * rb).get_rotation_quaternion())
func _init():
	var sc: Node3D = load("res://assets/bodies/male_itr.glb").instantiate()
	sk = sc.find_children("*", "Skeleton3D", true, false)[0]
	for n in ["thigh.L","upperarm.L","foot.L","hand.L","head"]: print("rest ", n, sk.get_bone_global_pose(sk.find_bone(n)).origin)
	wr("upperarm.L", Basis.from_euler(Vector3(0,0,0.1)))
	wr("thigh.L", Basis.from_euler(Vector3(0.3,0,0)))
	for n in ["thigh.L","upperarm.L","foot.L","hand.L","head"]: print("posed ", n, sk.get_bone_global_pose(sk.find_bone(n)).origin)
	print("pose rot upperarm ", sk.get_bone_pose_rotation(sk.find_bone("upperarm.L")), " thigh ", sk.get_bone_pose_rotation(sk.find_bone("thigh.L")))
	quit()
