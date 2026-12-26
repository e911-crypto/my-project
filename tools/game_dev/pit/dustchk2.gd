extends RefCounted
static func run(m: Node, _a: PackedStringArray) -> void:
	var D: DustClouds = DustClouds.get_me()
	var cam: Camera3D = m.rig.cam
	print("ПЫЛЬ2 CAM ", ShotCull.CAM, " камера ", cam.cull_mask, " cm0 ", cam.get_meta("cm0") if cam.has_meta("cm0") else "-", " mask ", ShotCull.mask)
	for g: GPUParticles3D in [D.puffs, D.grit, D.clods]:
		var hit: Array = []
		for e: Array in ShotCull.L:
			if is_instance_valid(e[0]) and e[0] == g:
				hit = e
		print("  слои ", g.layers, " в кадре ", g.layers & ShotCull.CAM != 0, " запись ", hit.slice(1, 5), " в дереве ", g.is_visible_in_tree(), " далеко ", ShotCull._far(g, ShotCull._box(hit), 0.0) if not hit.is_empty() else "?", " частиц ", g.amount, " рамка ", g.get_aabb(), " capture ", g.capture_aabb())
