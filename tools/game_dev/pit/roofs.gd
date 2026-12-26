extends RefCounted
static func run(m: Node, _a: Array) -> void:
	for r: RoomSet in RoomSet.all:
		var lo := Vector3.INF; var hi := -Vector3.INF
		for i: int in range(0, r.probes.size(), 2):
			var p: ReflectionProbe = r.probes[i]; var b := AABB(r.to_global(p.position) - p.size * 0.5, p.size)
			if b.position.y - m.terrain.height_at(b.get_center().x, b.get_center().z) > 1.2: continue
			lo = lo.min(b.position); hi = hi.max(b.end)
		if lo.x > 1e6: continue
		var c := (lo + hi) * 0.5
		print("КРЫША %s x %.1f…%.1f z %.1f…%.1f пол %.2f грунт %.2f город %s" % [r.name, lo.x, hi.x, lo.z, hi.z, lo.y, m.terrain.height_at(c.x, c.z), TownGround.zone(c.x, c.z)])
