extends RefCounted
## Что стоит у наружных граней стен РМУ и склада: узел, габарит, сторона
static func run(m: Node, _args: Array) -> void:
	var sites: Array = [["РМУ", 126.94, 153.06, 88.94, 107.06, 11.5], ["СКЛАД", 161.94, 194.06, 91.94, 108.06, 9.0]]
	for s: Array in sites:
		print("== ", s[0])
		for n: Node in m.get_tree().root.find_children("*", "GeometryInstance3D", true, false):
			var g: GeometryInstance3D = n as GeometryInstance3D
			if g == null or not g.is_visible_in_tree(): continue
			var b: AABB = g.global_transform * g.get_aabb()
			if b.size.x > 60.0 or b.size.z > 60.0: continue
			var c: Vector3 = b.get_center()
			var out: bool = c.x < float(s[1]) + 0.05 or c.x > float(s[2]) - 0.05 or c.z < float(s[3]) + 0.05 or c.z > float(s[4]) - 0.05
			var near: bool = b.end.x > float(s[1]) - 1.2 and b.position.x < float(s[2]) + 1.2 and b.end.z > float(s[3]) - 1.2 and b.position.z < float(s[4]) + 1.2 and b.position.y < float(s[5])
			var big: bool = b.size.x > 8.0 or b.size.z > 8.0
			if near and (out or big):
				var p: String = String(g.get_path()).right(70)
				print("ст ", p, " | ", "%.2f %.2f %.2f .. %.2f %.2f %.2f" % [b.position.x, b.position.y, b.position.z, b.end.x, b.end.y, b.end.z])
	print("КОНЕЦ СЪЁМКИ")
