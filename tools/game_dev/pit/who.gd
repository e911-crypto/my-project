extends RefCounted
# кто висит над землёй у точки: who.gd x z радиус
static func run(m: Node, a: Array) -> void:
	var c: Vector3 = Vector3(float(a[0]), 0.0, float(a[1]))
	var R: float = float(a[2])
	var T: Terrain = G.world.terrain
	for n: Node in m.get_tree().root.find_children("*", "Node3D", true, false):
		if n is MultiMeshInstance3D and n.multimesh != null and n.is_visible_in_tree():
			var k: int = 0
			var all: int = 0
			var ex: String = ""
			var mm: MultiMesh = n.multimesh
			var cnt: int = mm.instance_count if mm.visible_instance_count < 0 else mm.visible_instance_count
			if cnt > 60000 or cnt == 0: continue
			var gx: Transform3D = n.global_transform
			for i: int in cnt:
				var p: Vector3 = gx * mm.get_instance_transform(i).origin
				if absf(p.x - c.x) > R or absf(p.z - c.z) > R: continue
				all += 1
				var h: float = p.y - T.height_at(p.x, p.z)
				if h > 1.2:
					k += 1
					if ex == "": ex = "%s h %.1f масштаб %.2f" % [p, h, mm.get_instance_transform(i).basis.get_scale().x]
			if k > 0: print("ВИСИТ ММ ", n.get_path(), " ", k, " из ", all, " ", ex)
		elif n is RigidBody3D:
			var p: Vector3 = n.global_position
			if absf(p.x - c.x) < R and absf(p.z - c.z) < R:
				var h: float = p.y - T.height_at(p.x, p.z)
				if h > 1.2: print("ВИСИТ ТЕЛО ", n.get_path(), " h ", snappedf(h, 0.1), " сон ", n.sleeping, " заморожено ", n.freeze, " v ", n.linear_velocity)
	print("КТО ВИСИТ — всё")
