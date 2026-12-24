extends SceneTree
## Упаковка расчёта bake_land.py в ресурс игры: godot --headless -s scripts/dev/pack_land.gd -- <папка с .bin>
func _init() -> void:
	var d: String = OS.get_cmdline_user_args()[0]; var L: Resource = load("res://scripts/world/land_data.gd").new()
	var rd := func(f: String) -> PackedByteArray: return FileAccess.get_file_as_bytes(d + "/" + f + ".bin")
	L.delta = rd.call("delta").to_float32_array(); L.rock = rd.call("rock"); L.silt = rd.call("silt"); L.xs = rd.call("xs").to_float32_array(); L.skirt = rd.call("skirt").to_float32_array()
	L.pit_h = rd.call("pit_h").to_float32_array(); L.pit_b = rd.call("pit_b").to_float32_array()
	print("РЕЛЬЕФ упакован: ", L.delta.size(), " ", L.rock.size(), " ", L.xs.size(), " ", L.skirt.size(), " код ", ResourceSaver.save(L, "res://assets/terrain/land.res", ResourceSaver.FLAG_COMPRESS)); quit()
