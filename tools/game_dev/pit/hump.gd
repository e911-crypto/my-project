extends RefCounted
## run pit/hump.gd — высоты под лежачими: лучом вниз и расстояние до кромки дороги
static func run(m, _a: PackedStringArray) -> void:
	var cam := m.get_viewport().get_camera_3d() as Camera3D; var sp := cam.get_world_3d().direct_space_state
	for b: Array in StoneSense.bumps:
		for z: float in [b[1] - b[3] + 0.02, b[1] - b[3] * 0.5, b[1], b[1] + b[3] * 0.5, b[1] + b[3] - 0.3, b[1] + b[3] - 0.02, b[1] + b[3] + 0.4]:
			var x: float = b[0]; var q := PhysicsRayQueryParameters3D.create(Vector3(x, m.terrain.height_at(x, z) + 1.0, z), Vector3(x, m.terrain.height_at(x, z) - 1.0, z))
			var h := sp.intersect_ray(q); var rd: float = m.roads.side.sd_at(x, z)
			print("ЛЕЖ x ", x, " z ", snappedf(z, 0.01), " рельеф ", snappedf(m.terrain.height_at(x, z), 0.001), " road_y ", snappedf(TownGround.me.road_y(x, z), 0.001), " луч ", snappedf(h.position.y, 0.001) if not h.is_empty() else -999.0, " до кромки ", snappedf(rd, 0.01))
