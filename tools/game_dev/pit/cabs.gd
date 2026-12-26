extends RefCounted
## Сервер кадров: где у каждой машины лобовое стекло и куда смотрит; ходят ли щётки в этот миг
static func run(m: Node, _a: PackedStringArray) -> void:
	for v: Node in m.vehicles:
		var w: Wipers = v.get_node_or_null("Wipers") as Wipers
		if w == null or w.items.is_empty():
			continue
		var b: Node3D = w.items[0][0][0]
		var mi: MeshInstance3D = b.get_parent()
		var o: Vector4 = mi.get_instance_shader_parameter("wz_o")
		var n: Vector4 = mi.get_instance_shader_parameter("wz_n")
		var nn: Vector3 = Vector3(n.x, n.y, n.z)
		var up: Vector3 = (Vector3.UP - nn * nn.y).normalized()
		var c: Vector3 = mi.global_transform * (Vector3(o.x, o.y, o.z) + up * n.w * 0.5)
		var d: Vector3 = (mi.global_basis * nn).normalized()
		print("КАБИНА ", v.get("number"), " | ", v.get("kind"), " | ", c.snappedf(0.01), " | ", int(rad_to_deg(atan2(d.x, d.z))), " | ", w._engine(), " ", w.on, " ", snappedf(w.t, 0.01), "/", snappedf(w.tc, 0.01), " | ", v.get("status_text"))
