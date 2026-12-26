extends RefCounted
## свежая дикая трава и тени у газонной — без перезапуска сервера
static func run(m, _a: PackedStringArray) -> void:
	for n in m.find_children("TownWild", "Node3D", true, false): n.name = "old"; n.queue_free()
	var gd := GDScript.new(); gd.source_code = FileAccess.get_file_as_string("res://scripts/world/town_wild.gd").replace("class_name TownWild", ""); var e := gd.reload(); if e != OK: print("ОШИБКА ", e); return
	var w: Node3D = gd.new(); w.name = "TownWild"; m.add_child(w); w.setup(m.terrain, m.roads)
	var k := 0
	for mi: MultiMeshInstance3D in m.find_children("*", "MultiMeshInstance3D", true, false):
		var mt := mi.material_override as ShaderMaterial
		if mt != null and mt.shader != null and mt.shader.resource_path.ends_with("town_leaf.gdshader") and mt.get_shader_parameter("kind") == 1: mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON; k += 1
	print("ТРАВА С ТЕНЯМИ: участков ", k)
