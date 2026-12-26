extends RefCounted
## Срочная поправка отбора в работающем сервере: всё, что ходит за камерой или ездит, проверяется по рамке на своём нынешнем месте
static func _body(n: Node) -> bool:
	var p := n.get_parent()
	while p != null:
		if p is VehicleBody3D or p is RigidBody3D or p is CharacterBody3D or p is AnimatableBody3D or p is NearRelief: return true
		p = p.get_parent()
	return false
static func run(m, _a: PackedStringArray) -> void:
	var n := 0; var c := 0
	for e: Array in ShotCull.L:
		if not is_instance_valid(e[0]): continue
		var g: GeometryInstance3D = e[0]
		if g.custom_aabb.size != Vector3.ZERO or _body(g): g.set_meta("dyn", true); c += int((e[5] as Array).size() > 1); (e[5] as Array).clear(); n += 1
	print("ПОДВИЖНЫХ ", n, " из ", ShotCull.L.size(), ", с частями было ", c)
