class_name WorkBoot
extends RefCounted
## Защитный рабочий ботинок: сетка assets/wear/boot.res (tools/interiors/make_boot.py), материалы по именам поверхностей.
## Расцветки: "tan" (нубук песочный, подошва каучук), "brown" (коричневая кожа), "dark" (тёмно-коричневая).

static var _cache: Dictionary = {}

const LEATHER: Dictionary = {"tan": Color8(176, 124, 64), "brown": Color8(112, 58, 34), "dark": Color8(64, 43, 35)}
const SOLE: Dictionary = {"tan": Color8(142, 100, 70), "brown": Color8(72, 60, 52), "dark": Color8(40, 38, 36)}
const LUG: Dictionary = {"tan": Color8(126, 82, 54), "brown": Color8(30, 29, 29), "dark": Color8(30, 29, 28)}
const WELT: Dictionary = {"tan": Color8(172, 130, 94), "brown": Color8(98, 60, 42), "dark": Color8(82, 50, 38)}
const STRIPE: Dictionary = {"tan": Color8(150, 108, 76), "brown": Color8(214, 198, 166), "dark": Color8(120, 92, 66)}
const THREAD: Dictionary = {"tan": Color8(226, 206, 166), "brown": Color8(222, 200, 160), "dark": Color8(206, 174, 112)}

static func mesh(kind: String) -> ArrayMesh:
	if _cache.has(kind):
		return _cache[kind]
	var src: ArrayMesh = load("res://assets/wear/boot.res")
	var out: ArrayMesh = src.duplicate() as ArrayMesh
	for i: int in out.get_surface_count():
		out.surface_set_material(i, _material(out.surface_get_name(i), kind))
	_cache[kind] = out
	return out

## Готовый ботинок: пол y = 0, носок смотрит в +z.
static func make(kind: String) -> MeshInstance3D:
	var mi: MeshInstance3D = MeshInstance3D.new()
	mi.mesh = mesh(kind)
	return mi

static func _std(color: Color, rough: float, metal: float = 0.0) -> StandardMaterial3D:
	var m: StandardMaterial3D = StandardMaterial3D.new()
	m.albedo_color = color
	m.roughness = rough
	m.metallic = metal
	return m

static func _grain(m: StandardMaterial3D, scale: Vector3, strength: float) -> StandardMaterial3D:
	m.normal_enabled = true
	m.normal_texture = load("res://assets/wear/grain_n.png")
	m.normal_scale = strength
	m.uv1_scale = scale
	m.texture_filter = BaseMaterial3D.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS_ANISOTROPIC
	return m

static func _material(part: String, kind: String) -> StandardMaterial3D:
	var lea: Color = LEATHER[kind]
	var m: StandardMaterial3D
	match part:
		"upper":
			m = _std(Color.WHITE, 1.0)
			m.albedo_texture = load("res://assets/wear/upper_%s.png" % kind)
			m.normal_enabled = true
			m.normal_texture = load("res://assets/wear/upper_n%s.png" % ("_tan" if kind == "tan" else ""))
			m.normal_scale = 1.0
			m.texture_repeat = false
			m.roughness_texture = load("res://assets/wear/upper_r%s.png" % ("_tan" if kind == "tan" else ""))
			m.roughness_texture_channel = BaseMaterial3D.TEXTURE_CHANNEL_RED
			m.roughness = 1.0
			m.metallic_specular = 0.34
			m.texture_filter = BaseMaterial3D.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS_ANISOTROPIC
		"collar":
			m = _grain(_std(Color8(33, 34, 37), 0.50), Vector3.ONE * 0.8, 0.8)
			m.normal_texture = load("res://assets/wear/crease_n.png")
		"tongue":
			m = _grain(_std(lea * 0.96, 0.75), Vector3(1.5, 2.0, 1.0), 1.0)
			m.cull_mode = BaseMaterial3D.CULL_DISABLED
		"trim":
			m = _grain(_std(lea * 0.62, 0.65), Vector3(2.0, 4.0, 1.0), 0.7)
		"loop":
			m = _grain(_std(Color8(44, 37, 32) if kind == "brown" else lea * 0.84, 0.70), Vector3.ONE, 1.2)
		"lining":
			m = _grain(_std(Color8(52, 46, 40), 0.95), Vector3(9.0, 5.0, 1.0), 1.4)
			m.cull_mode = BaseMaterial3D.CULL_DISABLED
		"label":
			m = _std(Color.WHITE, 0.55)
			m.albedo_texture = load("res://assets/wear/label.png")
			m.cull_mode = BaseMaterial3D.CULL_DISABLED
		"metal":
			m = _std(Color8(150, 136, 108), 0.34, 1.0)
		"lace":
			m = _std(Color.WHITE, 0.8)
			m.albedo_texture = load("res://assets/wear/lace_%s.png" % kind)
			m.uv1_scale = Vector3(2.0, 1.0, 1.0)
			m.texture_filter = BaseMaterial3D.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS_ANISOTROPIC
		"tip":
			m = _std(Color8(28, 24, 20), 0.4)
		"sole":
			m = _grain(_std(SOLE[kind], 0.72), Vector3(0.6, 1.0, 1.0), 0.5)
		"welt":
			m = _grain(_std(WELT[kind], 0.55), Vector3(0.6, 1.0, 1.0), 0.6)
		"lug":
			m = _grain(_std(LUG[kind], 0.80), Vector3(0.6, 1.0, 1.0), 0.6)
		"stripe":
			m = _std(STRIPE[kind], 0.7)
		"stitch":
			m = _std(THREAD[kind], 0.8)
		_:
			m = _std(Color(0.5, 0.5, 0.5), 0.8)
	return m
