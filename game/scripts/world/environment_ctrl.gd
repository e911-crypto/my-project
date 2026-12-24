class_name EnvironmentCtrl
extends Node3D
## Небо, солнце, смена дня и ночи (северные широты: короткий зимний день), погода, туман,
## постобработка (SSAO, SSIL, свечение, тональная компрессия), снежный покров.

const WEATHER_NAMES := {"clear": "Ясно", "cloudy": "Облачно", "rain": "Дождь", "snow": "Снег", "blizzard": "Метель", "fog": "Туман", "storm": "Гроза"}
var weather := "clear"
var weather_timer := 900.0
var temp := -18.0
var snow_cover := 0.45
var wind := Vector3(0.8, 0, 0.3)
var daylight := 1.0
var sun: DirectionalLight3D
var env: Environment
var sky_mat: ShaderMaterial          # небо с облаками (shaders/sky.gdshader)
var _snow_applied := -1.0
## Цвет степи по дню года (Центральная Азия): март — бурая после снега, апрель–май — зелень, июнь — желтеет, июль–август —
## выгоревшая солома, сентябрь–октябрь — рыже-золотистая, ноябрь–февраль — сухая бурая под снегом
const VEG := [[0, Color(0.5, 0.44, 0.33), 0.25], [70, Color(0.48, 0.43, 0.32), 0.3], [100, Color(0.34, 0.45, 0.2), 0.7], [140, Color(0.38, 0.5, 0.2), 0.8],
	[170, Color(0.56, 0.54, 0.3), 0.65], [210, Color(0.68, 0.6, 0.38), 0.6], [250, Color(0.66, 0.52, 0.32), 0.6], [290, Color(0.6, 0.45, 0.3), 0.55],
	[320, Color(0.52, 0.44, 0.33), 0.35], [366, Color(0.5, 0.44, 0.33), 0.25]]
func _veg(doy: float) -> void:
	var M = G.world.terrain.material if G.world != null and G.world.terrain != null else null
	if M == null: return
	for i in VEG.size() - 1:
		if doy <= float(VEG[i + 1][0]):
			var t := (doy - float(VEG[i][0])) / (float(VEG[i + 1][0]) - float(VEG[i][0]))
			M.set_shader_parameter("veg_color", (VEG[i][1] as Color).lerp(VEG[i + 1][1], t))
			M.set_shader_parameter("veg_k", lerpf(float(VEG[i][2]), float(VEG[i + 1][2]), t))
			return
## Снежный покров при старте игры — по месяцу (декабрь — 0,45, середина зимы больше, весной остатки, летом нет)
static func snow_for_month(m: int) -> float:
	return [0.6, 0.55, 0.2, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.15, 0.45][clampi(m, 0, 11)]

