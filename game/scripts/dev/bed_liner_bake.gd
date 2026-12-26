class_name BedLinerBake
extends RefCounted
## Внутренняя обшивка кузова отдельной частой сеткой: днище с передней стенкой снимаются сверху и вперёд, борта — изнутри в стороны. По ней шейдер bed_liner продавливает вмятины
## и стирает краску. Вершина: UV — место на листе, м (x — поперёк ссыпания, y — вдоль, растёт к хвосту); UV2.x — расстояние до края листа, м; UV2.y — высота над днищем, м.

const RES: float = 0.07
const STEP: float = 0.05

static func bake(body: Node3D, lo: Vector3, hi: Vector3) -> ArrayMesh:
	var T: PackedVector3Array = PackedVector3Array()
	for m: MeshInstance3D in body.find_children("*", "MeshInstance3D", true, false) + ([body] if body is MeshInstance3D else []):
		var x: Transform3D = Transform3D.IDENTITY
		var g: Node = m
		while g != null and g != body:
			x = (g as Node3D).transform * x
			g = g.get_parent()
		T.append_array(x * m.mesh.get_faces())
	var st: Array = [PackedVector3Array(), PackedVector3Array(), PackedVector2Array(), PackedVector2Array(), PackedInt32Array()]
	var floor_: PackedFloat32Array = _side(T, lo, hi, 0, 2, 1, -1.0, hi.y, st, PackedFloat32Array())
	for s: float in [-1.0, 1.0]:
		_side(T, lo, hi, 2, 1, 0, s, 0.0, st, floor_)
	_side(T, lo, hi, 0, 1, 2, 1.0, 3.0, st, floor_)      # передняя стенка: лучи — от конца днища (z 3,0), иначе упираются снизу в наклонный пол
	var A: Array = []
	A.resize(Mesh.ARRAY_MAX)
	A[Mesh.ARRAY_VERTEX] = st[0]
	A[Mesh.ARRAY_NORMAL] = st[1]
	A[Mesh.ARRAY_TEX_UV] = st[2]
	A[Mesh.ARRAY_TEX_UV2] = st[3]
	A[Mesh.ARRAY_INDEX] = st[4]
	var am: ArrayMesh = ArrayMesh.new()
	if not (st[4] as PackedInt32Array).is_empty():
		am.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, A)
	return am

static var dbg: bool = false

## Расстояние до края листа сглаживается по окну 5 × 5: край сетки ступенчатый, а граница истирания в кадре — плавная (отсечка в bed_liner.gdshader)
static func _soft(E: PackedFloat32Array, na: int, nb: int) -> PackedFloat32Array:
	var o: PackedFloat32Array = E.duplicate()
	for j: int in range(2, nb - 2):
		for i: int in range(2, na - 2):
			if E[j * na + i] <= 0.0 or E[j * na + i] > 0.6:
				continue
			var s: float = 0.0
			for q: int in range(-2, 3):
				for p: int in range(-2, 3):
					s += minf(E[(j + q) * na + i + p], 0.6)
			o[j * na + i] = maxf(s / 25.0, 0.001)
	return o

