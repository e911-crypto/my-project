class_name SwayCloth
extends Node
## Ткань в кабине на ходу: шторы на струне отклоняются от разгона и поворотов и качаются не в такт, ленты ремней дрожат между креплениями.
## Обычный материал детали заменяется на cab_cloth.gdshader с теми же цветом и рисунком; сетка общая, отклонение у каждой машины своё.
var _m: Array[ShaderMaterial] = []
var _f: Vector2 = Vector2(0.62, 0.78)        # частоты двух соседних полотен, Гц
var _z: float = 0.16                         # затухание
var _k: float = 0.85                         # длина свободной ткани, м: на столько уходит низ при ускорении в 1 g
var _lim: float = 0.18
var _a: Array[Vector2] = [Vector2.ZERO, Vector2.ZERO]
var _v: Array[Vector2] = [Vector2.ZERO, Vector2.ZERO]
var _at: Vector3

## nodes — где искать; src — материал ткани (null — все материалы этих узлов); kind 0 шторы, 1 ремни; ext — верх, низ, |x| и |z| стёкол
static func fit(par: Node3D, nodes: Array[Node], src: Material, kind: int, ext: Vector4, f := Vector2(0.62, 0.78), k := 0.85, lim := 0.18, z := 0.16) -> void:
	var c: SwayCloth = SwayCloth.new()
	c.name = "SwayCloth"
	c._f = f
	c._k = k
	c._lim = lim
	c._z = z
	c._at = Vector3(0, ext.x, 0)
	var made: Dictionary = {}
	for n: Node in nodes:
		var g: MeshInstance3D = n as MeshInstance3D
		if g == null or g.mesh == null:
			continue
		for i: int in g.mesh.get_surface_count():
			var s: StandardMaterial3D = g.mesh.surface_get_material(i) as StandardMaterial3D
			if s == null or (src != null and s != src):
				continue
			if not made.has(s):
				made[s] = _mat(s, kind, ext)
				c._m.append(made[s])
			g.set_surface_override_material(i, made[s])
		g.extra_cull_margin = maxf(g.extra_cull_margin, 0.2)
	if c._m.is_empty():
		c.free()
		return
	par.add_child(c)
	CabMotion.of(par).add(c)

static func _mat(s: StandardMaterial3D, kind: int, ext: Vector4) -> ShaderMaterial:
	var m: ShaderMaterial = ShaderMaterial.new()
	m.shader = load("res://shaders/cab_cloth.gdshader")
	var c: Color = s.albedo_color if not s.has_meta("real") else s.albedo_color.srgb_to_linear()      # цвета салона записаны линейными числами
	m.set_shader_parameter("col", Vector3(c.r, c.g, c.b))
	m.set_shader_parameter("rough", s.roughness)
	m.set_shader_parameter("spec", s.metallic_specular)
	m.set_shader_parameter("metal", s.metallic)
	if s.backlight_enabled:
		m.set_shader_parameter("back", Vector3(s.backlight.r, s.backlight.g, s.backlight.b))
	if s.normal_enabled and s.normal_texture != null:
		m.set_shader_parameter("nrm", s.normal_texture)
		m.set_shader_parameter("ns", s.normal_scale)
		m.set_shader_parameter("per_m", s.uv1_scale.x)
	m.set_shader_parameter("kind", kind)
	m.set_shader_parameter("ext", ext)
	return m

func cab_rest(m: CabMotion) -> void:
	for i: int in 2:
		_a[i] = _aim(m.gr)
		_v[i] = Vector2.ZERO
	_put()

func cab_step(m: CabMotion, dt: float) -> void:
	if not m.close:
		return
	var aim: Vector2 = _aim(m.force_at(_at))
	for i: int in 2:
		var w: float = TAU * (_f.x if i == 0 else _f.y)
		var n: int = maxi(1, ceili(dt * w * 4.0))
		for s: int in n:
			_v[i] += ((aim - _a[i]) * w * w - _v[i] * 2.0 * _z * w) * dt / n
			_a[i] = (_a[i] + _v[i] * dt / n).limit_length(_lim)
	_put()

func _aim(f: Vector3) -> Vector2:
	return (Vector2(f.x, f.z) / maxf(-f.y, 3.0) * _k).limit_length(_lim)

func _put() -> void:
	for q: ShaderMaterial in _m:
		q.set_shader_parameter("sw0", _a[0])
		q.set_shader_parameter("sw1", _a[1])
