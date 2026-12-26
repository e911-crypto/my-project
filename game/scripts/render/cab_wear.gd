class_name CabWear
extends RefCounted
## Следы эксплуатации в салоне: пыль, песок на ковриках, потёртости, залощенные руль и сиденья (shaders/cab_wear.gdshader).
## Высоты полов над опорой — из моделей салонов; запущенность — ОЦЕНКА по роду работы машины.
const SH: Shader = preload("res://shaders/cab_wear.gdshader")
## вид: [высота пола, м; запущенность 0…1]
const CAB: Dictionary = {"hilux": [0.610, 0.62], "l200": [0.585, 0.50], "patriot": [0.665, 0.78], "paz": [0.781, 0.70]}
static var _m: ShaderMaterial = null

## Накладка на деталь салона; false — для этой машины пола нет в таблице
static func dress(mi: MeshInstance3D, root: Node3D, kind: String) -> bool:
	if not CAB.has(kind):
		return false
	if _m == null:
		_m = ShaderMaterial.new()
		_m.shader = SH
	var nm: String = String(mi.name)
	var w: float = 1.0
	if "steer" in nm:
		w = 2.0
	elif "seat" in nm:
		w = 3.0
	mi.material_overlay = _m
	var c: Array = CAB[kind]
	mi.set_instance_shader_parameter("dirt_v", Vector4(c[1], mi.global_position.y - root.global_position.y, c[0], w))
	return true
