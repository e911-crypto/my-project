class_name Cladding
extends RefCounted
## Кровельная обшивка настоящей геометрией: профилированный лист (гребни трапецией), конёк уголком, снегозадержатели, карнизный подшив.

## Лист: c — центр, u — вдоль конька, v — вниз по скату (единичные), lu × lv — размер, pitch — шаг гребня, amp — высота. Фаза гребней совпадает с рисунком саморезов в facade.gdshader
static func sheet(parent: Node3D, mat: Material, c: Vector3, u: Vector3, v: Vector3, lu: float, lv: float, pitch := 0.2, amp := 0.035) -> MeshInstance3D:
	var n := u.cross(v).normalized(); if n.y < 0.0: n = -n
	var t := Vector3.UP.cross(n).normalized(); if t.dot(u) < 0.0: u = -u
	var w0 := c.dot(t); var s := []; var a := w0 - lu * 0.5; var b := w0 + lu * 0.5
	var br := [[0.0, 0.0], [0.30, 0.0], [0.40, 1.0], [0.72, 1.0], [0.82, 0.0]]; var h := func(x: float) -> float: var f := fposmod(x / pitch, 1.0); return clampf((f - 0.30) / 0.10, 0.0, 1.0) * clampf((0.82 - f) / 0.10, 0.0, 1.0) * amp
	s.append([a, h.call(a)])
	for i in range(int(floor(a / pitch)), int(ceil(b / pitch)) + 1): for q: Array in br: var x: float = (i + q[0]) * pitch; if x > a + 0.002 and x < b - 0.002 and q[0] > 0.0: s.append([x, q[1] * amp])
	s.append([b, h.call(b)])
	var V := PackedVector3Array(); var N := PackedVector3Array(); var e := v * lv * 0.5
	for i in s.size() - 1:
		var p0: Vector3 = c + t * (s[i][0] - w0) + n * s[i][1]; var p1: Vector3 = c + t * (s[i + 1][0] - w0) + n * s[i + 1][1]; var d := (p1 - p0).normalized(); var m := (n - d * n.dot(d)).normalized()
		for sd: float in [1.0, -1.0]:
			var o := Vector3.ZERO if sd > 0.0 else -n * 0.0012; var q := [p0 - e + o, p1 - e + o, p1 + e + o, p0 + e + o]; var cw: bool = (q[1] - q[0]).cross(q[2] - q[0]).dot(m * sd) < 0.0
			for k: int in ([0, 1, 2, 0, 2, 3] if cw else [0, 2, 1, 0, 3, 2]): V.append(q[k]); N.append(m * sd)
	var A := []; A.resize(Mesh.ARRAY_MAX); A[Mesh.ARRAY_VERTEX] = V; A[Mesh.ARRAY_NORMAL] = N; var am := ArrayMesh.new(); am.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, A)
	var mi := MeshInstance3D.new(); mi.mesh = am; mi.material_override = mat; parent.add_child(mi); return mi

## Трубчатый снегозадержатель над карнизом: две трубы на опорах через 1,1 м
static func snow_guard(k: Kit, mat: Material, a: Vector3, b: Vector3, n: Vector3, v: Vector3) -> void:
	var L := a.distance_to(b); var d := (b - a) / L
	for h: float in [0.075, 0.165]: k.tube(mat, [a + n * h, b + n * h], 0.0125, 8)
	for i in int(L / 1.1) + 1:
		var p := a + d * minf(i * 1.1 + 0.05, L - 0.05); k.tube(mat, [p + v * 0.10 + n * 0.004, p + n * 0.19], 0.008, 6); k.tube(mat, [p - v * 0.09 + n * 0.004, p + n * 0.11], 0.008, 6); k.tube(mat, [p - v * 0.12 + n * 0.006, p + v * 0.13 + n * 0.006], 0.011, 6)
