class_name SnowCapBake
extends RefCounted
## Шапки снега для техники: сверху по модели снимается карта высот 6 см (что видит падающий снег), по ней строится сетка,
## толщина которой растёт в игре. У обрыва листа и на крутом слой сходит на нет — край круглый, как у настоящей шапки.
## Запуск — tools/game_dev (сценарий для стенда), итог — assets/snowcap/<вид>.res: [[путь узла, сетка], …].

const RES: float = 0.06
const STEP: float = 0.045         # перепад между клетками, круче которого снег не держится
const RIM: float = 0.17           # на таком расстоянии от края слой полный, м
const SKIP: PackedStringArray = ["boom", "stick", "bucket", "rocker", "tie", "mast", "head", "rod", "stub", "carousel", "curtain", "axle"]

static func movers(v: Node3D) -> Dictionary:
	var d: Dictionary = {}      # узел → можно ли класть шапку
	for p: Dictionary in v.get_property_list():
		if int(p.usage) & PROPERTY_USAGE_SCRIPT_VARIABLE == 0:
			continue
		var q: Variant = v.get(p.name)
		if q is Node3D and is_instance_valid(q) and v.is_ancestor_of(q):
			d[q] = not SKIP.has(str(p.name))
		elif q is Dictionary:
			for k: Variant in q:
				if q[k] is Node3D and is_instance_valid(q[k]) and v.is_ancestor_of(q[k]):
					d[q[k]] = not (SKIP.has(str(k)) or str(k).contains("wheel") or str(k).contains("blade"))
		elif q is Array:
			for a: Variant in q:
				if a is Array and not a.is_empty():
					a = a[0]
				if a is Node3D and is_instance_valid(a) and v.is_ancestor_of(a):
					d[a] = false      # колёса, цилиндры, звёздочки
	return d

