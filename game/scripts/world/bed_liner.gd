class_name BedLiner
extends RefCounted
## Кузов самосвала изнутри: частая сетка обшивки (assets/bedliner/haul.res, строит scripts/dev/bed_liner_bake.gd) поверх листов кузова.
## Вид — shaders/bed_liner.gdshader: прогиб между рёбрами, вмятины, стёртая краска; всё растёт с остатком листа из WearSystem. После ремонта лист снова ровный.

const F: String = "res://assets/bedliner/haul.res"
static var _mat: ShaderMaterial

static func fit(v: Node3D, liner: Dictionary) -> void:
	if not is_instance_valid(v) or v.get("v2") != true or not ResourceLoader.exists(F):
		return
	var p: Node3D = v.get("body_pivot")
	if p == null:
		return
	var m: MeshInstance3D = p.get_node_or_null("BedLiner") as MeshInstance3D
	if m == null:
		if _mat == null:
			_mat = ShaderMaterial.new()
			_mat.shader = load("res://shaders/bed_liner.gdshader")
		m = MeshInstance3D.new()
		m.name = "BedLiner"
		m.mesh = load(F)
		m.material_override = _mat
		m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		m.visibility_range_end = 160.0
		m.set_meta("decal", true)
		p.add_child(m)
	m.set_instance_shader_parameter("w_floor", worn(liner.get("Днище", WearSystem.LINER_NEW)))
	m.set_instance_shader_parameter("w_side", worn(liner.get("Борта", WearSystem.LINER_NEW)))

static func worn(mm: float) -> float:
	return clampf((WearSystem.LINER_NEW - mm) / (WearSystem.LINER_NEW - WearSystem.LINER_MIN), 0.0, 1.0)
