class_name TownCheck
extends RefCounted
## Проверка генплана: --towncheck=папка — карта высот, покрытия и габариты предметов городка в json, затем список нелогичностей
static func dump(m, dir: String) -> void:
	DirAccess.make_dir_recursive_absolute(dir); var T: Terrain = m.terrain; var H := PackedFloat32Array(); var L := PackedFloat32Array(); var K := PackedInt32Array()
	for z in range(60, 262): for x in range(86, 430): H.append(snappedf(T.height_at(x, z), 0.01)); L.append(snappedf(m.roads.lift_at(x, z), 0.01)); K.append(TownGround.kind_at(x, z))
	var o := []; var q: Array = [m]
	while not q.is_empty():
		var n: Node = q.pop_back()
		for c in n.get_children(): q.append(c)
		if n is MultiMeshInstance3D and n.multimesh != null and n.multimesh.mesh != null and n.multimesh.instance_count < 400:
			var ab: AABB = n.multimesh.mesh.get_aabb()
			for i in n.multimesh.instance_count: _add(o, str(n.get_path()), n.global_transform * n.multimesh.get_instance_transform(i) * ab)
		elif n is MeshInstance3D and n.mesh != null: _add(o, str(n.get_path()), n.global_transform * n.mesh.get_aabb())
		elif n is Label3D: _add(o, str(n.get_path()) + "|" + n.text.left(40).replace("\n", " "), AABB(n.global_position, Vector3.ONE * 0.01))
	var f := FileAccess.open(dir + "/map.json", FileAccess.WRITE); f.store_string(JSON.stringify({"H": H, "L": L, "K": K, "o": o})); f.close(); print("КАРТА ", o.size()); OS.kill(OS.get_process_id())
static func _add(o: Array, n: String, b: AABB) -> void:
	var c := b.get_center()
	if c.x < 86.0 or c.x > 430.0 or c.z < 60.0 or c.z > 262.0 or b.size.x > 260.0: return
	o.append([n, snappedf(b.position.x, 0.01), snappedf(b.position.y, 0.01), snappedf(b.position.z, 0.01), snappedf(b.end.x, 0.01), snappedf(b.end.y, 0.01), snappedf(b.end.z, 0.01)])
