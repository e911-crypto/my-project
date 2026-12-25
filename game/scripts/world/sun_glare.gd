class_name SunGlare
extends RefCounted
## Солнце в объективе: ореол от рассеяния в стёклах, звезда дифракции на лепестках диафрагмы, цепочка бликов от просветлённых поверхностей,
## лучи сквозь пыль и туман, пылинки на передней линзе. Рисует shaders/sun_glare.gdshaderinc в проходе CameraLook; здесь — где Солнце и насколько оно открыто.
## Дома и рельеф закрывают его лучами физики (9 точек диска), листву, сетку и провода — сама картинка: шейдер смотрит яркость в точке Солнца.

const DISC: float = 0.0047          ## угловой радиус диска, рад
const P9: Array = [Vector2.ZERO, Vector2(0.9, 0), Vector2(-0.9, 0), Vector2(0, 0.9), Vector2(0, -0.9), Vector2(0.6, 0.6), Vector2(-0.6, 0.6), Vector2(0.6, -0.6), Vector2(-0.6, -0.6)]

static var open: float = 0.0         ## доля открытого диска в кадре, сглаженная: по ней же прикрывается диафрагма
static var _last: int = -1

static func step(m: ShaderMaterial, cam: Camera3D, dt: float) -> void:
	var on: float = 0.0
	var env: EnvironmentCtrl = G.world.env_ctrl if G.world != null else null
	if cam != null and env != null and env.sun != null:
		var d: Vector3 = env.sun.global_basis.z.normalized()
		var f: float = -cam.global_basis.z.dot(d)
		if f > 0.05 and d.y > -0.03 and env.sun.light_energy > 0.01 and not RoomSet.at(cam.global_position) != null:
			var vs: Vector2 = cam.get_viewport().get_visible_rect().size
			var uv: Vector2 = cam.unproject_position(cam.global_position + d * 1000.0) / vs
			var edge: float = maxf(absf(uv.x - 0.5), absf(uv.y - 0.5))
			if edge < 0.80:
				on = clampf(env.sun.light_energy / 3.6, 0.0, 1.3) * (1.0 - smoothstep(0.55, 0.80, edge)) * _clear(cam, d)
				var haze: float = clampf(env.env.fog_density * 260.0 + WeatherFront.me.fog * 30.0, 0.0, 1.0)
				m.set_shader_parameter("sun_uv", uv)
				m.set_shader_parameter("sun_in", 1.0 if edge < 0.49 else 0.0)
				m.set_shader_parameter("sun_fov", cam.fov)
				m.set_shader_parameter("sun_haze", haze)
				var c: Color = env.sun.light_color.srgb_to_linear()
				var top: float = maxf(c.r, maxf(c.g, maxf(c.b, 0.001)))
				m.set_shader_parameter("sun_c", Vector3(c.r, c.g, c.b) / top)
	open = on if dt <= 0.0 or G.world.args.has("seasons") else lerpf(open, on, 1.0 - exp(-dt / 0.06))
	m.set_shader_parameter("sun_on", open)

static func _clear(cam: Camera3D, d: Vector3) -> float:
	var sp: PhysicsDirectSpaceState3D = cam.get_world_3d().direct_space_state
	if sp == null:
		return 1.0
	var u: Vector3 = d.cross(Vector3.UP).normalized()
	var v: Vector3 = u.cross(d)
	var n: float = 0.0
	for p: Vector2 in P9:
		var t: Vector3 = (d + (u * p.x + v * p.y) * DISC).normalized()
		var q: PhysicsRayQueryParameters3D = PhysicsRayQueryParameters3D.create(cam.global_position + t * 0.6, cam.global_position + t * 1800.0)
		if sp.intersect_ray(q).is_empty():
			n += 1.0
	return n / float(P9.size())
