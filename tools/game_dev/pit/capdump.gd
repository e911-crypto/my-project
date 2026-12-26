extends RefCounted
## Неподвижные предметы под открытым небом → файл треугольников для снежных шапок (snowcap.c). Слова: файл
const R: Array = [Rect2(-30, -30, 470, 235), Rect2(185, -275, 135, 180)]
const NO: PackedStringArray = ["terrain", "grass", "leaf", "tree", "bush", "crown", "scrub", "litter", "wire", "cable", "decal", "puddle", "drip", "snow", "sky", "cloud", "spill", "particle", "glass", "light", "stone", "road", "curb", "track", "dust", "barrier", "gate", "flag", "person", "worker", "scatter", "plant_", "towngreen", "catlife", "hammock", "swing"]
static func run(m: Node, a: Array) -> void:
	var f: FileAccess = FileAccess.open(a[0], FileAccess.WRITE)
	var H: Dictionary = {}
	var n: int = 0
	var cars: Dictionary = {}
	for v: Variant in m.vehicles:
		if is_instance_valid(v):
			cars[v] = true
	for g: Node in m.find_children("*", "GeometryInstance3D", true, false):
		var mesh: Mesh = null
		var T: Array[Transform3D] = []
		if g is MeshInstance3D:
			mesh = g.mesh
			T.append((g as Node3D).global_transform)
		elif g is MultiMeshInstance3D and g.multimesh != null:
			mesh = g.multimesh.mesh
			if mesh == null or mesh.get_aabb().size.length() < 0.45:
				continue
			for i: int in (g.multimesh.instance_count if g.multimesh.visible_instance_count < 0 else g.multimesh.visible_instance_count):
				T.append((g as Node3D).global_transform * g.multimesh.get_instance_transform(i))
		if mesh == null or mesh is ImmediateMesh or g.has_meta("decal") or not g.is_visible_in_tree() or g.visibility_range_begin > 0.0:
			continue
		var p: Node = g
		var skip: bool = false
		var path: String = str(m.get_path_to(g)).to_lower()
		for w: String in NO:
			skip = skip or path.contains(w)
		while p != null and p != m and not skip:
			skip = cars.has(p) or p is RigidBody3D or p is AnimatableBody3D
			p = p.get_parent()
		if skip:
			continue
		var bb: AABB = mesh.get_aabb()
		var F: PackedVector3Array = PackedVector3Array()
		var got: int = 0
		for t: Transform3D in T:
			var b: AABB = t * bb
			if ((b.size.x > 260.0 or b.size.z > 260.0) and not g.has_meta("kit")) or maxf(b.size.x, b.size.z) < 0.14:      # набор мелочей площадки — одна сетка на всю территорию, её пропускать нельзя
				continue
			var hit: bool = false
			for r: Rect2 in R:
				hit = hit or r.intersects(Rect2(b.position.x, b.position.z, b.size.x, b.size.z))
			if not hit:
				continue
			if F.is_empty():
				F = mesh.get_faces()
			var W: PackedVector3Array = t * F
			f.store_32(W.size())
			f.store_buffer(W.to_byte_array())
			got += W.size() / 3
		if got > 0:
			n += got
			var k: String = str(m.get_path_to(g)).get_slice("/", 0) + "/" + str(g.name).rstrip("0123456789@")
			H[k] = int(H.get(k, 0)) + got
	f.store_32(0)
	for r: Rect2 in R:      # рельеф шагом 1 м — чтобы не класть шапки на то, что и так под снегом
		for z: int in int(r.size.y) + 1:
			var L: PackedFloat32Array = PackedFloat32Array()
			for x: int in int(r.size.x) + 1:
				L.append(m.ground_at(r.position.x + x, r.position.y + z))
			f.store_buffer(L.to_byte_array())
	f.close()
	var K: Array = H.keys()
	K.sort_custom(func(x: String, y: String) -> bool: return H[x] > H[y])
	for k: String in K:
		print("ПРЕДМЕТ ", k, " ", H[k])
	load(str(a[0]).get_base_dir().path_join("../capbake.gd")).run(m, ["haul"])
	print("ПРЕДМЕТЫ — всё, граней ", n)
