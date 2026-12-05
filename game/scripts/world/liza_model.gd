class_name LizaModel
## Модель Лизы (детальная, по фото): настройка материалов после загрузки GLB.
## В утверждённых рендерах лицо — фото «собственным светом» (без затенения), кожа головы и шеи частично светится сама, а кисти
## и одежда освещаются сценой. Здесь то же: лицо, глаза, ресницы, зубы — только свечение (цвета текстур заранее пересчитаны
## под тональную кривую игры, см. tools: game_look.py), кожа — обычный материал со своей картой свечения из файла модели.

const HAIR_SHADER := "res://shaders/liza_hair.gdshader"
static var hair_mat: ShaderMaterial = null                 # общий материал волос (параметры ветра задаются на нём)

const SELF_LIT := ["liza_face", "liza_decal", "liza_eye_l", "liza_eye_r", "liza_tooth", "liza_mouth", "liza_lash"]

## glow — доля собственного свечения лица (1 — днём и в освещённом помещении; меньше — в темноте)
static func setup_materials(root: Node3D, glow := 1.0, vis_end := 60.0) -> void:
	for mi: MeshInstance3D in root.find_children("*", "MeshInstance3D", true, false):
		mi.visibility_range_end = vis_end
		for si in mi.mesh.get_surface_count():
			var m := mi.mesh.surface_get_material(si) as StandardMaterial3D
			if m == null: continue
			var nm := String(m.resource_name)
			if nm == "liza_hair":                                       # пряди — своим шейдером (полоски лицом к камере, блик вдоль волоса)
				if hair_mat == null: hair_mat = ShaderMaterial.new(); hair_mat.shader = load(HAIR_SHADER)
				mi.set_surface_override_material(si, hair_mat); mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF; mi.lod_bias = 16.0
				continue
			if m.has_meta("liza"):                                   # материал общий для всех экземпляров — настраивается один раз
				if m.emission_enabled: m.emission_energy_multiplier = glow
				continue
			m.set_meta("liza", true)
			if nm in SELF_LIT:
				m.emission_enabled = true; m.emission_operator = BaseMaterial3D.EMISSION_OP_MULTIPLY; m.emission_energy_multiplier = glow
				if m.albedo_texture != null: m.emission_texture = m.albedo_texture; m.emission = Color(1, 1, 1)
				else: m.emission = Color(m.albedo_color.r, m.albedo_color.g, m.albedo_color.b)
				m.albedo_color = Color(0, 0, 0, m.albedo_color.a)
				if not nm.begins_with("liza_eye"): m.metallic_specular = 0.0
			elif nm == "liza_skin":
				m.emission_energy_multiplier = glow
			if nm == "liza_nail":                                    # ногти: ровный натуральный тон с блеском (запечённая текстура давала полосы)
				m.albedo_texture = null; m.albedo_color = Color(0.86, 0.60, 0.55); m.roughness = 0.22; m.metallic_specular = 0.6
			if nm == "liza_face": m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA_DEPTH_PRE_PASS
			elif nm == "liza_decal": m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA; m.render_priority = 1
