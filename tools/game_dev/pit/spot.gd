extends RefCounted
## run pit/spot.gd — найти ровное пустое место в степи для кадра Урала: вдали от дорог, построек и техники
static func run(m, _a: PackedStringArray) -> void:
	var T = m.terrain; var S = m.roads.side; var best: Array = []
	for i in range(-18, 19):
		for j in range(-18, 19):
			var p := Vector2(i * 30.0, j * 30.0)
			var h: float = T.height_at(p.x, p.y); if h < -3.0 or h > 14.0: continue
			var d: float = S._d[clampi(roundi((p.y - Layout.WORLD_MIN) * 0.5), 0, S._n - 1) * S._n + clampi(roundi((p.x - Layout.WORLD_MIN) * 0.5), 0, S._n - 1)]
			if d < 14.0 or TownGround.zone(p.x, p.y): continue
			var flat := 0.0
			for q: Vector2 in [Vector2(12, 0), Vector2(-12, 0), Vector2(0, 12), Vector2(0, -12), Vector2(-25, -30), Vector2(-40, -48)]: flat = maxf(flat, absf(T.height_at(p.x + q.x, p.y + q.y) - h))
			if flat > 1.3: continue
			best.append([flat + absf(p.length() - 160.0) * 0.004, p, h, d])
	best.sort_custom(func(a, b): return a[0] < b[0])
	for k in mini(8, best.size()): print("МЕСТО ", best[k][1], " высота ", snappedf(best[k][2], 0.1), " до дороги ", snappedf(best[k][3], 1.0), " неровность ", snappedf(best[k][0], 0.01))
