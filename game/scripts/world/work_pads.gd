class_name WorkPads
extends RefCounted
## Границы рабочих площадок забоев для шейдеров рельефа и растений (work_pads.gdshaderinc). Публикуются заново, когда забой ушёл вперёд.
static func publish(F: Dictionary) -> void:
	if DisplayServer.get_name() == "headless" or not F.has("EX1") or not F.has("EX2"):
		return
	for q: Array in [["work_pad1", F.EX1], ["work_pad2", F.EX2]]:
		var d: Dictionary = q[1]
		if not d.has("E") or not d.has("f"):
			return
		RenderingServer.global_shader_parameter_set(q[0], Vector4(d.E.x, d.E.z, d.f.x, d.f.z))
	RenderingServer.global_shader_parameter_set("work_lvl", Vector4(F.EX1.level, F.EX2.level, 1.0, 0.0))
	if VegMap.get_me() != null and G.world.get("terrain") != null:
		VegMap.me.refresh(G.world.terrain)              # трава и камни: карта посчитана при постройке мира, до расстановки забоев
