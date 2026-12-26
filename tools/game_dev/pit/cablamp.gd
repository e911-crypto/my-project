extends RefCounted
## Лампы кабин по новой раскладке в уже запущенном мире
static func run(_m: Node, _a: Array) -> void:
	for c: CabinLight in CabinLight.all:
		var n: int = c._om.size()
		for i: int in n:
			c._om[i].position = c.box.position + Vector3(c.box.size.x * 0.5, c.box.size.y * 0.66, c.box.size.z * (0.86 if n < 4 else 0.94) * (i + 0.5) / n)
			c._om[i].omni_attenuation = 0.2
		c.set_meta("k", c.gain)
		if c.gain in [0.9, 0.6]:
			c.gain *= 1.15
	print("ЛАМПЫ КАБИН ", CabinLight.all.size())
