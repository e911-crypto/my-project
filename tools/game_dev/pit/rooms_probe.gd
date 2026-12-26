extends SceneTree
## Проверка личных вещей: 160 комнат без ошибок, время и объём
func _init() -> void:
	await process_frame
	var root3 := Node3D.new()
	get_root().add_child(root3)
	var t0 := Time.get_ticks_msec()
	var tris := 0
	var seen := {}
	for i in 160:
		var v: String = ["a", "b", "c", "d"][i % 4]
		var r := RoomSet.make("room_living_" + v, root3, Vector3(i * 8.0, 0, 0))
		var t1 := Time.get_ticks_usec()
		RoomPersonal.dress(r, v, i)
		var mi := r.get_node_or_null("personal") as MeshInstance3D
		var n := 0
		var h := 0
		if mi != null:
			for s in mi.mesh.get_surface_count():
				var a := mi.mesh.surface_get_arrays(s)
				n += (a[Mesh.ARRAY_INDEX] as PackedInt32Array).size() / 3
				h = hash([h, (a[Mesh.ARRAY_VERTEX] as PackedVector3Array)])
		tris += n
		seen[h] = true
		if i < 8:
			print("КОМНАТА ", i, " ", v, ": граней ", n, ", ", (Time.get_ticks_usec() - t1) / 1000, " мс")
		r.free()
	print("ИТОГ комнат 160, разных наборов ", seen.size(), ", граней всего ", tris, ", ", Time.get_ticks_msec() - t0, " мс")
	quit()
