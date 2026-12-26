extends RefCounted
## из чего складывается вес кадра в текущем виде
static func run(m, a: PackedStringArray) -> void:
	load("res://scripts/dev/tri_count.gd").report(m, a[0] if a.size() > 0 else "вид")
	var v: Viewport = m.get_viewport()
	for t in [0, 1]:
		print("ВИД ", ["видимое", "тени"][t], ": объектов ", RenderingServer.viewport_get_render_info(v.get_viewport_rid(), t, 0), " граней ", RenderingServer.viewport_get_render_info(v.get_viewport_rid(), t, 1), " вызовов ", RenderingServer.viewport_get_render_info(v.get_viewport_rid(), t, 2))
	var L := {}
	for l in m.find_children("*", "Light3D", true, false): if l.is_visible_in_tree() and l.shadow_enabled: L[l.get_class()] = L.get(l.get_class(), 0) + 1
	print("СВЕТ с тенью ", L)