func _ready() -> void:
	env = Environment.new()
	sky_mat = ShaderMaterial.new(); sky_mat.shader = preload("res://shaders/sky.gdshader")
	var sky := Sky.new(); sky.sky_material = sky_mat
	sky.process_mode = Sky.PROCESS_MODE_INCREMENTAL; sky.radiance_size = Sky.RADIANCE_SIZE_128   # отражения неба обновляются постепенно
	env.background_mode = Environment.BG_SKY; env.sky = sky
	env.ambient_light_source = Environment.AMBIENT_SOURCE_SKY; env.ambient_light_sky_contribution = 1.0   # тени освещает небо — синеватые
	# тональная кривая AgX: мягкий переход в светах без «выжженных» пятен, естественные цвета (как у плёнки и современных игр)
	env.tonemap_mode = Environment.TONE_MAPPER_AGX; env.tonemap_exposure = 0.72; env.tonemap_white = 16.0
	env.ssao_enabled = true; env.ssao_radius = 2.0; env.ssao_intensity = 2.6; env.ssao_power = 1.5; env.ssao_light_affect = 0.12; env.ssao_detail = 0.8
	env.ssil_enabled = true; env.ssil_radius = 8.0; env.ssil_intensity = 0.6
	env.glow_enabled = true; env.glow_intensity = 0.4; env.glow_bloom = 0.02; env.glow_hdr_threshold = 1.2
	env.fog_enabled = true; env.fog_light_color = Color(0.75, 0.8, 0.88); env.fog_density = 0.00045; env.fog_aerial_perspective = 0.6; env.fog_sky_affect = 0.25
	env.volumetric_fog_enabled = false
	# экранные отражения на глянце (лак кузовов, мокрый и обледенелый асфальт, полированный металл)
	env.ssr_enabled = true; env.ssr_max_steps = 96; env.ssr_fade_in = 0.12; env.ssr_fade_out = 2.5; env.ssr_depth_tolerance = 0.25
	env.adjustment_enabled = true; env.adjustment_saturation = 1.06   # AgX сам по себе блёклый: к нему положена кривая контраста (ставит _expose, ночью её нет)
	var we := WorldEnvironment.new(); we.environment = env; add_child(we)
	sun = DirectionalLight3D.new(); sun.shadow_enabled = true
	sun.directional_shadow_mode = DirectionalLight3D.SHADOW_PARALLEL_4_SPLITS
	sun.directional_shadow_max_distance = 900.0; sun.directional_shadow_split_1 = 0.05; sun.directional_shadow_split_2 = 0.15; sun.directional_shadow_split_3 = 0.4
	sun.shadow_blur = 1.0; sun.light_angular_distance = 0.0   # расчёт полутени по диаметру Солнца (0,53° и 0,25°) давал рябь и точки на краске самосвала; край тени смягчает фильтр (24.12.2026)
	add_child(sun); NightLight.full(self); WeatherFront.full(self)
	WeatherFront.me.aim("clear", true)
	get_tree().create_timer(1.5, false).timeout.connect(_probes)
	G.hour_passed.connect(func(_d): _refresh_probes())

## Зонды отражений над площадками со стоянками техники: в кузовах, стёклах, хроме отражаются здания, соседние машины и небо.
## Снимаются один раз и обновляются раз в игровой час (смена освещения суток), без нагрузки в каждом кадре.
var probes: Array = []
func _probes() -> void:
	var T = G.world.terrain
	for P in Layout.PAVED:
		var c := Vector3((P[0] + P[2]) * 0.5, 0.0, (P[1] + P[3]) * 0.5)
		var rp := ReflectionProbe.new(); rp.update_mode = ReflectionProbe.UPDATE_ONCE
		rp.size = Vector3(P[2] - P[0] + 24.0, 40.0, P[3] - P[1] + 24.0); rp.max_distance = 600.0
		rp.position = Vector3(c.x, T.height_at(c.x, c.z) + 2.2, c.z); rp.origin_offset = Vector3.ZERO
		rp.intensity = 1.0; rp.blend_distance = 6.0; rp.enable_shadows = true
		rp.ambient_mode = ReflectionProbe.AMBIENT_DISABLED
		G.world.add_child(rp); probes.append(rp)
func _refresh_probes() -> void:
	for rp: ReflectionProbe in probes: rp.max_distance = 600.0 + randf() * 0.01     # изменение параметра — повторная съёмка зонда

## Новая цель погоды; сама погода приходит постепенно (WeatherFront). at_once — сразу (съёмка, проверки)
func set_weather(w: String, at_once := false) -> void:
	weather_timer = 2400.0 + randf() * 7200.0; WeatherFront.me.aim(w, at_once); if at_once: weather = WeatherFront.me.observed(); wind = _mean()
func title() -> String: var q := WeatherFront.me.title(); return q if q != "" else str(WEATHER_NAMES[weather])
func _mean() -> Vector3: var F := WeatherFront.me; return Vector3(cos(F.ang), 0.0, sin(F.ang)) * float(F.v[8])

