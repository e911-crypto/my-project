extends RefCounted
static func run(m: Node, _a: PackedStringArray) -> void:
	var u: Node3D = DemoFleet.unit(m, "5"); if u == null: print("УАЗ не найден"); return
	var eye := u.find_children("Eye", "Marker3D", true, false)[0] as Marker3D; var b := eye.get_parent() as Node3D
	for c: Node in b.get_children(): if c.name.begins_with("CabFill"): c.queue_free()
	for q: Array in [[Vector3(0.0, 1.78, 0.30), 0.55, 1.7], [Vector3(-0.35, 1.45, 0.05), 0.30, 1.4], [Vector3(0.62, 1.55, 0.10), 0.22, 1.1], [Vector3(0.30, 1.10, 0.20), 0.10, 0.9]]:
		var l := OmniLight3D.new(); l.name = "CabFill"; l.position = q[0]; l.light_energy = q[1]; l.omni_range = q[2]; l.omni_attenuation = 1.2; l.light_color = Color(0.93, 0.95, 1.0); l.light_specular = 0.1; l.shadow_enabled = false; b.add_child(l)
	print("СВЕТ КАБИНЫ УАЗ добавлен")
