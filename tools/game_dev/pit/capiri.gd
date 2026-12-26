extends RefCounted
static func run(m: Node, a: Array) -> void:
	RoadIri.run(m, [])
	if RoadNear.me != null:
		for p: Vector3 in [Vector3(130, 0, 140), Vector3(42, 0, 40), Vector3(8, 0, -180), Vector3(-300, 0, -300)]:
			var t: int = Time.get_ticks_msec()
			RoadNear.me.settle(Vector3(p.x, m.terrain.height_at(p.x, p.z) + 2.0, p.z))
			var n: int = 0
			for q: Vector2i in RoadNear.me.tiles:
				for g: MeshInstance3D in RoadNear.me.tiles[q]:
					n += g.mesh.get_faces().size() / 3
			print("ПОЛОТНО ВБЛИЗИ ", p, ": участков ", RoadNear.me.tiles.size(), ", граней ", n, ", ", Time.get_ticks_msec() - t, " мс")
	DustDevils.me.spawn(Vector3(0, 0, -300), 1.0, 60.0)
	for i: int in 40:
		DustDevils.me.step(0.25)
	print("ВИХРИ ", DustDevils.me.all.size(), " кромок под снег ", Kit.thin.size())
	(load("res://../pit/capdump.gd") if false else load(ProjectSettings.globalize_path("res://").path_join("../pit/capdump.gd"))).run(m, a)
