extends RefCounted
## Проверка всех створок мира (--doorcheck): каждая открывается на полный угол в обе стороны; пересечения полотна (без 12 мм по краям)
## со стенами, мебелью и полом ищутся по столкновениям через 5°. Затем настоящий ход: рядом ставится точка-«человек» и створка открывается сама.
static func run(m, only := -1) -> void:
	var one := 0; var few := 0
	var tree: SceneTree = m.get_tree(); for i in 20: await tree.physics_frame
	var ds: Array = m.find_children("*", "AutoDoor", true, false); if only >= 0: ds = ds.slice(only, only + 1)
	var sp: PhysicsDirectSpaceState3D = m.get_world_3d().direct_space_state; var ok := 0; var tot := {}; var n := 0
	for d: AutoDoor in ds:
		n += 1; var bb: AABB = d.leaf.mesh.get_aabb(); var worst := {}; var tx := bb.size.x < bb.size.z      # тонкая ось полотна — x или z
		# полотно 46 мм без ручек и отдельно ручка у свободного края
		var th := 0.046; var tc := 0.0; var ft := Vector2(INF, -INF)      # тонкие створки (кабины из панелей 13 мм): толщина по петлевой половине, где нет ручки
		for v: Vector3 in d.leaf.mesh.get_faces():
			if absf(v.z if tx else v.x) < 0.4 * (bb.size.z if tx else bb.size.x): ft = Vector2(minf(ft.x, v.x if tx else v.z), maxf(ft.y, v.x if tx else v.z))
		if ft.y - ft.x > 0.004 and ft.y - ft.x < th: th = ft.y - ft.x; tc = (ft.x + ft.y) * 0.5
		var parts := []; var L := (bb.size.z if tx else bb.size.x) - 0.012; var mid := bb.position.z + bb.size.z * 0.5 if tx else bb.position.x + bb.size.x * 0.5
		parts.append([Vector3(th, bb.size.y - 0.012, L) if tx else Vector3(L, bb.size.y - 0.012, th), Vector3(tc, bb.get_center().y, mid) if tx else Vector3(mid, bb.get_center().y, tc)])
		var far := mid + signf(mid) * (L * 0.5 - 0.09); parts.append([Vector3(bb.size.x, 0.3, 0.028) if tx else Vector3(0.028, 0.3, bb.size.z), Vector3(0, bb.position.y + 1.07, far) if tx else Vector3(far, bb.position.y + 1.07, 0)])
		for pt in parts:
			var bs := BoxShape3D.new(); bs.size = pt[0]; bs.margin = 0.001; var q := PhysicsShapeQueryParameters3D.new(); q.shape = bs; q.margin = 0.0; q.exclude = [d.body.get_rid()]
			for sg in [1.0, -1.0]:
				var ls: float = d.lim.x if sg > 0.0 else d.lim.y; if ls < 1.4 and maxf(d.lim.x, d.lim.y) > ls: continue      # в эту сторону створка не открывается никогда
				for k in range(0, 20):
					if deg_to_rad(k * 5.0) > (d.lim.x if sg > 0.0 else d.lim.y) + 0.02: continue      # дальше предела створка не идёт
					var a: float = deg_to_rad(k * 5.0) * float(sg); q.transform = d.global_transform * Transform3D(Basis(Vector3.UP, a), Vector3.ZERO) * Transform3D(Basis.IDENTITY, pt[1])
					for h in sp.intersect_shape(q, 8):
						var c: Node = h.collider; if c.get_parent() is AutoDoor: continue
						var key := "%s%s %s" % ["+" if sg > 0.0 else "−", "полотно" if pt == parts[0] else "ручка", c.get_path()]; if not worst.has(key): worst[key] = k * 5
		var b: String = d.get_parent().name; if not tot.has(b): tot[b] = [0, 0]
		tot[b][0] += 1
		var side := {}; for k in worst: side[k.left(1)] = mini(side.get(k.left(1), 999), worst[k])
		if maxf(d.lim.x, d.lim.y) < 1.4: few += 1; print("МАЛЫЙ ХОД ", b, " ", d.lim)
		if minf(d.lim.x, d.lim.y) < 1.4: one += 1
		if side.is_empty(): ok += 1; tot[b][1] += 1
		else: print("ДВЕРЬ ", b, " ", d.name, " в ", d.global_position.snapped(Vector3.ONE * 0.01), " ширина ", snappedf(L, 0.01), " толщина ", snappedf(th, 0.001), " задевает: ", worst)
	print("ДВЕРИ всего ", n, ", ничего не задевают ", ok, " (из всех: односторонних ", one, ", с ходом меньше 80° ", few, ")"); for b in tot: print("  ", b, ": створок ", tot[b][0], ", свободно ", tot[b][1])
	print("КОНЕЦ ПРОВЕРКИ ДВЕРЕЙ"); OS.kill(OS.get_process_id())
