class_name DumpLand
extends RefCounted
## Выгрузка карты высот и зон для расчёта рельефа (tools/terrain/bake_land.py): --dumpland=папка
static func run(m) -> void:
	var T: Terrain = m.terrain; var d: String = m.args.dumpland; DirAccess.make_dir_recursive_absolute(d)
	var f := FileAccess.open(d + "/h.bin", FileAccess.WRITE); f.store_buffer(T.h.to_byte_array()); f.close(); f = FileAccess.open(d + "/zone.bin", FileAccess.WRITE); f.store_buffer(T.zone); f.close()
	var L := {"pit": Layout.PIT, "pit_box": Layout.PIT_BOX, "dump": Layout.DUMP_BODY, "landfill": Layout.LANDFILL, "n": T.n, "faces": {}, "obj": []}
	var wn := FastNoiseLite.new(); wn.seed = 7; wn.frequency = 1.0; L["ang"] = []                       # контур карьера и бровки уступов по углу — как в Terrain._carve_pit
	for q in 4096:
		var g := q * TAU / 4096.0 - PI; var ca := cos(g); var sa := sin(g); var r := [wn.get_noise_2d(ca * 2.2 + 30.0, sa * 2.2) * 0.07 + wn.get_noise_2d(ca * 6.0 + 50.0, sa * 6.0) * 0.03]
		for kb in 9: r.append(wn.get_noise_2d(ca * 3.5 + kb * 13.0, sa * 3.5))
		L.ang.append(r)
	var F: Dictionary = Layout.faces(); for k in F: L.faces[k] = {"E": [F[k].E.x, F[k].E.y, F[k].E.z], "pad": F[k].pad, "level": F[k].level}
	for n in m.find_children("*", "Node3D", true, false):                       # всё, что стоит на земле вне дорог и площадок: здесь рельеф менять нельзя
		var p: Vector3 = n.global_position; if absf(p.x) < 999.0 and absf(p.z) < 999.0 and p.length() > 0.5 and T.zone_at(p.x, p.z) == 0: L.obj.append([snappedf(p.x, 0.1), snappedf(p.y - T.height_at(p.x, p.z), 0.01), snappedf(p.z, 0.1), str(n.name).left(24), str(n.get_parent().name).left(24)])
	f = FileAccess.open(d + "/layout.json", FileAccess.WRITE); f.store_string(JSON.stringify(L)); f.close(); print("РЕЛЬЕФ выгружен, предметов в степи ", L.obj.size()); m.get_tree().quit()
