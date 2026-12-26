extends RefCounted
static func run(m: Node, _a: Array) -> void:
	for F: Dictionary in m.mining.faces.values():
		var p: Node3D = F.pile
		var h: RockHeap = p.heap
		var n: int = 0
		var hang: int = 0
		var inst: int = 0
		if h.bits != null:
			for c: Node in h.bits.get_children():
				if c is MultiMeshInstance3D:
					n += 1
					for i: int in c.multimesh.instance_count:
						inst += 1
						var o: Vector3 = (c.global_transform * c.multimesh.get_instance_transform(i)).origin
						if o.y > m.terrain.height_at(o.x, o.z) + maxf(p.height(o.x, o.z), 0.0) + 0.8:
							hang += 1
		print("РАЗВАЛ ", F.name, " т ", int(p.tonnes), "/", int(p.max_t), " drawn ", p._drawn, " сетка видна ", h.mi.visible, " верх ", snappedf(h.top, 0.1), " групп ", n, " камней ", inst, " выше породы ", hang, " место ", p.global_position)
	print("РАЗВАЛЫ — всё")
