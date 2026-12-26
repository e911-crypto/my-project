extends RefCounted
static func run(m: Node, _a: PackedStringArray) -> void:
	for n: Node in m.find_children("*", "Node3D", true, false):
		var s: Script = n.get_script()
		if s == null or not s.resource_path.ends_with("dispatch_room.gd"): continue
		for w in n.people:
			var sk: Skeleton3D = w.skel
			var line := "ДСП skel=%s seat=%s vis=%s mode=%d поз=%s" % [sk != null, w.seat.keys(), w.is_visible_in_tree(), w.process_mode, w.global_position]
			if sk != null:
				for b in ["pelvis", "thigh.L", "shin.L"]:
					var i: int = w.bi[b]
					line += " %s=%s" % [b, (sk.global_transform * sk.get_bone_global_pose(i)).origin]
			line += " камера=%.1f м" % w.global_position.distance_to(m.get_viewport().get_camera_3d().global_position)
			print(line)
