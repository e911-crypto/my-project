class_name FireflyGuard
extends CompositorEffect
## Гасит одиночные перегоревшие точки кадра до свечения (замечание заказчика 25.12.2026: белые шары с чёрной точкой в середине).
## Работает на всех видах: игра, кадры 4K, зеркала с собственным окружением.

var _rd: RenderingDevice
var _sh: RID
var _pl: RID


static func attach(we: WorldEnvironment) -> void:
	var c: Compositor = we.compositor if we.compositor != null else Compositor.new()
	var l: Array[CompositorEffect] = c.compositor_effects
	l.append(FireflyGuard.new())
	c.compositor_effects = l
	we.compositor = c


func _init() -> void:
	effect_callback_type = CompositorEffect.EFFECT_CALLBACK_TYPE_POST_TRANSPARENT
	RenderingServer.call_on_render_thread(_setup)


func _setup() -> void:
	_rd = RenderingServer.get_rendering_device()
	if _rd == null:
		return
	var f: RDShaderFile = load("res://shaders/firefly.glsl")
	_sh = _rd.shader_create_from_spirv(f.get_spirv())
	if _sh.is_valid():
		_pl = _rd.compute_pipeline_create(_sh)


func _notification(what: int) -> void:
	if what == NOTIFICATION_PREDELETE and _rd != null and _sh.is_valid():
		_rd.free_rid(_sh)


func _render_callback(_type: int, data: RenderData) -> void:
	if _rd == null or not _pl.is_valid():
		return
	var b: RenderSceneBuffersRD = data.get_render_scene_buffers()
	if b == null:
		return
	var z: Vector2i = b.get_internal_size()
	if z.x == 0 or z.y == 0:
		return
	var pc: PackedByteArray = PackedByteArray()
	pc.resize(16)
	pc.encode_s32(0, z.x)
	pc.encode_s32(4, z.y)
	pc.encode_float(8, 6.0)
	pc.encode_float(12, 7.0)
	for v: int in b.get_view_count():
		var u: RDUniform = RDUniform.new()
		u.uniform_type = RenderingDevice.UNIFORM_TYPE_IMAGE
		u.binding = 0
		u.add_id(b.get_color_layer(v))
		var us: RID = UniformSetCacheRD.get_cache(_sh, 0, [u])
		var cl: int = _rd.compute_list_begin()
		_rd.compute_list_bind_compute_pipeline(cl, _pl)
		_rd.compute_list_bind_uniform_set(cl, us, 0)
		_rd.compute_list_set_push_constant(cl, pc, pc.size())
		_rd.compute_list_dispatch(cl, (z.x + 7) / 8, (z.y + 7) / 8, 1)
		_rd.compute_list_end()