func pick_weather() -> String:
	var s := G.season(); var r := randf()
	if s == "winter": return "clear" if r < 0.35 else "cloudy" if r < 0.65 else "snow" if r < 0.85 else "blizzard" if r < 0.94 else "fog"
	if s == "summer": return "clear" if r < 0.55 else "cloudy" if r < 0.8 else "rain" if r < 0.90 else "storm" if r < 0.97 else "fog"
	return "clear" if r < 0.35 else "cloudy" if r < 0.6 else "rain" if r < 0.85 else "snow" if r < 0.92 else "fog"

var _wt := 0.0
var wind_now := Vector3.ZERO   # ветер с порывами в этот момент (флаги, ткань, волосы)
var anim_t := 0.0
var _veg_day := -1
## Сырость грунта: дождь мочит быстро (≈ 10 мин), сохнет медленно (часы); весной оттепель (талый снег) — слякоть,
## осенью сыро, летом сухо, в мороз вода — лёд. Отладка: --wet=0..1 — сырость для снимков (не меняется).
var ground_wet := 0.0
var wet_fixed := -1.0
func _wet_update(sim_dt: float, cloudy: float) -> void:
	var s := G.season()
	var target: float = {"spring": 0.35, "summer": 0.03, "autumn": 0.3, "winter": 0.0}[s]
	if WeatherFront.me.rain > 0.05: target = 1.0
	elif weather == "fog": target = maxf(target, 0.45)
	elif weather == "cloudy": target = maxf(target, target + 0.1)
	if temp > 0.5 and snow_cover > 0.03: target = maxf(target, 0.8)                  # оттепель: тает снег — слякоть
	var rate := (0.0018 if weather != "rain" else 0.0006 + 0.0006 * WeatherFront.me.rain) if target > ground_wet else 0.00012 * (1.0 + maxf(temp, 0.0) * 0.08) * (1.0 - cloudy * 0.6)
	ground_wet = move_toward(ground_wet, target, rate * sim_dt)
	if wet_fixed >= 0.0: ground_wet = wet_fixed
	RenderingServer.global_shader_parameter_set("ground_wet", ground_wet)
	RenderingServer.global_shader_parameter_set("ground_rain", clampf(WeatherFront.me.rain / 6.0, 0.0, 1.0))
	RenderingServer.global_shader_parameter_set("ground_freeze", clampf((0.5 - temp) / 2.0, 0.0, 1.0))
	RenderingServer.global_shader_parameter_set("ground_snow", snow_cover)
	if G.world != null and G.world.fx != null: G.world.fx.wet = ground_wet * (1.0 if temp > 0.0 else 0.4)   # мокрый грунт не пылит
