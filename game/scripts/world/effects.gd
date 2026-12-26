class_name Effects
extends Node3D
## Частицы: пыль (разгрузка, погрузка, колёса на сухой дороге), выхлоп, искры сварки, пар.
## Пул на GPU — одна отрисовка на тип эффекта, без нагрузки на процессор.

var smoke_p: GPUParticles3D
var spark_p: GPUParticles3D
var wet := 0.0

func _ready() -> void:
	smoke_p = _make(3000, 3.0, Color(0.25, 0.25, 0.27, 0.35), 0.9, 3.0, -0.4)
	spark_p = _make(800, 0.4, Color(3.0, 2.2, 1.0, 1.0), 0.12, 0.0, 9.8, true)

func _make(amount: int, life: float, col: Color, size: float, grow: float, grav: float, unshaded := false) -> GPUParticles3D:
	var p := GPUParticles3D.new(); p.amount = amount; p.lifetime = life; p.emitting = true; p.one_shot = false
	p.explosiveness = 0.0; p.visibility_aabb = AABB(Vector3(-2000, -300, -2000), Vector3(4000, 900, 4000))
	p.local_coords = false
	var pm := ParticleProcessMaterial.new()
	pm.gravity = Vector3(0, -grav, 0); pm.damping_min = 0.15 if grow > 2.0 else 0.5; pm.damping_max = 0.35 if grow > 2.0 else 1.0   # пыль долго дрейфует с ветром
	pm.angle_min = -180.0; pm.angle_max = 180.0                     # клубы повёрнуты по-разному — без одинаковых «шаров»
	var curve := Curve.new(); curve.add_point(Vector2(0, 0.4)); curve.add_point(Vector2(1, 1.0 + grow * 0.5))
	var ct := CurveTexture.new(); ct.curve = curve; pm.scale_curve = ct
	var grad := Gradient.new(); grad.set_color(0, Color(col.r, col.g, col.b, col.a)); grad.set_color(1, Color(col.r, col.g, col.b, 0.0))
	var gt := GradientTexture1D.new(); gt.gradient = grad; pm.color_ramp = gt
	pm.emission_shape = ParticleProcessMaterial.EMISSION_SHAPE_POINT
	p.process_material = pm; p.amount_ratio = 1.0
	var q := QuadMesh.new(); q.size = Vector2(size, size)
	var m := StandardMaterial3D.new(); m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA; m.billboard_mode = BaseMaterial3D.BILLBOARD_PARTICLES
	m.vertex_color_use_as_albedo = true; m.albedo_texture = _puff_tex() if grow > 2.0 else _soft_tex(); m.proximity_fade_enabled = grow > 2.0; m.proximity_fade_distance = 2.5; m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED if unshaded else BaseMaterial3D.SHADING_MODE_PER_PIXEL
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

## Клуб пыли: неровный край и рыхлая структура (шум в круглой маске) вместо гладкого шара
static var _puff: Texture2D
static func _puff_tex() -> Texture2D:
	if _puff: return _puff
	var nz := FastNoiseLite.new(); nz.frequency = 0.045; nz.fractal_octaves = 4; nz.seed = 3
	var img := Image.create(128, 128, false, Image.FORMAT_RGBA8)
	for y in 128:
		for x in 128:
			var d := Vector2(x - 63.5, y - 63.5).length() / 63.5
			var nv := nz.get_noise_2d(x, y) * 0.5 + 0.5
			var a := clampf((1.0 - d) * 1.6 - 0.25 + (nv - 0.5) * 1.1, 0.0, 1.0)
			img.set_pixel(x, y, Color(0.9 + nv * 0.1, 0.9 + nv * 0.1, 0.9 + nv * 0.1, a * a))
	img.generate_mipmaps()
	_puff = ImageTexture.create_from_image(img); return _puff

