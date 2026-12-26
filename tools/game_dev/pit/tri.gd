extends RefCounted
# сколько граней у предметов кадра и есть ли у них уровни детализации
static func run(root: Node, _w: PackedStringArray) -> void:
	var L: Array = ShotCull.L if "L" in ShotCull else []
	print("ГРАНИ: предметов ", L.size())
