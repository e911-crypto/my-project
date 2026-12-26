extends RefCounted
static func run(m: Node, _a: PackedStringArray) -> void:
	var D: DustClouds = DustClouds.get_me()
	print("ПЫЛЬ? wet ", D.wet(), " слои ", D.puffs.layers, " видно ", D.puffs.visible, " в списке отсева ", ShotCull.L.any(func(e: Array) -> bool: return is_instance_valid(e[0]) and e[0] == D.puffs), " wet_fixed ", m.env_ctrl.wet_fixed, " маска пыли ", D.img.get_pixel(258, 330).r)
	for v: Node3D in m.vehicles:
		if v is HaulTruck:
			print("  ", v.get("number"), " v ", snappedf(v.speed(), 0.1), " накоплено ", D._hold.get(v, -1.0))
