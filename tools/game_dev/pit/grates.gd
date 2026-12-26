extends RefCounted
static func run(_m: Node, _a: Array) -> void:
	for g: Vector3 in StormDrains.me.grates:
		print("РЕШЁТКА ", g)
	print("РЕШЁТКИ — всё")
