extends RefCounted
## Столбы сквозь навесы и постройки: вокруг оси каждой опоры ищутся чужие треугольники выше 0,6 м от земли
static func run(m, _a) -> void:
	var L: Array = []
	var W: Array = []
	for g: MeshInstance3D in m.get_tree().root.find_children("*", "MeshInstance3D", true, false):
		if g.mesh == null or not g.is_visible_in_tree():
			continue
		W.append([g, g.global_transform * g.mesh.get_aabb()])
	for b in m.get_tree().root.find_children("*", "CollisionShape3D", true, false):
		var c: CollisionShape3D = b
		var h: float = 0.0
		var r: float = 9.0
		if c.shape is CylinderShape3D:
			h = (c.shape as CylinderShape3D).height
			r = (c.shape as CylinderShape3D).radius
		elif c.shape is BoxShape3D:
			var s: Vector3 = (c.shape as BoxShape3D).size
			h = s.y
			r = maxf(s.x, s.z) * 0.5
		if h > 3.5 and r < 0.40:
			L.append([c.global_position, h, r, str(c.get_path()).right(60)])
	print("СТОЛБЫ: ", L.size(), " сеток ", W.size())
	for q: Array in L:
		var p: Vector3 = q[0]
		var y0: float = p.y - q[1] * 0.5 + 0.6
		var y1: float = p.y + q[1] * 0.5 - 0.5
		var bad: Dictionary = {}
		for w: Array in W:
			var b2: AABB = w[1]
			if b2.size.length() > 160.0 or p.x < b2.position.x or p.x > b2.end.x or p.z < b2.position.z or p.z > b2.end.z or b2.end.y < y0 or b2.position.y > y1:
				continue
			var nm: String = str((w[0] as Node).get_path())
			var f: PackedVector3Array = (w[0].mesh as Mesh).get_faces()
			var iv: Transform3D = (w[0] as Node3D).global_transform.affine_inverse()
			var o: Vector3 = iv * Vector3(p.x, y1, p.z)
			var d: Vector3 = iv.basis * Vector3(0, y0 - y1, 0)
			var hit: Array = []
			for i: int in range(0, f.size(), 3):
				var x: Variant = Geometry3D.segment_intersects_triangle(o, o + d, f[i], f[i + 1], f[i + 2])
				if x != null:
					hit.append(snappedf(((w[0] as Node3D).global_transform * (x as Vector3)).y, 0.01))
			if hit.size() > 0:
				bad[nm.right(70)] = hit.slice(0, 4)
		if bad.size() > 0:
			print("СТОЛБ x %.1f z %.1f h %.1f %s ← %s" % [p.x, p.z, q[1], q[3], bad])
	print("СТОЛБЫ КОНЕЦ")
