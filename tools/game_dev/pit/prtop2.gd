extends RefCounted
## Что попадает в снимок отражений и в его тень: крупнейшие предметы по граням. аргументы: x y z
static func run(m, a) -> void:
	await load(p_lf()).run(m, a)
	var o := Vector3(float(a[0]), float(a[1]), float(a[2])); var r: RoomSet = RoomSet.at(o); var rp: ReflectionProbe = null
	if r != null and r.probes.size() > 0:
		rp = r.probes[maxi(r._zone(o), 0) * 2]
		if rp.get_parent() == null: r.add_child(rp)
	else: rp = ReflectionProbe.new(); m.add_child(rp); rp.global_position = o
	print("зонд ", rp.global_position + rp.origin_offset, " зон ", r.zones.size() if r else 0)
	var cl := rp.cull_mask; await ShotCull.aim_probe(m, rp, cl)
	for bit: int in [ShotCull.PRB, ShotCull.PCAST]:
		var q := []; var sum := 0; var p0: Vector3 = rp.global_position + rp.origin_offset; var foc := 64.0
		for e: Array in ShotCull.L:
			if is_instance_valid(e[0]) and e[0].layers & bit: q.append(e); sum += e[4]
		q.sort_custom(func(x: Array, y: Array) -> bool: return x[4] > y[4])
		print("== слой ", "снимок" if bit == ShotCull.PRB else "тень", ": ", q.size(), " предметов, ", sum)
		for e: Array in q.slice(0, 22):
			var bb: AABB = ShotCull._box(e); var dn := (p0 - p0.clamp(bb.position, bb.end)).length(); print("  %9d  dn %5.1f  r %5.1f  %s" % [e[4], dn, e[3], str(e[0].get_path()).right(110)])
static func p_lf() -> String: return "/tmp/claude-0/s/718508550657/scratchpad/m48/pit/lf.gd"
