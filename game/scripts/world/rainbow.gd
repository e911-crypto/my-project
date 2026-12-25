class_name Rainbow
extends MeshInstance3D
## Радуга после дождя: видна, пока солнце светит ниже 42°, а перед наблюдателем ещё висят капли уходящей пелены. Гаснет сама — вместе с ними.

const DIST: float = 1500.0
var drops: float = 0.0               ## капли в воздухе напротив солнца 0…1: уходят с пеленой, постоянная 9 мин (ОЦЕНКА)
var _m: ShaderMaterial

func _ready() -> void:
	name = "Rainbow"
	top_level = true
	var s: SphereMesh = SphereMesh.new()
	s.radius = DIST
	s.height = DIST * 2.0
	s.radial_segments = 64
	s.rings = 32
	mesh = s
	_m = ShaderMaterial.new()
	_m.shader = load("res://shaders/rainbow.gdshader")
	_m.render_priority = -20
	material_override = _m
	cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	extra_cull_margin = 4000.0
	visible = false

func step(dts: float, sun_dir: Vector3, sun: DirectionalLight3D) -> void:
	var f: WeatherFront = WeatherFront.me
	if f.rain > 0.1:
		drops += (clampf(f.rain / 2.5, 0.0, 1.0) - drops) * (1.0 - exp(-dts / 90.0))
	else:
		drops *= exp(-dts / 540.0)
	var alt: float = rad_to_deg(asin(clampf(sun_dir.y, -1.0, 1.0)))
	var lit: float = smoothstep(0.25, 1.6, sun.light_energy) * smoothstep(-0.5, 3.0, alt) * (1.0 - smoothstep(36.0, 42.0, alt))
	var p: float = drops * lit
	visible = p > 0.01
	if not visible:
		return
	var cam: Camera3D = get_viewport().get_camera_3d()
	if cam != null:
		global_position = cam.global_position
	_m.set_shader_parameter("anti", -sun_dir)
	_m.set_shader_parameter("power", p * 0.20 * sun.light_energy)
	_m.set_shader_parameter("sun_c", Vector3(sun.light_color.r, sun.light_color.g, sun.light_color.b))
