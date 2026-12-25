extends RefCounted
## Тело проверки дверей коридоров городка (см. camp_doors.gd). Размеры — как в Infrastructure._camp_sh.
func go(tree: SceneTree, k: String) -> void:
	var w := Node3D.new(); w.name = "W"; tree.root.add_child(w); var inf := Infrastructure.new(); inf.name = "Inf"; w.add_child(inf); inf.set_process(false); RoomSet.lazy = true
	var W := Infrastructure.CAMP_W; var L := Infrastructure.MOD_L; var off := W * 0.5 + L * 0.5; var B := "res://assets/models/buildings/"; var shape := {}
	var put := func(m: String, p: Vector3, r: float) -> void:
		if not shape.has(m): shape[m] = GlbModel.load_merged(B + m + ".glb").mesh.create_trimesh_shape()
		var sb := StaticBody3D.new(); sb.name = "оболочка"; var cs := CollisionShape3D.new(); cs.shape = shape[m]; sb.add_child(cs); sb.position = p; sb.rotation.y = r; w.add_child(sb, true); inf._doors(m, p, r)
	if k != "bar":
		var n: int = Infrastructure.CAMP_N_WING if k == "wing" else 5      # отдельный жилой блок — два ряда по пять
		for i in n:
			for sx in [-1.0, 1.0]: put.call("room_living", Vector3(sx * off, 0, -n * W * 0.5 + W * 0.5 + i * W), PI if sx < 0.0 else 0.0)
	else:
		for i in Infrastructure.CAMP_N_BAR: put.call(Infrastructure.BAR_ROOMS[i % 7], Vector3(-Infrastructure.CAMP_N_BAR * W * 0.5 + W * 0.5 + i * W, 0, -off), PI / 2.0)
	print("обстановка коридора есть: ", RoomSet.has("room_camp_" + k)); RoomSet.make("room_camp_" + k, w, Vector3.ZERO); await load("res://scripts/dev/door_check.gd").run(w)
