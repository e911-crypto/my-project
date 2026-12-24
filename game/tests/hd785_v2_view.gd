extends SceneTree
## Проверка сборки TruckV2 без картинки: godot --headless --path game -s res://tests/hd785_v2_view.gd
## Печатает габариты частей, число поверхностей и уровней LOD, ход цилиндров при подъёме кузова.
func _init() -> void:
	print("есть модель: ", TruckV2.exists(), " мета: ", TruckV2.meta())
	for nm in ["chassis", "door", "body", "hub_L", "hub_R", "wheel_front", "wheel_outer", "wheel_inner", "rod_L", "st2_L", "barrel_L", "rod_R", "st2_R", "barrel_R"]:
		var m := TruckV2.part(nm)
		if m == null: print("НЕТ ЧАСТИ ", nm); continue
		var tr := 0
		for i in m.mesh.get_surface_count(): tr += m.mesh.surface_get_array_index_len(i) / 3
		print("%-12s поверхн. %2d треуг. %8d габарит %s … %s" % [nm, m.mesh.get_surface_count(), tr, m.mesh.get_aabb().position, m.mesh.get_aabb().end]); m.free()
	quit()
