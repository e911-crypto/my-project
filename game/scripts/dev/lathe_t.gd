extends SceneTree
## Проверка: у поверхности вращения лицевая сторона (по часовой) и нормаль должны смотреть в одну сторону
func _initialize() -> void:
	var M := StandardMaterial3D.new()
	for q: Array in [["x растёт", [Vector2(0.3, -0.1), Vector2(0.3, 0.1)]], ["x убывает", [Vector2(0.3, 0.1), Vector2(0.3, -0.1)]]]:
		for rot: Vector3 in [Vector3.ZERO, Vector3(0, -PI / 2, 0)]:
			var k := Kit.new(); k.lathe(M, PackedVector2Array(q[1]), Vector3.ZERO, 24, rot); var h := Node3D.new(); root.add_child(h); var mi := k.build(h); var A := mi.mesh.surface_get_arrays(0); var V: PackedVector3Array = A[0]; var N: PackedVector3Array = A[1]; var I = A[Mesh.ARRAY_INDEX]
			var a: int = I[0] if I != null else 0; var b: int = I[1] if I != null else 1; var c: int = I[2] if I != null else 2; var front := -(V[b] - V[a]).cross(V[c] - V[a]).normalized(); var ax := Vector3.RIGHT if rot == Vector3.ZERO else Vector3.BACK; var o := V[a] - ax * V[a].dot(ax); print(q[0], " rot ", rot.y, ": лицо наружу ", snappedf(front.dot(o.normalized()), 0.01), ", нормаль наружу ", snappedf(N[a].dot(o.normalized()), 0.01), " cull ", (mi.get_active_material(0) as StandardMaterial3D).cull_mode)
	quit()