static func bake(v: Node3D) -> Array:
	var D: Dictionary = movers(v)
	var inv: Transform3D = v.global_transform.affine_inverse()
	var L: Array = []
	var bb: AABB = AABB()
	for m: MeshInstance3D in v.find_children("*", "MeshInstance3D", true, false):
		if m.mesh == null or m.has_meta("decal") or m.has_meta("dial") or m.has_meta("snowcap") or not m.is_visible_in_tree():
			continue
		var g: Node = m
		while g != v and not D.has(g):
			g = g.get_parent()
		var x: Transform3D = inv * m.global_transform
		var b: AABB = x * m.get_aabb()
		bb = b if L.is_empty() else bb.merge(b)
		L.append([m, x, g])
	if L.is_empty() or bb.size.x > 16.0 or bb.size.z > 24.0:
		return []
	var nx: int = ceili(bb.size.x / RES) + 1
	var nz: int = ceili(bb.size.z / RES) + 1
	var ox: float = bb.position.x
	var oz: float = bb.position.z
	var H: PackedFloat32Array = PackedFloat32Array()
	H.resize(nx * nz)
	H.fill(-1.0e9)
	var I: PackedInt32Array = PackedInt32Array()
	I.resize(nx * nz)
	I.fill(-1)
	var gs: Array = []
	for q: Array in L:
		if not gs.has(q[2]):
			gs.append(q[2])
		var gi: int = gs.find(q[2])
		var F: PackedVector3Array = (q[1] as Transform3D) * (q[0] as MeshInstance3D).mesh.get_faces()
		for t: int in range(0, F.size(), 3):
			var a: Vector3 = F[t]
			var b: Vector3 = F[t + 1]
			var c: Vector3 = F[t + 2]
			var i0: int = ceili((minf(a.x, minf(b.x, c.x)) - ox) / RES)
			var i1: int = floori((maxf(a.x, maxf(b.x, c.x)) - ox) / RES)
			if i1 < i0:
				continue
			var j0: int = ceili((minf(a.z, minf(b.z, c.z)) - oz) / RES)
			var j1: int = floori((maxf(a.z, maxf(b.z, c.z)) - oz) / RES)
			if j1 < j0:
				continue
			var dt: float = (b.x - a.x) * (c.z - a.z) - (c.x - a.x) * (b.z - a.z)
			if absf(dt) < 1.0e-9:
				continue
			for j: int in range(maxi(j0, 0), mini(j1, nz - 1) + 1):
				for i: int in range(maxi(i0, 0), mini(i1, nx - 1) + 1):
					var px: float = ox + i * RES - a.x
					var pz: float = oz + j * RES - a.z
					var u: float = (px * (c.z - a.z) - (c.x - a.x) * pz) / dt
					var w: float = ((b.x - a.x) * pz - px * (b.z - a.z)) / dt
					if u < 0.0 or w < 0.0 or u + w > 1.0:
						continue
					var y: float = a.y + (b.y - a.y) * u + (c.y - a.y) * w
					var k: int = j * nx + i
					if y > H[k]:
						H[k] = y
						I[k] = gi
	# расстояние до края: обрыв, крутой скат, другая подвижная часть
	var E: PackedFloat32Array = PackedFloat32Array()
	E.resize(nx * nz)
	for j: int in nz:
		for i: int in nx:
			var k: int = j * nx + i
			if I[k] < 0 or i == 0 or j == 0 or i == nx - 1 or j == nz - 1:
				continue
			var ok: bool = true
			for o: int in [1, -1, nx, -nx]:
				if I[k + o] != I[k] or absf(H[k + o] - H[k]) > STEP:
					ok = false
					break
			E[k] = 1.0e3 if ok else 0.0
	for ps: int in 2:      # два прохода: вниз-вправо и вверх-влево
		for jj: int in range(1, nz - 1):
			for ii: int in range(1, nx - 1):
				var i: int = ii if ps == 0 else nx - 1 - ii
				var j: int = jj if ps == 0 else nz - 1 - jj
				var k: int = j * nx + i
				if E[k] <= 0.0:
					continue
				var s: int = -1 if ps == 0 else 1
				E[k] = minf(E[k], minf(minf(E[k + s], E[k + s * nx]) + RES, minf(E[k + s * nx + s], E[k + s * nx - s]) + RES * 1.414))
	var out: Array = []
	for gi: int in gs.size():
		var g: Node3D = gs[gi]
		if g != v and not bool(D.get(g, false)):
			continue
		var to: Transform3D = g.global_transform.affine_inverse() * v.global_transform
		var id: PackedInt32Array = PackedInt32Array()
		id.resize(nx * nz)
		id.fill(-1)
		var V: PackedVector3Array = PackedVector3Array()
		var N: PackedVector3Array = PackedVector3Array()
		var U: PackedVector2Array = PackedVector2Array()
		var X: PackedInt32Array = PackedInt32Array()
		for j: int in range(1, nz - 2):
			for i: int in range(1, nx - 2):
				var k: int = j * nx + i
				var K: Array[int] = [k, k + 1, k + nx + 1, k + nx]
				var ok: bool = false
				for n: int in K:
					if I[n] != gi:
						ok = false
						break
					ok = ok or E[n] > 0.0
				if not ok or absf(H[k] - H[k + nx + 1]) > STEP * 2.0 or absf(H[k + 1] - H[k + nx]) > STEP * 2.0:
					continue
				for n: int in K:
					if id[n] < 0:
						id[n] = V.size()
						V.append(to * Vector3(ox + (n % nx) * RES, H[n], oz + (n / nx) * RES))
						var f: Callable = func(q: int) -> float: return H[q] + 0.08 * _round(E[q]) if I[q] == gi and absf(H[q] - H[n]) < STEP * 1.5 else H[n]
						N.append((to.basis * Vector3(f.call(n - 1) - f.call(n + 1), 2.0 * RES, f.call(n - nx) - f.call(n + nx))).normalized())
						U.append(Vector2(_round(E[n]), 0.0))
				X.append_array([id[k], id[k + 1], id[k + nx + 1], id[k], id[k + nx + 1], id[k + nx]])
		if X.size() < 360:
			continue
		var A: Array = []
		A.resize(Mesh.ARRAY_MAX)
		A[Mesh.ARRAY_VERTEX] = V
		A[Mesh.ARRAY_NORMAL] = N
		A[Mesh.ARRAY_TEX_UV] = U
		A[Mesh.ARRAY_INDEX] = X
		var am: ArrayMesh = ArrayMesh.new()
		am.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, A)
		am.custom_aabb = am.get_aabb().grow(0.4)
		out.append([str(v.get_path_to(g)), am])
	return out

static func _round(e: float) -> float:
	var q: float = clampf(e / RIM, 0.0, 1.0)
	return sqrt(1.0 - (1.0 - q) * (1.0 - q))