## Грязь и пыль на технике (слой поверх материалов модели): k — загрязнённость, высота зоны налипшей грязи — по габаритам
const DIRT_SH := preload("res://shaders/vehicle_dirt.gdshader")
static var _dirt_mat: ShaderMaterial
const DIRT_K := {"haul": 0.1, "excavator": 1.15, "dozer": 1.35, "loader": 1.15, "grader": 1.05, "drill": 0.95, "ural_prm": 0.75, "uaz": 0.65,
	"hilux": 0.52, "l200": 0.31, "patriot": 0.31, "paz": 0.50, "kamaz_bus": 0.45}
static func apply_dirt(root: Node3D, kind: String) -> void:
	if root.has_node("Soiling"): return                      # у нового самосвала загрязнение — в самом материале (Soiling)
	if _dirt_mat == null: _dirt_mat = ShaderMaterial.new(); _dirt_mat.shader = DIRT_SH
	var k: float = DIRT_K.get(kind, 0.5); MachineDirt.attach.call_deferred(root, kind, k)
	var dims: Vector3 = root.get("dims") if root.get("dims") != null else Vector3(3, 3, 8)
	if Weathering.AGE.has(kind): Weathering.apply(root, kind, k, clampf(dims.y * 0.62, 1.0, 3.2)); return      # износ и пыль — в самом материале, одним проходом
	var tail: float = _tail(root)
	for mi: MeshInstance3D in root.find_children("*", "MeshInstance3D", true, false):
		if mi.name == "BladePrism" or mi.has_meta("decal") or (mi.material_override is BaseMaterial3D and (mi.material_override as BaseMaterial3D).cull_mode == BaseMaterial3D.CULL_FRONT): continue      # тёмная изнанка кузова: второй слой грязи спорил бы с первым; надпись с прозрачным фоном: плёнка грязи ложилась бы видимым прямоугольником
		mi.material_overlay = _dirt_mat
		# в салоне — лёгкая пыль, а не дорожная грязь; у HD785 высота зоны — до низа кузова (≈ 3 м)
		var wall: float = float(mi.get_meta("dirt_wall", 1.0))      # стенка между салоном и улицей: снаружи грязь, внутри чисто
		if mi.layers & CabinLight.LAYER and wall < 1.5 and not ("glass" in String(mi.name)) and CabWear.dress(mi, root, kind):
			continue
		var ks: float = k * (0.07 if mi.layers & CabinLight.LAYER and wall < 1.5 else 1.0)      # салон протирают: на чёрном пластике и 5 % охристой пыли видны как бурый налёт (замер 26.12.2026)
		if "glass" in String(mi.name):
			ks *= 0.35      # лобовое стекло протирают дворники, своя пыль — в материале стекла
		elif String(mi.name).begins_with("wiper"):
			ks *= 0.22      # рычаги и щётки обтирает сама работа и вода: с полным слоем пыли они были бурыми, как ржавые (кадр 170)
		elif String(mi.name).begins_with("head_") or String(mi.name).begins_with("tail_") or String(mi.name).begins_with("fog_"):
			ks *= 0.45      # фары и фонари водитель протирает перед выездом
		var up: Transform3D = root.global_transform.affine_inverse() * mi.global_transform      # место детали в осях машины
		if up.basis.z.z > 0.9:      # завихрение за кузовом пылит только хвост: дробная часть — от хвоста до начала осей детали, 1/20 м (у колёс, зеркал в дверях и дворников — 0)
			wall = floorf(wall) + clampf((up.origin.z - tail) / 20.0, 0.0, 0.95)
		mi.set_instance_shader_parameter("dirt_v", Vector4(ks, mi.global_position.y - root.global_position.y, clampf(dims.y * 0.62, 1.0, 3.2), wall))

## Крайняя задняя точка кузова в осях машины, м
static func _tail(root: Node3D) -> float:
	var z: float = 0.0
	var iv: Transform3D = root.global_transform.affine_inverse()
	for mi: MeshInstance3D in root.find_children("*", "MeshInstance3D", true, false):
		if mi.mesh != null and mi.visible:
			z = minf(z, ((iv * mi.global_transform) * mi.mesh.get_aabb()).position.z)
	return z

