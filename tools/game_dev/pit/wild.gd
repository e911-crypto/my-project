extends RefCounted
## run pit/wild.gd — взять свежий town_wild.gd без перезапуска сервера и поставить плиты из литого бетона
static func run(m, _a: PackedStringArray) -> void:
	for n in m.find_children("TownWild", "Node3D", true, false): n.name = "old"; n.queue_free()
	var gd := GDScript.new(); gd.source_code = FileAccess.get_file_as_string("res://scripts/world/town_wild.gd").replace("class_name TownWild", ""); var e := gd.reload(); if e != OK: print("ОШИБКА сборки town_wild ", e); return
	var w: Node3D = gd.new(); m.add_child(w); w.setup(m.terrain, m.roads)
	var G: Dictionary = m.roads.town.mt
	if G.has(7):
		for q: Array in [["tx_d", "diff"], ["tx_n", "nor"], ["tx_a", "arm"]]: G[7].set_shader_parameter(q[0], PBR.tex("concrete_cast", q[1]))
		G[7].set_shader_parameter("pav_tone", Vector3(0.92, 0.91, 0.88)); G[7].set_shader_parameter("pav_scl", 2.0)
	print("ДИКАЯ ТРАВА обновлена")
