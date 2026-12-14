class_name NiyaraFigure
extends Node3D
## НИЯРА — детальная модель из Blender (спецодежда, рабочие ботинки, каска): стоящая фигура без скелета.
##
## Модель собирает tools/niyara/export_game_workwear.py из сцены проекта medsim-3d: кожа — только видимая (голова, шея, кисти),
## волосы, брови и ресницы — ленты с цветом в вершинах, одежда и обувь — отдельные узлы g_*, каска — узлы g_helmet_*
## (в помещении скрывается: set_helmet(false)). Лицом модель смотрит по +Z узла.

const GLB := "res://assets/heads/niyara_workwear.glb"
const META := "res://assets/heads/niyara_workwear.json"

var model: Node3D
var helmet_on := true

static func available() -> bool:
	return ResourceLoader.exists(GLB)

func _ready() -> void:
	model = (load(GLB) as PackedScene).instantiate(); add_child(model)
	if FileAccess.file_exists(META):                          # подошвы ботинок — на уровень пола
		var meta: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(META))
		model.position.y = -float(meta.get("foot_z", 0.0))
	for mi: MeshInstance3D in model.find_children("*", "MeshInstance3D", true, false):
		mi.visibility_range_end = 150.0
		for si in mi.mesh.get_surface_count():
			var m := mi.mesh.surface_get_material(si) as StandardMaterial3D
			if m == null or m.has_meta("niyara"): continue
			m.set_meta("niyara", true)                           # материал общий для всех экземпляров — настраивается один раз
			var nm := String(m.resource_name)
			if nm == "g_hair":                                   # ленты волос: видны с обеих сторон, цвет пряди — из вершин
				m.cull_mode = BaseMaterial3D.CULL_DISABLED; m.vertex_color_use_as_albedo = true; m.roughness = 0.42
				m.anisotropy_enabled = true; m.anisotropy = 0.4
			elif nm.begins_with("g_skin"):                       # кожа: тон в вершинах умножается на текстуру (в файле делён на 1,25)
				m.vertex_color_use_as_albedo = true; m.albedo_color = Color(1.25, 1.25, 1.25); m.roughness = 0.5
				m.subsurf_scatter_enabled = true; m.subsurf_scatter_strength = 0.25; m.subsurf_scatter_skin_mode = true
			elif nm.begins_with("g_eye"): m.roughness = 0.08; m.metallic_specular = 0.6
			elif nm == "g_reflect": m.metallic = 0.6; m.roughness = 0.3
	for mi: MeshInstance3D in model.find_children("Hair_*", "MeshInstance3D", true, false):
		mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	set_helmet(helmet_on)

## Каска: на площадке — надета, в помещении — снята
func set_helmet(on: bool) -> void:
	helmet_on = on
	if model == null: return
	for n: Node3D in model.find_children("g_helmet*", "Node3D", true, false): n.visible = on
