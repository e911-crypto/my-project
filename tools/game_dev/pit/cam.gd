extends RefCounted
## cam.gd x y z — поставить камеру (y < −900 — высота над землёй), чтобы пыль и ветер рождались вокруг будущего кадра
static func run(m: Node, a: Array) -> void:
	var p: Vector3 = Vector3(float(a[0]), float(a[1]), float(a[2]))
	if p.y < -900.0:
		p.y = m.ground_at(p.x, p.z) + 1000.0 + p.y
	m.rig.cam.global_position = p
	print("КАМЕРА ", p)
