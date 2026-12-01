class_name Effects
extends Node3D
## Частицы: пыль (разгрузка, погрузка, колёса на сухой дороге), выхлоп, искры сварки, пар.
## Пул на GPU — одна отрисовка на тип эффекта, без нагрузки на процессор.

var dust_p: GPUParticles3D
var smoke_p: GPUParticles3D
var spark_p: GPUParticles3D
var wet := 0.0

func _ready() -> void:
	dust_p = _make(6000, 7.0, Color(0.72, 0.63, 0.52, 0.5), 3.5, 2.5, -0.15)
	smoke_p = _make(3000, 3.0, Color(0.25, 0.25, 0.27, 0.35), 0.9, 3.0, -0.4)
	spark_p = _make(800, 0.4, Color(3.0, 2.2, 1.0, 1.0), 0.12, 0.0, 9.8, true)

func _make(amount: int, life: float, col: Color, size: float, grow: float, grav: float, unshaded := false) -> GPUParticles3D:
	var p := GPUParticles3D.new(); p.amount = amount; p.lifetime = life; p.emitting = true; p.one_shot = false
	p.explosiveness = 0.0; p.visibility_aabb = AABB(Vector3(-2000, -300, -2000), Vector3(4000, 900, 4000))
	p.local_coords = false
	var pm := ParticleProcessMaterial.new()
	pm.gravity = Vector3(0, -grav, 0); pm.damping_min = 0.5; pm.damping_max = 1.0
	var curve := Curve.new(); curve.add_point(Vector2(0, 0.4)); curve.add_point(Vector2(1, 1.0 + grow * 0.5))
	var ct := CurveTexture.new(); ct.curve = curve; pm.scale_curve = ct
	var grad := Gradient.new(); grad.set_color(0, Color(col.r, col.g, col.b, col.a)); grad.set_color(1, Color(col.r, col.g, col.b, 0.0))
	var gt := GradientTexture1D.new(); gt.gradient = grad; pm.color_ramp = gt
	pm.emission_shape = ParticleProcessMaterial.EMISSION_SHAPE_POINT
	p.process_material = pm; p.amount_ratio = 1.0
	var q := QuadMesh.new(); q.size = Vector2(size, size)
	var m := StandardMaterial3D.new(); m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA; m.billboard_mode = BaseMaterial3D.BILLBOARD_PARTICLES
	m.vertex_color_use_as_albedo = true; m.albedo_texture = _soft_tex(); m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED if unshaded else BaseMaterial3D.SHADING_MODE_PER_PIXEL
	m.depth_draw_mode = BaseMaterial3D.DEPTH_DRAW_DISABLED
	q.material = m; p.draw_pass_1 = q
	p.emitting = false
	add_child(p)
	return p

static var _soft: Texture2D
static func _soft_tex() -> Texture2D:
	if _soft: return _soft
	var g := Gradient.new(); g.set_color(0, Color(1, 1, 1, 1)); g.set_color(1, Color(1, 1, 1, 0))
	var t := GradientTexture2D.new(); t.gradient = g; t.fill = GradientTexture2D.FILL_RADIAL; t.fill_from = Vector2(0.5, 0.5); t.fill_to = Vector2(1.0, 0.5); t.width = 64; t.height = 64
	_soft = t; return t

const FLAGS := GPUParticles3D.EMIT_FLAG_POSITION | GPUParticles3D.EMIT_FLAG_VELOCITY

func dust(p: Vector3, count := 10, spread := 1.0) -> void:
	if not RenderingServer.render_loop_enabled: return   # кадры не рисуются (быстрый отладочный прогон) — частицы копились бы в памяти
	count = int(ceil(count * (1.0 - wet * 0.8)))
	for i in count:
		var o := Vector3(randf_range(-2, 2), randf() * 1.5, randf_range(-2, 2)) * spread
		dust_p.emit_particle(Transform3D(Basis(), p + o), Vector3(randf_range(-1, 1) * spread, 0.6 + randf() * 1.2, randf_range(-1, 1) * spread), Color.WHITE, Color.WHITE, FLAGS)

func exhaust(p: Vector3, density := 1.0, col := Color(0.25, 0.25, 0.27)) -> void:
	if not RenderingServer.render_loop_enabled: return   # кадры не рисуются (быстрый отладочный прогон) — частицы копились бы в памяти
	smoke_p.emit_particle(Transform3D(Basis(), p), Vector3(randf_range(-0.2, 0.2), 1.8, randf_range(-0.2, 0.2)), Color(col.r, col.g, col.b, density), Color.WHITE, FLAGS | GPUParticles3D.EMIT_FLAG_COLOR)

func spark(p: Vector3) -> void:
	if not RenderingServer.render_loop_enabled: return   # кадры не рисуются (быстрый отладочный прогон) — частицы копились бы в памяти
	for i in 3: spark_p.emit_particle(Transform3D(Basis(), p), Vector3(randf_range(-3, 3), randf() * 3.0, randf_range(-3, 3)), Color.WHITE, Color.WHITE, FLAGS)
