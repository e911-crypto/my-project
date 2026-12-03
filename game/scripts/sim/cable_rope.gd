class_name CableRope
extends Node3D
## Кабель выгрузки VHMS: гибкий шнур постоянной длины (интегрирование Верле, ограничения длины звеньев и изгиба), провисает
## под своим весом, лежит на полу и сиденьях (коробки-коллайдеры в осях машины), обходит бёдра и колени сидящего (сферы).
## Концы — разъёмы: каждый держит рука, гнездо или лежит свободно (end_a / end_b — Callable, возвращающий Transform3D разъёма
## в осях родителя, либо null — конец свободен). Отрисовка — звенья-цилиндры (MultiMesh) и корпуса разъёмов.
const N := 30
var length := 1.2
var radius := 0.0055
var pts: PackedVector3Array = []
var prev: PackedVector3Array = []
var end_a = null          # Callable → Transform3D (ось разъёма — +z: направление ввода в гнездо)
var end_b = null
var boxes: Array = []     # AABB в осях родителя (пол кабины, подушки, пульт)
var floor_y := -INF
var spheres := Callable() # → Array [[центр, радиус], …] в осях родителя (тело сидящего)
var _mm: MultiMeshInstance3D
var plug_a: Node3D
var plug_b: Node3D

func _init(len_m := 1.2) -> void:
	length = len_m

func setup(a0: Vector3, b0: Vector3) -> void:
	pts.resize(N); prev.resize(N)
	for i in N:
		var u := float(i) / float(N - 1)
		var p := a0.lerp(b0, u) + Vector3(0, -0.15 * sin(u * PI), 0)
		pts[i] = p; prev[i] = p
	var cm := StandardMaterial3D.new(); cm.albedo_color = Color(0.07, 0.07, 0.075); cm.roughness = 0.45; cm.metallic_specular = 0.6
	var cy := CylinderMesh.new(); cy.top_radius = radius; cy.bottom_radius = radius; cy.height = 1.0; cy.radial_segments = 8; cy.rings = 1
	cy.material = cm
	var mm := MultiMesh.new(); mm.transform_format = MultiMesh.TRANSFORM_3D; mm.mesh = cy; mm.instance_count = N - 1
	_mm = MultiMeshInstance3D.new(); _mm.multimesh = mm; add_child(_mm)
	plug_a = _plug(Vector3(0.018, 0.011, 0.034), Color(0.16, 0.16, 0.17))      # штекер USB к ноутбуку
	plug_b = _plug(Vector3(0.034, 0.034, 0.05), Color(0.2, 0.2, 0.21))     # круглый разъём к контроллеру (байонет)
	var ring := MeshInstance3D.new(); var cyl := CylinderMesh.new(); cyl.top_radius = 0.019; cyl.bottom_radius = 0.019; cyl.height = 0.018
	var rm := StandardMaterial3D.new(); rm.albedo_color = Color(0.6, 0.6, 0.62); rm.metallic = 0.9; rm.roughness = 0.3; cyl.material = rm
	ring.mesh = cyl; ring.rotation.x = PI / 2; ring.position = Vector3(0, 0, 0.022); plug_b.add_child(ring)

func _plug(size: Vector3, col: Color) -> Node3D:
	var n := Node3D.new(); add_child(n)
	var mi := MeshInstance3D.new(); var bm := BoxMesh.new(); bm.size = size; mi.mesh = bm
	var m := StandardMaterial3D.new(); m.albedo_color = col; m.roughness = 0.5; bm.material = m
	mi.position = Vector3(0, 0, -size.z * 0.5 + 0.004); n.add_child(mi)       # торец разъёма — в начале координат, корпус позади
	var sl := MeshInstance3D.new(); var sm := CylinderMesh.new(); sm.top_radius = radius * 1.6; sm.bottom_radius = radius * 1.3; sm.height = 0.03
	sm.material = m; sl.mesh = sm; sl.rotation.x = PI / 2; sl.position = Vector3(0, 0, -size.z - 0.012); n.add_child(sl)   # хвостовик
	return n

func _end_xf(e) -> Variant:
	if e == null: return null
	return (e as Callable).call()