func _process(dt: float) -> void:
	if G.fixed_dt > 0.0: dt = G.fixed_dt
	anim_t += dt; RenderingServer.global_shader_parameter_set("anim_time", anim_t)
	_wt += dt      # ветер для ткани и волос: направление погоды, порывы (медленная огибающая) — общий параметр шейдеров
	wind_now = WeatherFront.me.now; wind = _mean()
	RenderingServer.global_shader_parameter_set("wind_vec", wind_now)
	var sim_dt := 0.0 if G.paused else dt * Engine.time_scale
	weather_timer -= sim_dt
	if weather_timer <= 0.0: set_weather(pick_weather())
	var d := G.date(); var h := G.hour_f()
	var base_t: float = [-22, -20, -10, 0, 9, 17, 20, 17, 9, 0, -10, -18][d.month]
	temp = base_t + sin((h - 9.0) / 24.0 * TAU) * 6.5 * (1.0 - 0.65 * WeatherFront.me.cloudy()) - 2.5 * smoothstep(0.0, 6.0, WeatherFront.me.rain)      # под облаками суточный ход меньше, ливень холодит
	# положение Солнца для широты ~45° с.ш.: склонение по дню года, часовой угол по местному времени
	var doy := float([0, 31, 59, 90, 120, 151, 181, 212, 243, 273, 304, 334][d.month] + d.day)
	if int(doy) != _veg_day: _veg_day = int(doy); _veg(doy)
	var decl := deg_to_rad(-23.44) * cos(TAU / 365.0 * (doy + 10.0))
	var lat := deg_to_rad(45.0)
	var ha := deg_to_rad((h - 12.5) * 15.0)
	var alt := asin(sin(lat) * sin(decl) + cos(lat) * cos(decl) * cos(ha))
	var az := atan2(-sin(ha), tan(decl) * cos(lat) - sin(lat) * cos(ha))  # от севера по часовой
	var sun_dir := Vector3(sin(az) * cos(alt), sin(alt), -cos(az) * cos(alt)).normalized()
	daylight = smoothstep(-0.12, 0.18, sun_dir.y)
	var F := WeatherFront.me; F.step(dt, sim_dt, sun_dir); weather = F.observed(); var cloudy: float = F.cloudy()
	sun.look_at_from_position(sun_dir * 100.0, Vector3.ZERO, Vector3.UP)
	NightLight.me.place(NightLight.jd(d, h), doy, ha); NightLight.me.step(dt, sun_dir.y, cloudy, get_viewport().get_camera_3d())
	var hz := F.light(sky_mat, sun, sun_dir, dt); var hor_c := Color(hz.x, hz.y, hz.z).linear_to_srgb()      # свет Солнца и неба — из расчёта атмосферы
	env.ambient_light_color = Color.BLACK; env.ambient_light_sky_contribution = lerpf(0.72, 1.0, smoothstep(0.2, 0.8, cloudy))      # в ясный день тени плотнее: плёнка и глаз видят их темнее, чем даёт рассеянный свет без препятствий
	env.fog_sky_affect = 0.0; _expose(dt, F.lum)
	_wet_update(sim_dt, cloudy)   # в пасмурную погоду свет рассеянный — небо светлее, солнце слабее
	env.fog_light_color = hor_c
	env.fog_density = 0.00011 + F.rain * 0.00004 + F.fog
	if G.world != null and G.world.terrain != null and G.world.terrain.maps != null: G.world.terrain.maps.air(hor_c, env.fog_density, sun.light_energy / 3.6 * clampf(sun_dir.y * 1.6, 0.0, 1.0))      # дымка у горизонта и отражённый от земли свет
	# снежный покров
	if SnowField.get_me() != null: SnowField.me.step(self, sim_dt / 3600.0)      # толщина, сугробы, гололедица — SnowField
	if absf(snow_cover - _snow_applied) > 0.02:
		_snow_applied = snow_cover
		if G.world and G.world.terrain: G.world.terrain.set_snow(snow_cover)
	# осадки следуют за камерой
	var cam := get_viewport().get_camera_3d()
	Precip.step(self, cam, dt)

## Экспозиция по освещённости, как у фотоаппарата и глаза: в ясный полдень 0,45, под сплошной облачностью около 1. Под крышей (луч вверх до 15 м) свет измеряется по помещению.
var _roof := 0.0; var _roof_t := 0.0; var _ex := 0.0
func _expose(dt: float, lum: float) -> void:
	_roof_t -= dt; var cam := get_viewport().get_camera_3d()
	if _roof_t <= 0.0 and cam != null and cam.is_inside_tree():
		_roof_t = 0.4; var q := PhysicsRayQueryParameters3D.create(cam.global_position, cam.global_position + Vector3(0, 15, 0)); _roof = 0.0 if cam.get_world_3d().direct_space_state.intersect_ray(q).is_empty() else 1.0
	var l := maxf(lum * lerpf(1.0, 0.3, _roof), 0.02); var to := clampf(0.72 * pow(l, -0.42 if l > 1.0 else -0.58), 0.42, lerpf(1.55, 1.05, smoothstep(5.0, 60.0, NightLight.pre_sky)))
	_ex = to if _ex <= 0.0 else lerpf(_ex, to, 1.0 - exp(-dt / 1.2)); env.tonemap_exposure = _ex; env.adjustment_contrast = lerpf(1.20, 1.0, NightLight.me.scot)
