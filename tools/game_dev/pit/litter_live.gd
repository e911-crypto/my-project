extends RefCounted
## Пересобрать мусор по территории в запущенном сервере из свежего litter_field.gd
static func run(m: Node, _a: PackedStringArray) -> void:
	var lt := Litter.me
	var old: Node = null
	for c: Node in m.get_children():
		if c.is_in_group("litter_field"): old = c
	lt.items = lt.items.filter(func(i): return not i.has("home"))
	lt.act = []; lt.awake.clear(); lt.cells.clear(); lt._act_t = 0.0
	if old != null: old.free()
	var gd := GDScript.new()
	gd.source_code = FileAccess.get_file_as_string("res://scripts/world/litter_field.gd")
	if gd.reload() != OK:
		print("МУСОР: скрипт не собран")
		return
	var lf: Node3D = gd.new()
	m.add_child(lf)
	lf.setup(m.terrain, G.world.roads.town, lt)
	print("МУСОР пересобран")