func _physics_process(dt: float) -> void:
	if pts.is_empty(): return
	dt = minf(dt, 1.0 / 60.0)
	var seg := length / float(N - 1)
	var g := Vector3(0, -9.81, 0) * dt * dt
	var xa = _end_xf(end_a); var xb = _end_xf(end_b)
	for i in N:
		var p := pts[i]
		var v := (p - prev[i]) * 0.985                                          # воздух и внутреннее трение оплётки
		prev[i] = p; pts[i] = p + v + g
	var sph: Array = spheres.call() if spheres.is_valid() else []
	for it in 16:
		# концы: точка выхода шнура из хвостовика разъёма
		if xa != null: pts[0] = (xa as Transform3D) * Vector3(0, 0, -0.045); pts[1] = (xa as Transform3D) * Vector3(0, 0, -0.045 - seg)
		if xb != null: pts[N - 1] = (xb as Transform3D) * Vector3(0, 0, -0.065); pts[N - 2] = (xb as Transform3D) * Vector3(0, 0, -0.065 - seg)
		for i in N - 1:
			var d := pts[i + 1] - pts[i]; var L := d.length()
			if L < 1e-6: continue
			var c := d * (1.0 - seg / L) * 0.5
			var fa := 0.0 if (i <= 1 and xa != null) else 1.0
			var fb := 0.0 if (i + 1 >= N - 2 and xb != null) else 1.0
			if fa + fb == 0.0: continue
			pts[i] += c * (2.0 * fa / (fa + fb)); pts[i + 1] -= c * (2.0 * fb / (fa + fb))
		for i in range(1, N - 1):                                                # жёсткость на изгиб: шнур не ломается углом
			var m := (pts[i - 1] + pts[i + 1]) * 0.5
			pts[i] = pts[i].lerp(m, 0.04)
		for i in N:                                                              # коллизии: шнур поверх поверхностей
			var p := pts[i]
			if p.y < floor_y + radius: p.y = floor_y + radius
			for b in boxes:
				var bb: AABB = b
				var q := p
				if q.x > bb.position.x - radius and q.x < bb.end.x + radius and q.y > bb.position.y - radius and q.y < bb.end.y + radius and q.z > bb.position.z - radius and q.z < bb.end.z + radius:
					var dx0 := q.x - (bb.position.x - radius); var dx1 := (bb.end.x + radius) - q.x
					var dy0 := q.y - (bb.position.y - radius); var dy1 := (bb.end.y + radius) - q.y
					var dz0 := q.z - (bb.position.z - radius); var dz1 := (bb.end.z + radius) - q.z
					var mn := minf(minf(minf(dx0, dx1), minf(dy0, dy1)), minf(dz0, dz1))
					if mn == dy1: q.y = bb.end.y + radius
					elif mn == dx0: q.x = bb.position.x - radius
					elif mn == dx1: q.x = bb.end.x + radius
					elif mn == dz0: q.z = bb.position.z - radius
					elif mn == dz1: q.z = bb.end.z + radius
					else: q.y = bb.position.y - radius
					p = q
			for s in sph:
				var c: Vector3 = s[0]; var r: float = float(s[1]) + radius
				var dd := p - c
				if dd.length_squared() < r * r and dd.length_squared() > 1e-8: p = c + dd.normalized() * r
			pts[i] = p
	_draw(xa, xb)

func _draw(xa, xb) -> void:
	var mm := _mm.multimesh
	for i in N - 1:
		var a := pts[i]; var b := pts[i + 1]; var d := b - a; var L := maxf(d.length(), 0.0005)
		var y := d / L; var x := y.cross(Vector3.UP if absf(y.y) < 0.95 else Vector3.RIGHT).normalized(); var z := x.cross(y)
		mm.set_instance_transform(i, Transform3D(Basis(x, y * (L + 0.002), z), (a + b) * 0.5))
	plug_a.visible = xa != null or true
	plug_b.visible = true
	plug_a.transform = xa if xa != null else _free_xf(0, 1)
	plug_b.transform = xb if xb != null else _free_xf(N - 1, N - 2)

## Свободный разъём лежит по направлению шнура
func _free_xf(i: int, j: int) -> Transform3D:
	var z := (pts[i] - pts[j]).normalized(); if z.length() < 0.5: z = Vector3.FORWARD
	var x := z.cross(Vector3.UP); if x.length() < 0.1: x = Vector3.RIGHT
	x = x.normalized(); var y := z.cross(x)
	return Transform3D(Basis(x, y, z), pts[i] + z * 0.04)

## Точка шнура: доля длины 0..1 (для захвата рукой середины при укладке)
func point_at(u: float) -> Vector3:
	return pts[clampi(int(round(u * float(N - 1))), 0, N - 1)]
