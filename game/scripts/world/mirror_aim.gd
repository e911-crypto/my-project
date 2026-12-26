class_name MirrorAim
extends RefCounted
## Зеркала заднего вида настроены под водителя: стекло отражает по нормали, которая делит пополам угол между глазом и взглядом назад.
## Было: нормаль строго назад — луч уходил вбок и вниз, и в наружных зеркалах стоял ровный серый асфальт (кадр 167 от 26.12.2026).
const R_OUT := 1.6                         # радиус сферы наружного зеркала, м (ОЦЕНКА: у легковых 1,2–2,0)

## root — кузов в своих осях (x влево, z вперёд), eye — глаз водителя в тех же осях
static func fit(root: Node3D, eye: Vector3, mat: Material) -> int:
	var n: int = 0
	for q: Node in root.find_children("*", "MeshInstance3D", true, false):
		var mi: MeshInstance3D = q as MeshInstance3D
		if mi.mesh is ArrayMesh:
			for i: int in mi.mesh.get_surface_count():
				if mi.mesh.surface_get_material(i) == mat:
					n += _aim(mi, i, _to(mi, root), eye)
	return n

static func _to(mi: Node3D, root: Node3D) -> Transform3D:
	var t: Transform3D = mi.transform
	var p: Node = mi.get_parent()
	while p != null and p != root:
		if p is Node3D:
			t = (p as Node3D).transform * t
		p = p.get_parent()
	return t

static func _aim(mi: MeshInstance3D, si: int, t: Transform3D, eye: Vector3) -> int:
	var src: ArrayMesh = mi.mesh as ArrayMesh
	var a: Array = src.surface_get_arrays(si)
	var V: PackedVector3Array = a[Mesh.ARRAY_VERTEX]
	var N: PackedVector3Array = a[Mesh.ARRAY_NORMAL]
	var lo: Vector3 = Vector3.INF
	var hi: Vector3 = -Vector3.INF
	var f: Vector3 = Vector3.ZERO
	for i: int in V.size():
		lo = lo.min(t * V[i])
		hi = hi.max(t * V[i])
		f += t.basis * N[i]
	var c: Vector3 = (lo + hi) * 0.5
	f = f.normalized()
	var out: bool = absf(c.x) > 0.5
	var back: Vector3 = Vector3(signf(c.x) * 0.10, -0.045, -1.0).normalized() if out else Vector3(0.0, -0.02, -1.0).normalized()
	var m: Vector3 = ((eye - c).normalized() + back).normalized()
	if m.dot(f) < 0.5:                       # это не зеркало заднего вида
		return 0
	var inv: Basis = t.basis.inverse()
	for i: int in V.size():
		var d: Vector3 = t * V[i] - c
		N[i] = (inv * ((m + (d - m * d.dot(m)) / R_OUT).normalized() if out else m)).normalized()
	a[Mesh.ARRAY_NORMAL] = N
	var am: ArrayMesh = ArrayMesh.new()
	for i: int in src.get_surface_count():
		var b: Array = a if i == si else src.surface_get_arrays(i)
		am.add_surface_from_arrays(src.surface_get_primitive_type(i), b)
		am.surface_set_material(i, src.surface_get_material(i))
	mi.mesh = am
	return 1
