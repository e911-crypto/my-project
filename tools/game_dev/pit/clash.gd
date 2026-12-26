extends RefCounted
static func run(m: Node, _a: Array) -> void:
	var L: Array = []
	for v: Node in m.vehicles:
		if is_instance_valid(v) and v is Node3D and v.get("dims") != null:
			L.append(v)
	for i: int in L.size():
		for j: int in range(i + 1, L.size()):
			var a: Node3D = L[i]
			var b: Node3D = L[j]
			var d: float = Vector2(a.global_position.x - b.global_position.x, a.global_position.z - b.global_position.z).length()
			if d < 14.0:
				print("РЯДОМ ", a.get("number"), " и ", b.get("number"), " ", snappedf(d, 0.1), " м; габариты ", a.dims, " ", b.dims, " пробивает ", _hit(a, b))
	print("РЯДОМ — всё, машин ", L.size())
static func _box(v: Node3D) -> PackedVector2Array:
	var D: Vector3 = v.dims
	var r: PackedVector2Array = PackedVector2Array()
	for q: Vector2 in [Vector2(-1, -1), Vector2(1, -1), Vector2(1, 1), Vector2(-1, 1)]:
		var w: Vector3 = v.global_transform * Vector3(q.x * D.x * 0.5, 0.0, q.y * D.z * 0.5)
		r.append(Vector2(w.x, w.z))
	return r
static func _hit(a: Node3D, b: Node3D) -> float:
	var s: float = 0.0
	for p: PackedVector2Array in Geometry2D.intersect_polygons(_box(a), _box(b)):
		var k: float = 0.0
		for i: int in p.size():
			k += p[i].cross(p[(i + 1) % p.size()])
		s += absf(k) * 0.5
	return snappedf(s, 0.01)
