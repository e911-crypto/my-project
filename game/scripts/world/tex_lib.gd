class_name TexLib
extends RefCounted
## Библиотека отделочных материалов интерьеров: фототекстуры Poly Haven (CC0, assets/textures/<набор>/diff|nor|rough.jpg),
## наложение по мировым координатам (трипланар) в реальном масштабе — без растяжений на стенах, полах и мебели любой формы.
## Материал детали в модели Blender называется «int_<ключ>» — при загрузке здания он заменяется материалом отсюда.

## ключ → [набор текстур, размер плитки текстуры в метрах, оттенок, металличность]
const LIB := {
	"lino": ["linoleum_brown", 2.0, Color(1, 1, 1), 0.0],              # линолеум жилых комнат и кабинетов
	"lino_old": ["old_linoleum_flooring_01", 2.0, Color(1, 1, 1), 0.0],  # линолеум коридоров
	"tile_floor": ["floor_tiles_06", 1.2, Color(1, 1, 1), 0.0],         # кафель пола санузлов и душевых
	"tile_wall": ["long_white_tiles", 1.0, Color(1, 1, 1), 0.0],        # белый кафель стен
	"tile_int": ["interior_tiles", 1.2, Color(1, 1, 1), 0.0],           # кафель столовой
	"tile_antiskid": ["anti_skid_tiles", 1.0, Color(1, 1, 1), 0.0],     # противоскользящая плитка кухни, душевых
	"wood_light": ["hinoki_planks", 1.6, Color(1, 1, 1), 0.0],          # светлое дерево (полки, столешницы, скамьи)
	"wood_pine": ["coated_pine", 1.6, Color(1, 1, 1), 0.0],             # сосна под лаком (мебель, двери)
	"laminate": ["laminate_floor_02", 2.0, Color(1, 1, 1), 0.0],        # ламинат кабинетов АБК
	"plaster": ["painted_plaster_wall", 3.0, Color(1.0, 1.0, 1.0), 0.0],   # потолки: светлая окрашенная штукатурка
	"plaster_paint": ["painted_plaster_wall", 2.5, Color(0.93, 0.95, 0.97), 0.0],   # стены, окрашенные краской
	"concrete_shop": ["hangar_concrete_floor", 4.0, Color(1, 1, 1), 0.0],  # бетонный пол цеха РМУ, склада
	"concrete_paint": ["painted_concrete", 3.0, Color(1, 1, 1), 0.0],   # окрашенный бетон (пол бытовок, лестницы)
	"steel_plate": ["metal_plate", 1.0, Color(1, 1, 1), 0.85],          # рифлёный металл (ступени, площадки)
	"fabric": ["fabric_pattern_05", 0.6, Color(1, 1, 1), 0.0],          # ткань (шторы, покрывала)
	"leather": ["brown_leather", 0.8, Color(1, 1, 1), 0.0],             # кожа/кожзам (кресла, сиденья)
	"profile": ["corrugated_iron_02", 2.0, Color(0.9, 0.92, 0.95), 0.6],  # профлист (внутренняя обшивка модулей)
	"granite": ["granite_tile", 1.2, Color(1, 1, 1), 0.0],              # керамогранит (вход АБК, раздача)
}
static var _cache := {}

static func mat(key: String) -> StandardMaterial3D:
	if _cache.has(key): return _cache[key]
	if not LIB.has(key): return null
	var e: Array = LIB[key]
	var dir := "res://assets/textures/%s/" % e[0]
	var m := StandardMaterial3D.new()
	if ResourceLoader.exists(dir + "diff.jpg"): m.albedo_texture = load(dir + "diff.jpg")
	m.albedo_color = e[2]
	if ResourceLoader.exists(dir + "nor.jpg"):
		m.normal_enabled = true; m.normal_texture = load(dir + "nor.jpg"); m.normal_scale = 1.0
	if ResourceLoader.exists(dir + "rough.jpg"):
		m.roughness_texture = load(dir + "rough.jpg"); m.roughness_texture_channel = BaseMaterial3D.TEXTURE_CHANNEL_RED; m.roughness = 1.0
	m.metallic = float(e[3])
	m.uv1_triplanar = true; m.uv1_world_triplanar = true; m.uv1_triplanar_sharpness = 4.0
	m.uv1_scale = Vector3.ONE / float(e[1])
	m.texture_filter = BaseMaterial3D.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS_ANISOTROPIC
	_cache[key] = m
	return m

## То же для общей сетки (MultiMesh городка, обстановка комнат): материалы меняются в самой сетке, один раз
static func apply_mesh(mesh: Mesh) -> int:
	var n := 0
	if mesh == null or mesh.has_meta("texlib"): return 0
	mesh.set_meta("texlib", true)
	for i in mesh.get_surface_count():
		var sm: Material = mesh.surface_get_material(i)
		if sm == null or not str(sm.resource_name).begins_with("int_"): continue
		var key := str(sm.resource_name).substr(4)
		if key.find(".") > 0: key = key.substr(0, key.find("."))
		var m := mat(key)
		if m == null: continue
		var src := sm as BaseMaterial3D
		if src != null and src.vertex_color_use_as_albedo:
			var mc: StandardMaterial3D = m.duplicate(); mc.vertex_color_use_as_albedo = true; m = mc
		mesh.surface_set_material(i, m); n += 1
	return n

## Замена материалов «int_<ключ>» в сетке на текстурные (поверх материалов из Blender); возвращает число замен
static func apply(mi: MeshInstance3D) -> int:
	var n := 0
	if mi == null or mi.mesh == null: return 0
	for i in mi.mesh.get_surface_count():
		var sm: Material = mi.mesh.surface_get_material(i)
		if sm == null: continue
		var nm := str(sm.resource_name)
		if not nm.begins_with("int_"): continue
		var key := nm.substr(4)
		var dot := key.find(".")
		if dot > 0: key = key.substr(0, dot)
		var m := mat(key)
		if m == null: continue
		# цвет вершин (запечённое в Blender затенение AO) сохраняется — умножается на текстуру
		var src := sm as BaseMaterial3D
		if src != null and src.vertex_color_use_as_albedo:
			var mc: StandardMaterial3D = m.duplicate(); mc.vertex_color_use_as_albedo = true; m = mc
		mi.set_surface_override_material(i, m); n += 1
	return n
