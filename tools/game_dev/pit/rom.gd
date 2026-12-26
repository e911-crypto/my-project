extends RefCounted
static func run(m: Node, _a: PackedStringArray) -> void:
	var T: Terrain = G.world.terrain; var R := Layout.ROM_DUMP; var zb := R.z - 4.5
	for dx: float in [-22.0, -12.0, -2.0, 8.0]:
		var x := R.x + dx; var s := "БЛОК x %.0f: " % x
		for dz: float in [-1.5, -0.6, 0.0, 0.8, 1.6, 3.0]:
			s += " z%+.1f h=%.2f" % [dz, T.height_at(x, zb + dz)]
			var q := PhysicsRayQueryParameters3D.create(Vector3(x, 40.0, zb + dz), Vector3(x, -40.0, zb + dz)); var hit: Dictionary = (m as Node3D).get_world_3d().direct_space_state.intersect_ray(q)
			if not hit.is_empty(): s += "(луч %.2f)" % (hit.position as Vector3).y
		print(s)
	for n: Node in m.find_children("*", "GeometryInstance3D", true, false):
		var g := n as GeometryInstance3D; if not g.is_visible_in_tree(): continue
		var bb := g.global_transform * g.get_aabb(); var p := Vector3(R.x - 12.0, bb.position.y + 0.01, zb + 1.2)
		if bb.has_point(p) and bb.size.y < 6.0 and bb.position.y < 3.0 and bb.position.y > -6.0: print("У БЛОКОВ: ", g.get_path(), " y ", snappedf(bb.position.y, 0.01), "…", snappedf(bb.end.y, 0.01), " x ", int(bb.size.x), " z ", int(bb.size.z), " ", g.get_class())
