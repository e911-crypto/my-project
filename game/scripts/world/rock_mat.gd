class_name RockMat
## Одна порода вскрыши на всём пути: в кузове, в падающих камнях, в навале и в обломках отвала. Фото приведены к средней яркости 0,20 —
## множитель цвета даёт альбедо породы (вскрыша серо-бурая ≈ 0,19–0,21, руда — серый порфирит, темнее).
static var _m := {}
static func _tone(kind: String) -> Color: return Color(0.86, 0.87, 0.86) if kind == "ore" else Color(1.04, 0.97, 0.89)

static func _std(id: String, tile: float, kind: String) -> StandardMaterial3D:
	var m := StandardMaterial3D.new(); PBR.dress(m, id, tile, true, 1.0)
	m.ao_enabled = true; m.ao_texture = PBR.tex(id, "arh"); m.ao_texture_channel = BaseMaterial3D.TEXTURE_CHANNEL_RED; m.ao_light_affect = 0.3
	m.roughness_texture = PBR.tex(id, "arh"); m.roughness_texture_channel = BaseMaterial3D.TEXTURE_CHANNEL_GREEN; m.roughness = 1.0
	m.metallic_specular = 0.35; m.albedo_color = _tone(kind); return m

## Навал в кузове: сплошная взорванная порода (фотоскан gray_rocks), координаты кузова
static func heap(kind: String) -> StandardMaterial3D:
	if not _m.has("h" + kind): _m["h" + kind] = _std("gray_rocks", 2.4, kind)
	return _m["h" + kind]

## Отдельный камень: скол скалы (rock030), координаты камня
static func stone(kind: String) -> StandardMaterial3D:
	if not _m.has("s" + kind): _m["s" + kind] = _std("rock030", 1.6, kind)
	return _m["s" + kind]

## Обломки, лежащие на грунте: тот же скол плюс пыль на верхних гранях, грунт и тень у основания, намокание
static func ground_stone() -> ShaderMaterial:
	if not _m.has("g"):
		var m := ShaderMaterial.new(); m.shader = load("res://shaders/rock_stone.gdshader")
		for p in [["rk_d", "rock030", "diff"], ["rk_n", "rock030", "nor"], ["rk_a", "rock030", "arh"]]: m.set_shader_parameter(p[0], PBR.tex(p[1], p[2]))
		_m["g"] = m
	return _m["g"]
