extends RefCounted
## Высоты земли у отмостки РМУ и склада, что стоит на ней
static func run(m: Node, _a: Array) -> void:
	var T: Terrain = G.world.terrain
	for s: Array in [["РМУ", 126.94, 153.06, 88.94, 107.06], ["СКЛАД", 161.94, 194.06, 91.94, 108.06]]:
		var lo: float = 9.0
		var hi: float = -9.0
		var bad: String = ""
		for d: float in [0.2, 0.6, 1.0, 1.3]:
			var row: String = ""
			for i: int in 14:
				var x: float = lerpf(s[1], s[2], i / 13.0)
				var h: float = T.height_at(x, s[4] + d)
				lo = minf(lo, h)
				hi = maxf(hi, h)
				row += "%.2f " % h
				if h > 0.09 - 0.05 * d:
					bad += "(%.1f %.1f %.2f) " % [x, s[4] + d, h]
			print("ст юг ", s[0], " ", d, ": ", row)
			row = ""
			for i: int in 10:
				var z: float = lerpf(s[3], s[4], i / 9.0)
				row += "%.2f/%.2f " % [T.height_at(s[1] - d, z), T.height_at(s[2] + d, z)]
			print("ст з/в ", s[0], " ", d, ": ", row)
		print("ст ИТОГ ", s[0], " ", lo, " ", hi, " выше плиты: ", bad)
	print("КОНЕЦ СЪЁМКИ")
