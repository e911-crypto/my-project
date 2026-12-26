class_name CabSkin
extends RefCounted
## Рельеф и рисунок отделки салонов — одинаково на всей технике: зернёный пластик торпедо и дверей, кожа руля и сидений, ткань, войлок потолка.
## Карты — со сканов настоящих материалов (assets/models/props/cabin/mat, CC0). Размер рисунка — в метрах: зерно торпедо 2,2 мм, жёсткого пластика 1,3 мм.
const DIR := "res://assets/models/props/cabin/mat/"
## вид: [карта, сторона плитки, м, сила нормалей, шероховатость (−1 — оставить), множитель цвета]
const K: Dictionary = {
	"soft": ["hide", 0.120, 1.25, 0.60, true],       # мягкая торпедо, верх дверей
	"hard": ["hide", 0.075, 1.0, 0.64, true],        # жёсткий литой пластик
	"satin": ["fine", 0.260, 1.0, -1.0, true],       # кожухи, клавиши, стойки приборов
	"hide": ["hide", 0.095, 1.2, 0.50, true],        # кожа руля и сидений
	"cloth": ["cloth", 0.150, 0.7, 0.92, true],      # обивочная ткань
	"weave": ["weave", 0.170, 0.9, 0.90, true],      # крупное плетение
	"felt": ["felt", 0.160, 0.8, 0.95, true],        # потолок, обивка стоек
	"rubber": ["fine", 0.340, 1.2, 0.78, true],      # коврики, пыльники
	"perf": ["perf", 0.0224, 1.0, 0.55, true]}       # сетка динамика: отверстия через 3,2 мм
static var _t: Dictionary = {}

static func tex(n: String) -> Texture2D:
	if not _t.has(n):
		var p: String = DIR + n + ".png"
		_t[n] = load(p) if ResourceLoader.exists(p) else null
	return _t[n]

## Рельеф на готовый материал; цвет остаётся прежним
static func dress(m: Material, kind: String, amp := 1.0) -> Material:
	var s: StandardMaterial3D = m as StandardMaterial3D
	if s == null or tex(K[kind][0] + "_n") == null:
		return m
	var k: Array = K[kind]
	s.set_meta("skin", true)      # Weathering такой материал не подменяет: у его шейдера нет карты рельефа
	s.uv1_triplanar = true
	s.uv1_triplanar_sharpness = 8.0
	s.uv1_scale = Vector3.ONE / float(k[1])
	s.normal_enabled = true
	s.normal_texture = tex(k[0] + "_n")
	s.normal_scale = float(k[2]) * amp
	if s.albedo_texture == null and k[4]:
		s.albedo_texture = tex(k[0] + "_a")
	if float(k[3]) > 0.0:
		s.roughness = float(k[3])
	s.texture_filter = BaseMaterial3D.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS_ANISOTROPIC
	return s

## Набор материалов кабины: ключ материала → вид отделки
static func all(M: Dictionary, map: Dictionary) -> void:
	for q: String in map:
		if M.has(q):
			dress(M[q], map[q])
