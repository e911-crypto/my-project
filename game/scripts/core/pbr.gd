class_name PBR
extends RefCounted
## Фотограмметрические текстуры Poly Haven (CC0) из assets/textures/<набор>/: diff.jpg — цвет, nor.jpg — нормали (OpenGL),
## arm.jpg — AO (R) / шероховатость (G) / металл (B) либо rough.jpg — шероховатость. Загрузка с кешем.
static var _cache := {}
static func tex(id: String, map: String) -> Texture2D:
	var key := id + "/" + map
	if _cache.has(key): return _cache[key]
	var p := "res://assets/textures/%s/%s.jpg" % [id, map]
	var t: Texture2D = load(p) if ResourceLoader.exists(p) else null
	_cache[key] = t
	return t
## Наложить набор на материал: нормали, шероховатость (и AO из arm), при need_albedo — цвет фото, тонированный цветом материала.
## scale — размер образца в метрах; трипланар в координатах объекта (не «плывёт» у движущейся техники).
static func dress(m: BaseMaterial3D, id: String, scale: float, need_albedo := false, nscale := 1.0, world := false) -> void:
	var n := tex(id, "nor")
	if n != null: m.normal_enabled = true; m.normal_texture = n; m.normal_scale = nscale
	var arm := tex(id, "arm")
	if arm != null:
		m.roughness_texture = arm; m.roughness_texture_channel = BaseMaterial3D.TEXTURE_CHANNEL_GREEN; m.roughness = 1.0
		m.ao_enabled = true; m.ao_texture = arm; m.ao_texture_channel = BaseMaterial3D.TEXTURE_CHANNEL_RED; m.ao_light_affect = 0.3
	elif tex(id, "rough") != null:
		m.roughness_texture = tex(id, "rough"); m.roughness_texture_channel = BaseMaterial3D.TEXTURE_CHANNEL_RED; m.roughness = 1.0
	if need_albedo and tex(id, "diff") != null: m.albedo_texture = tex(id, "diff")
	m.uv1_triplanar = true; m.uv1_world_triplanar = world; m.uv1_triplanar_sharpness = 3.0
	var k := 1.0 / maxf(0.01, scale); m.uv1_scale = Vector3(k, k, k)
	m.texture_filter = BaseMaterial3D.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS_ANISOTROPIC
