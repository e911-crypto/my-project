extends RefCounted
## run pit/rebake.gd — пересчитать карты густоты травы и камней после правки veg_map.gdshader
static func run(m, _a: PackedStringArray) -> void:
	var V := VegMap.get_me(); if V == null: print("нет VegMap"); return
	V.ready_ = false; await V.bake(m.terrain)
	for n in m.get_tree().root.find_children("StoneField", "Node3D", true, false): for L in n.get("_l"): L._lv.clear(); L.at = Vector2i(99999, 0); L.mat.set_shader_parameter("vm_b", V.b)
	var p := Vector2i(int((104.0 + 1000.0) / 1.0), int((62.0 + 1000.0) / 1.0)); var d := V.raw_b; var o := (p.y * 2000 + p.x) * 4
	print("VegMap пересчитана; у Урала (кусты, сухостой, камни, голое): ", d[o], " ", d[o + 1], " ", d[o + 2], " ", d[o + 3], " цвет зоны ", m.terrain.maps.get("col_img") if m.terrain.maps.get("col_img") != null else "")