const FLAGS := GPUParticles3D.EMIT_FLAG_POSITION | GPUParticles3D.EMIT_FLAG_VELOCITY

func dust(p: Vector3, count := 10, spread := 1.0) -> void:
	if not RenderingServer.render_loop_enabled: return   # кадры не рисуются (быстрый отладочный прогон) — частицы копились бы в памяти
	count = int(ceil(count * (1.0 - wet * 0.8))); var D := DustClouds.get_me()                # пыль — DustClouds: масса, ветер, рельеф, оседание (24.12.2026)
	for i in count:
		var o := Vector3(randf_range(-2, 2), randf() * 1.5, randf_range(-2, 2)) * spread
		D.puff(p + o, 8.0 * spread * spread, 1.1 * spread, Vector3(randf_range(-1, 1) * spread, 0.6 + randf() * 1.2, randf_range(-1, 1) * spread))

## Шлейфы пыли за техникой на сухом грунте и колеи на карте следов (раз в 0,1 / 0,25 с игрового времени)
var _trail_t := 0.0
var _rut_t := 0.0
var _rut_prev := {}
func _process(dt: float) -> void:
	if G.world == null or not G.world.get("world_ready"): return
	DustClouds.get_me()
	_trail_t += dt; _rut_t += dt
	var do_dust := _trail_t >= 0.1 and RenderingServer.render_loop_enabled
	var do_rut := _rut_t >= 0.25
	if not do_dust and not do_rut: return
	if do_dust: _trail_t = 0.0
	if do_rut: _rut_t = 0.0
	var envc = G.world.env_ctrl
	var wind: Vector3 = envc.wind_now if envc != null else Vector3.ZERO
	var dry: float = (1.0 - wet) * (1.0 - 0.55 * clampf(envc.snow_cover if envc != null else 0.0, 0.0, 1.0))   # мёрзлый снежный накат пылит меньше
	var T = G.world.terrain
	for v in G.world.vehicles:
		if not is_instance_valid(v) or not (v is Node3D): continue
		var n3 := v as Node3D
		var sp: float = absf(float(v.speed())) if v.has_method("speed") else 0.0
		var dims: Vector3 = v.get("dims") if v.get("dims") != null else Vector3(3, 3, 8)
		var f: Vector3 = n3.global_transform.basis.z; f.y = 0.0; f = f.normalized() if f.length() > 0.01 else Vector3.FORWARD
		var rt := Vector3(f.z, 0.0, -f.x)
		var back := n3.global_position - f * dims.z * 0.36
		if do_rut and T != null:
			var pos := n3.global_position
			var prev = _rut_prev.get(v)
			_rut_prev[v] = pos
			if prev == null or (prev as Vector3).distance_to(pos) < 0.4 or (prev as Vector3).distance_to(pos) > 20.0: continue
			var tw := dims.x * (0.2 if v.get("kind") == "dozer" else 0.16)            # ширина колеи: шина / гусеница
			for sd: float in [-1.0, 1.0]:
				var o: Vector3 = rt * (dims.x * 0.38 * sd)
				T.track_line((prev as Vector3) + o, pos + o, tw)

func exhaust(p: Vector3, density := 1.0, col := Color(0.25, 0.25, 0.27)) -> void:
	if not RenderingServer.render_loop_enabled: return   # кадры не рисуются (быстрый отладочный прогон) — частицы копились бы в памяти
	smoke_p.emit_particle(Transform3D(Basis(), p), Vector3(randf_range(-0.2, 0.2), 1.8, randf_range(-0.2, 0.2)), Color(col.r, col.g, col.b, density), Color.WHITE, FLAGS | GPUParticles3D.EMIT_FLAG_COLOR)

func spark(p: Vector3) -> void:
	if not RenderingServer.render_loop_enabled: return   # кадры не рисуются (быстрый отладочный прогон) — частицы копились бы в памяти
	for i in 3: spark_p.emit_particle(Transform3D(Basis(), p), Vector3(randf_range(-3, 3), randf() * 3.0, randf_range(-3, 3)), Color.WHITE, Color.WHITE, FLAGS)
