extends RefCounted
## Тело проверки дверей одного здания (см. door_one.gd): грузится после автозагрузок — им нужен узел G.
func go(tree: SceneTree, nm: String, only: int) -> void:
	var w := Node3D.new(); w.name = "W"; tree.root.add_child(w)
	var inf := Infrastructure.new(); inf.name = "Inf"; w.add_child(inf); inf.set_process(false)
	var sh := nm if ResourceLoader.exists("res://assets/models/buildings/" + nm + ".glb") else nm.left(nm.rfind("_"))      # вариант обстановки (room_living_a): оболочка и двери общие
	var mi := GlbModel.load_merged("res://assets/models/buildings/" + sh + ".glb"); var sb := StaticBody3D.new(); sb.name = "оболочка"; var cs := CollisionShape3D.new(); cs.shape = mi.mesh.create_trimesh_shape(); sb.add_child(cs); w.add_child(sb); mi.free()
	inf._doors(sh, Vector3.ZERO, 0.0); RoomSet.lazy = true
	if RoomSet.has(nm): RoomSet.make(nm, w, Vector3.ZERO)
	print("память, МБ: ", OS.get_static_memory_usage() / 1048576); await load("res://scripts/dev/door_check.gd").run(w, only)