## Лучи идут вдоль оси c в сторону dir от плоскости from; сетка — по осям a и b. Берётся первая встреченная поверхность
static func _side(T: PackedVector3Array, lo: Vector3, hi: Vector3, a: int, b: int, c: int, dir: float, from: float, st: Array, fl: PackedFloat32Array) -> PackedFloat32Array:
	var na: int = ceili((hi[a] - lo[a]) / RES) + 1
	var nb: int = ceili((hi[b] - lo[b]) / RES) + 1
	var D: PackedFloat32Array = PackedFloat32Array()
	D.resize(na * nb)
	D.fill(1.0e9)
	for t: int in range(0, T.size(), 3):
		var p: Vector3 = T[t]
		var q: Vector3 = T[t + 1]
		var r: Vector3 = T[t + 2]
		var i0: int = maxi(ceili((minf(p[a], minf(q[a], r[a])) - lo[a]) / RES), 0)
		var i1: int = mini(floori((maxf(p[a], maxf(q[a], r[a])) - lo[a]) / RES), na - 1)
		if i1 < i0:
			continue
		var j0: int = maxi(ceili((minf(p[b], minf(q[b], r[b])) - lo[b]) / RES), 0)
		var j1: int = mini(floori((maxf(p[b], maxf(q[b], r[b])) - lo[b]) / RES), nb - 1)
		if j1 < j0:
			continue
		var dt: float = (q[a] - p[a]) * (r[b] - p[b]) - (r[a] - p[a]) * (q[b] - p[b])
		if absf(dt) < 1.0e-9:
			continue
		for j: int in range(j0, j1 + 1):
			for i: int in range(i0, i1 + 1):
				var x: float = lo[a] + i * RES - p[a]
				var y: float = lo[b] + j * RES - p[b]
				var u: float = (x * (r[b] - p[b]) - (r[a] - p[a]) * y) / dt
				var w: float = ((q[a] - p[a]) * y - x * (q[b] - p[b])) / dt
				if u < 0.0 or w < 0.0 or u + w > 1.0:
					continue
				var d: float = (p[c] + (q[c] - p[c]) * u + (r[c] - p[c]) * w - from) * dir
				if d > 0.02 and d < D[j * na + i]:
					D[j * na + i] = d
	var lim: float = (hi[c] - lo[c]) if c == 1 else hi[c]
	var E: PackedFloat32Array = PackedFloat32Array()
	E.resize(na * nb)
	var nz: int = ceili((hi.z - lo.z) / RES) + 1
	var nx: int = ceili((hi.x - lo.x) / RES) + 1
	for j: int in range(1, nb - 1):
		for i: int in range(1, na - 1):
			var k: int = j * na + i
			if D[k] > lim:
				continue
			if c == 0:      # борт: только выше днища
				var fx: int = clampi(roundi((dir * (D[k] - 0.15) - lo.x) / RES), 0, nx - 1)
				var fy: float = hi.y - fl[clampi(i, 0, nz - 1) * nx + fx]
				if lo.y + j * RES < fy + 0.03:
					continue
			var ok: bool = true
			for o: int in [1, -1, na, -na]:
				ok = ok and absf(D[k + o] - D[k]) < STEP
			E[k] = 1.0e3 if ok else 0.0
	for ps: int in 2:
		for jj: int in range(1, nb - 1):
			for ii: int in range(1, na - 1):
				var i: int = ii if ps == 0 else na - 1 - ii
				var j: int = jj if ps == 0 else nb - 1 - jj
				var k: int = j * na + i
				if E[k] <= 0.0:
					continue
				var s: int = -1 if ps == 0 else 1
				E[k] = minf(E[k], minf(minf(E[k + s], E[k + s * na]) + RES, minf(E[k + s * na + s], E[k + s * na - s]) + RES * 1.414))
	if dbg:
		for j: int in nb:
			var k: int = j * na + na / 2
			print("Л ", a, b, c, " ", snappedf(lo[b] + j * RES, 0.01), " ", snappedf(D[k], 0.001) if D[k] < 1.0e6 else -1.0, " E ", snappedf(E[k], 0.01))
	E = _soft(E, na, nb)
	var id: PackedInt32Array = PackedInt32Array()
	id.resize(na * nb)
	id.fill(-1)
	for j: int in range(1, nb - 2):
		for i: int in range(1, na - 2):
			var k: int = j * na + i
			var K: Array[int] = [k, k + 1, k + na + 1, k + na]
			var ok: bool = true
			for n: int in K:
				ok = ok and E[n] > 0.0
			if not ok:
				continue
			for n: int in K:
				if id[n] >= 0:
					continue
				id[n] = (st[0] as PackedVector3Array).size()
				var P: Vector3 = Vector3.ZERO
				P[a] = lo[a] + (n % na) * RES
				P[b] = lo[b] + (n / na) * RES
				P[c] = from + dir * D[n]
				var N: Vector3 = Vector3.ZERO
				N[a] = (D[n + 1] - D[n - 1]) * 0.5 / RES
				N[b] = (D[n + na] - D[n - na]) * 0.5 / RES
				N[c] = -dir
				N = N.normalized()
				st[0].append(P + N * 0.004)
				st[1].append(N)
				st[2].append(Vector2(P.y + 10.0 * dir if c == 0 else P.x, -P.z - (P.y if c == 2 else 0.0)))
				var up: float = 0.0
				if c == 0:
					up = P.y - (hi.y - fl[clampi(n % na, 0, nz - 1) * nx + clampi(roundi((P.x - 0.2 * dir - lo.x) / RES), 0, nx - 1)])
				st[3].append(Vector2(minf(E[n], 9.0), up))
			var f: Array[int] = [id[k], id[k + 1], id[k + na + 1], id[k], id[k + na + 1], id[k + na]]
			var n3: Vector3 = ((st[0][f[1]] as Vector3) - st[0][f[0]]).cross((st[0][f[2]] as Vector3) - st[0][f[0]])
			if n3.dot(st[1][f[0]]) > 0.0:      # лицом внутрь кузова: в движке лицевая сторона — по часовой
				f = [f[0], f[2], f[1], f[3], f[5], f[4]]
			st[4].append_array(f)
	return D
