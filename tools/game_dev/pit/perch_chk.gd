static func run(m: Node, a: Array) -> void:
	var p: PerchBirds = PerchBirds.me
	print("ПТИЦЫ узел ", p != null)
	if p != null:
		p._process(0.016)
		print("ПТИЦЫ пролётов %d, стай %d, сидит %d" % [p._rows.size(), p._fl.size(), p._sit.multimesh.visible_instance_count])
		for i: int in p._rows.size():
			var q: Array = p._rows[i]
			print("ПТИЦЫ пролёт %d %s → %s провис %.2f" % [i, str((q[0] as Vector3).snapped(Vector3.ONE * 0.1)), str((q[1] as Vector3).snapped(Vector3.ONE * 0.1)), q[2]])
		for g: Dictionary in p._fl:
			print("ПТИЦЫ стая на пролёте %d: %d, первая %s смотрит %s" % [g.i, g.B.size(), str((g.B[0].p as Vector3).snapped(Vector3.ONE * 0.01)), str(g.B[0].f)])
	for f: Node in m.get_tree().root.find_children("WhipFlag", "Node3D", true, false):
		print("ФЛАЖОК ", f.get_parent().get_parent().name, " ", (f as Node3D).global_position.snapped(Vector3.ONE * 0.01), " прогиб ", f._b, " поток ", f._open)
	for f: Node in m.get_tree().root.find_children("Charm", "Node3D", true, false):
		print("ПОДВЕСКА ", (f as Node3D).global_position.snapped(Vector3.ONE * 0.01), " детей ", f.get_child(0).get_child_count())
	print("КОНЕЦ СЪЁМКИ")
