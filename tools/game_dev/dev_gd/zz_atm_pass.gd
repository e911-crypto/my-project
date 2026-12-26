extends SceneTree
## Разовая проверка: столкновения вестибюля abk_c рядом с банкоматами и свободный проход перед ними.

func _init() -> void:
	var sc: Node3D = (load("res://assets/rooms/abk_c.scn") as PackedScene).instantiate()
	root.add_child(sc)
	var faces: PackedVector3Array = PackedVector3Array()
	for c: Node in sc.find_children("*", "CollisionShape3D", true, false):
		var cs: CollisionShape3D = c
		var x: Transform3D = Transform3D.IDENTITY
		var n: Node = cs
		while n is Node3D and n != sc:
			x = (n as Node3D).transform * x
			n = n.get_parent()
		if cs.shape is ConcavePolygonShape3D:
			for p: Vector3 in (cs.shape as ConcavePolygonShape3D).get_faces():
				faces.append(x * p)
		elif cs.shape is BoxShape3D:
			for p: Vector3 in (cs.shape as BoxShape3D).get_debug_mesh().get_faces():
				faces.append(x * p)
		else:
			print("форма ", cs.shape.get_class(), " ", x.origin)
	print("граней столкновений ", faces.size() / 3)
	# сетка вестибюля 0,1 м: занятость на высоте 0,1…1,9 м над полом
	var occ: Dictionary = {}
	for i: int in range(0, faces.size(), 3):
		var b: AABB = AABB(faces[i], Vector3.ZERO).expand(faces[i + 1]).expand(faces[i + 2])
		if b.end.y < 0.515 or b.position.y > 2.3 or b.end.z < -6.0 or b.position.z > -0.8:
			continue
		for gx: int in range(int(floor(b.position.x * 10.0)), int(floor(b.end.x * 10.0)) + 1):
			for gz: int in range(int(floor(b.position.z * 10.0)), int(floor(b.end.z * 10.0)) + 1):
				occ[Vector2i(gx, gz)] = 1
	for gz: int in range(-60, -8):
		var s: String = ""
		for gx: int in range(-26, 26):
			var x: float = gx * 0.1 + 0.05
			var z: float = gz * 0.1 + 0.05
			var atm: bool = x > 1.614 and z > -4.315 and z < -2.405 and x < 2.45
			s += ("@" if occ.has(Vector2i(gx, gz)) else "a") if atm else ("#" if occ.has(Vector2i(gx, gz)) else ".")
		print("%6.1f %s" % [gz * 0.1, s])
	quit()
