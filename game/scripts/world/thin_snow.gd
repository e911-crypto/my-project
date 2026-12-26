class_name ThinSnow
extends RefCounted
## Снег на узком: верх щитов, направляющих, перекладин, полок. Сетка шапок (RoofSnow) с шагом 8 см такое не видит, поэтому каждая узкая кромка получает
## свой валик: круглый в сечении, уже предмета у концов, высотой не больше своей ширины × 1,6 — выше рыхлый снег осыпается (ОЦЕНКА). Список кромок копит Kit.box.
const STEP: float = 0.12

static func mesh(tops: Array) -> ArrayMesh:
	var v: PackedVector3Array = PackedVector3Array()
	var n: PackedVector3Array = PackedVector3Array()
	var u: PackedVector2Array = PackedVector2Array()
	var ix: PackedInt32Array = PackedInt32Array()
	const R: int = 5
	for t: Array in tops:
		var X: Transform3D = t[0]
		var s: Vector3 = t[1]
		var along: Vector3 = X.basis.x.normalized() if s.x >= s.z else X.basis.z.normalized()
		var side: Vector3 = X.basis.z.normalized() if s.x >= s.z else -X.basis.x.normalized()
		var L: float = maxf(s.x, s.z)
		var W: float = minf(s.x, s.z)
		var c: Vector3 = X.origin + Vector3(0, s.y * 0.5, 0)
		var m: int = maxi(3, ceili(L / STEP))
		var top: float = clampf(W * 1.6 / 0.25, 0.04, 0.8)      # доля от слоя 0,25 м
		var b: int = v.size()
		for i: int in m + 1:
			var f: float = float(i) / m
			var e: float = sqrt(clampf(minf(f, 1.0 - f) * L / maxf(W * 0.8, 0.02), 0.0, 1.0))      # к концам валик сходит на нет
			for j: int in R:
				var a: float = float(j) / (R - 1) * 2.0 - 1.0
				v.append(c + along * (f - 0.5) * L + side * a * (W * 0.5 + 0.002))
				n.append((side * a * 0.9 + Vector3.UP * (1.05 - absf(a)) + along * (f - 0.5) * (1.0 - e)).normalized())
				u.append(Vector2(top * e * sqrt(maxf(1.0 - a * a, 0.0)), 0.0))
		for i: int in m:
			for j: int in R - 1:
				var q: int = b + i * R + j
				ix.append_array([q, q + 1, q + R + 1, q, q + R + 1, q + R])
	var A: Array = []
	A.resize(Mesh.ARRAY_MAX)
	A[Mesh.ARRAY_VERTEX] = v
	A[Mesh.ARRAY_NORMAL] = n
	A[Mesh.ARRAY_TEX_UV] = u
	A[Mesh.ARRAY_INDEX] = ix
	var o: ArrayMesh = ArrayMesh.new()
	if v.size() > 0:
		o.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, A)
	return o
