extends RefCounted
## clear.gd x y z r — откуда цель видна без веток: деревья рядом и свободные направления (камера 3…7 м)
static func run(_m: Node, a: Array) -> void:
	var p: Vector3 = Vector3(float(a[0]), float(a[1]), float(a[2]))
	if p.y < -900.0:
		p.y = G.world.terrain.height_at(p.x, p.z) + 1000.0 + p.y
	var T: Array = []
	for t: Variant in TownGreen.me.trees:
		if T.is_empty():
			print("ДЕРЕВО образец ", t)
		var q: Vector3 = _pos(t)
		if Vector2(q.x - p.x, q.z - p.z).length() < float(a[3]) + 6.0:
			T.append(q)
			print("ДЕРЕВО ", q.snappedf(0.1))
	for yaw: int in range(0, 360, 15):
		var s: String = ""
		for d: float in [3.0, 4.0, 5.0, 7.0, 10.0]:
			var c: Vector3 = p + Vector3(sin(deg_to_rad(yaw)), 0, cos(deg_to_rad(yaw))) * d
			var best: float = 99.0
			for q: Vector3 in T:
				for i: int in 9:
					var e: Vector3 = c.lerp(p, i / 8.0)
					best = minf(best, Vector2(e.x - q.x, e.z - q.z).length())
			s += " %.0f:%.1f" % [d, best]
		print("ВИД yaw ", yaw, s)

static func _pos(t: Variant) -> Vector3:
	if t is Transform3D:
		return t.origin
	if t is Vector3:
		return t
	if t is Dictionary:
		for k: Variant in t:
			if t[k] is Vector3:
				return t[k]
			if t[k] is Transform3D:
				return t[k].origin
	if t is Array and t.size() > 1 and t[0] is float:
		return Vector3(t[0], 0, t[1])
	if t is Array:
		for k: Variant in t:
			if k is Vector3:
				return k
			if k is Transform3D:
				return k.origin
	return Vector3(9999, 0, 9999)
