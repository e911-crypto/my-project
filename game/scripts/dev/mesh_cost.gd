class_name MeshCost
extends RefCounted
## Сколько весит самосвал (--meshcost): треугольники по размеру деталей, тени, уровни детализации.
static func run(m) -> void:
	var t: HaulTruck = null; for v in m.vehicles: if v is HaulTruck: t = v; break
	var L := []; var tot := 0; var sh := 0; var by := {}; var lods := 0; var vr := 0
	for n in t.find_children("*", "GeometryInstance3D", true, false):
		var me: Mesh = null; var k := 1
		if n is MeshInstance3D: me = n.mesh
		elif n is MultiMeshInstance3D and n.multimesh != null: me = n.multimesh.mesh; k = n.multimesh.instance_count
		if me == null: continue
		var tr := 0; for s in me.get_surface_count(): var a := RenderingServer.mesh_get_surface(me.get_rid(), s); tr += (int(a.index_count) if a.has("index_count") and int(a.index_count) > 0 else int(a.vertex_count)) / 3; lods = maxi(lods, a.lods.size() if a.has("lods") else 0)
		tr *= k; tot += tr; var c: bool = n.cast_shadow != GeometryInstance3D.SHADOW_CASTING_SETTING_OFF; if c: sh += tr
		if n.visibility_range_end > 0.0: vr += tr
		var sz: float = me.get_aabb().size.length(); L.append([tr, str(t.get_path_to(n)).right(60), snappedf(sz, 0.01), k, c, n.visibility_range_end, n.is_visible_in_tree()])
	L.sort_custom(func(a, b): return a[0] > b[0]); print("ВЕС машина: %d узлов, %d треугольников, в тенях %d, с пределом дальности %d, уровней детализации до %d" % [L.size(), tot, sh, vr, lods])
	for i in mini(28, L.size()): print("  ", L[i])
	m.get_tree().quit()
