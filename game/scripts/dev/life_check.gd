extends RefCounted
## Проверка жизни столовой (--lifecheck=секунд --hour=12): ускоренный обед; у каждого идущего — тело (цилиндр 0,18 м) против обстановки и стен.
static func run(m) -> void:
	var tree: SceneTree = m.get_tree(); var cl: Array = m.find_children("*", "CanteenLife", true, false); if cl.is_empty(): print("ЖИЗНЬ: столовой нет"); tree.quit(); return
	var L: CanteenLife = cl[0]; var sp: PhysicsDirectSpaceState3D = m.get_world_3d().direct_space_state; var sh := CylinderShape3D.new(); sh.radius = 0.18; sh.height = 1.1; var q := PhysicsShapeQueryParameters3D.new(); q.shape = sh
	Engine.time_scale = float(m.args.get("speed", "12")); var t0 := Time.get_ticks_msec(); var n := 0; var hit := {}; var seat := 0; var maxv := 0; var sim := 0.0; var walked := 0
	while Time.get_ticks_msec() - t0 < int(m.args.lifecheck) * 1000:
		await tree.physics_frame; sim += m.get_physics_process_delta_time() ; seat = 0
		for w in L.get_children():
			if not (w is Node3D) or not w.visible or not ("seat" in w): continue
			if not w.seat.is_empty(): seat += 1; continue
			n += 1; q.transform = Transform3D(Basis.IDENTITY, w.global_position + Vector3(0, 0.95, 0))
			for h in sp.intersect_shape(q, 4):
				var c: Node = h.collider; if c.get_parent() is AutoDoor or c == w or w.is_ancestor_of(c): continue
				var p: Vector3 = w.global_position - CanteenLife.O; var k := "(%.1f, %.1f) %s" % [p.x, p.z, c.get_parent().name]; hit[k] = hit.get(k, 0) + 1
		maxv = maxi(maxv, seat); walked = maxi(walked, L.visitors)
	print("ЖИЗНЬ: замеров ", n, ", касаний обстановки ", hit.values().reduce(func(a, b): return a + b, 0), " в местах ", hit, "; за столами до ", maxv, ", посетителей до ", walked, ", время столовой ", G.hour_f(), ", игровых секунд ", snappedf(sim, 1.0))
	OS.kill(OS.get_process_id())
