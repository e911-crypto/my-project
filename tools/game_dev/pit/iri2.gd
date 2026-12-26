extends RefCounted
static func run(m: Node, _a: Array) -> void:
	var R: Roads = m.roads
	for e: Dictionary in R.edges:
		if not (str(e.a) + str(e.b)) in ["PIT_TOPB36", "S_JPARK", "HJDUMP_J", "PIT_SRJ57"]:
			continue
		var off: float = float(e.w) * 0.14
		var A: PackedFloat32Array = []
		var B: PackedFloat32Array = []
		var C: PackedFloat32Array = []
		var s: float = 12.0
		var o: String = ""
		while s < float(e.len) - 12.0:
			var q: Array = R._at(e, s)
			var x: float = q[0].x - q[1].y * off
			var z: float = q[0].z + q[1].x * off
			var up: float = R.lift_at(x, z)
			var r: float = RoadRough.h(x, z)
			A.append(r)
			B.append(up - r)
			C.append(q[0].y)
			if s > 60.0 and s < 72.0:
				o += "%.3f/%.3f/%.2f " % [up - r, r, q[0].y - m.terrain.height_at(x, z)]
			s += 0.25
		print("IRI2 %s–%s: неровности %.1f, профиль %.1f, ось %.1f | %s" % [e.a, e.b, RoadIri.iri(A), RoadIri.iri(B), RoadIri.iri(C), o])
