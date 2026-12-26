extends RefCounted
static func run(m: Node, _a: PackedStringArray) -> void:
	var T: Terrain = m.terrain
	var f: FileAccess = FileAccess.open(OS.get_environment("PITMAP") if OS.get_environment("PITMAP") != "" else "/tmp/claude-0/s/718508550657/scratchpad/m48/pit/h.bin", FileAccess.WRITE)
	f.store_32(T.n)
	f.store_buffer(T.h.to_byte_array())
	f.store_buffer(T.original.to_byte_array())
	var R: PackedFloat32Array = PackedFloat32Array()
	R.resize(T.n * T.n)
	for j: int in range(260, 560):
		for i: int in range(50, 540):
			R[j * T.n + i] = m.roads.lift_at(-1000.0 + i * 2.0, -1000.0 + j * 2.0)
	f.store_buffer(R.to_byte_array())
	f.close()
	for id: String in m.mining.faces:
		var F: Dictionary = m.mining.faces[id]
		print("ЗАБОЙ ", id, " E ", F.E, " S ", F.S, " Q ", F.Q, " f ", F.f, " s ", F.s, " т ", F.pile.tonnes, " creep ", F.ex.creep)
