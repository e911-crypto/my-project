extends RefCounted
## tumble.gd x z n wx wz сек — пустить n шаров из окрестности (x, z) по ветру и дать им докатиться
static func run(_m: Node, a: Array) -> void:
	var T: Tumbleweed = Tumbleweed.me
	var w: Vector3 = Vector3(float(a[3]), 0.0, float(a[4]))
	for i: int in int(a[2]):
		T._add(Vector3(float(a[0]) + T.rng.randf_range(-6.0, 6.0), 0.0, float(a[1]) + T.rng.randf_range(-6.0, 6.0)))
	var t: float = 0.0
	while t < float(a[5]):
		var g: Vector3 = w * (1.0 + 0.35 * sin(t * 0.9) + 0.2 * sin(t * 2.3))
		for d: Dictionary in T.all:
			if Vector2(d.p.x - float(a[0]), d.p.z - float(a[1])).length() < 60.0:
				T._step(d, g, 0.04, 0.0)
		t += 0.04
	for d: Dictionary in T.all.slice(-int(a[2])):
		print("ШАР ", (d.p as Vector3).snapped(Vector3.ONE * 0.01), " r ", snappedf(d.r, 0.01), " v ", snappedf((d.v as Vector3).length(), 0.01))
