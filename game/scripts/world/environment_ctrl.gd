class_name EnvironmentCtrl
extends Node3D
## Небо, солнце, смена дня и ночи (северные широты: короткий зимний день), погода, туман,
## постобработка (SSAO, SSIL, свечение, тональная компрессия), снежный покров.

const WEATHER_NAMES := {"clear": "Ясно", "cloudy": "Облачно", "rain": "Дождь", "snow": "Снег", "blizzard": "Метель", "fog": "Туман"}
var weather := "clear"
var weather_timer := 900.0
var temp := -18.0
var snow_cover := 0.45
var wind := Vector3(0.8, 0, 0.3)
var daylight := 1.0
var sun: DirectionalLight3D
var env: Environment
var sky_mat: ShaderMaterial          # небо с облаками (shaders/sky.gdshader)
var cloud_off := Vector2.ZERO
var precip: GPUParticles3D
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
	sky_mat.set_shader_parameter("horizon_color", Color(0.66, 0.72, 0.8)); sky_mat.set_shader_parameter("curve", 0.12)
	var sky := Sky.new(); sky.sky_material = sky_mat
	sky.process_mode = Sky.PROCESS_MODE_INCREMENTAL; sky.radiance_size = Sky.RADIANCE_SIZE_128   # отражения неба обновляются постепенно
	env.background_mode = Environment.BG_SKY; env.sky = sky
	env.ambient_light_source = Environment.AMBIENT_SOURCE_SKY; env.ambient_light_sky_contribution = 1.0   # тени освещает небо — синеватые
	# тональная кривая AgX: мягкий переход в светах без «выжженных» пятен, естественные цвета (как у плёнки и современных игр)
	env.tonemap_mode = Environment.TONE_MAPPER_AGX; env.tonemap_exposure = 0.72; env.tonemap_white = 16.0
	env.ssao_enabled = true; env.ssao_radius = 2.0; env.ssao_intensity = 1.8; env.ssao_power = 1.3
	env.ssil_enabled = true; env.ssil_radius = 8.0; env.ssil_intensity = 0.6
	env.glow_enabled = true; env.glow_intensity = 0.4; env.glow_bloom = 0.02; env.glow_hdr_threshold = 1.2
	env.fog_enabled = true; env.fog_light_color = Color(0.75, 0.8, 0.88); env.fog_density = 0.00045; env.fog_aerial_perspective = 0.6; env.fog_sky_affect = 0.25
	env.volumetric_fog_enabled = false
	# экранные отражения на глянце (лак кузовов, мокрый и обледенелый асфальт, полированный металл)
	env.ssr_enabled = true; env.ssr_max_steps = 96; env.ssr_fade_in = 0.12; env.ssr_fade_out = 2.5; env.ssr_depth_tolerance = 0.25
	env.adjustment_enabled = false   # без искусственной насыщенности и контраста — цвет даёт свет
	var we := WorldEnvironment.new(); we.environment = env; add_child(we)
	sun = DirectionalLight3D.new(); sun.shadow_enabled = true
	sun.directional_shadow_mode = DirectionalLight3D.SHADOW_PARALLEL_4_SPLITS
	sun.directional_shadow_max_distance = 900.0; sun.directional_shadow_split_1 = 0.05; sun.directional_shadow_split_2 = 0.15; sun.directional_shadow_split_3 = 0.4
	sun.shadow_blur = 1.0; sun.light_angular_distance = 0.0   # расчёт полутени по диаметру Солнца (0,53° и 0,25°) давал рябь и точки на краске самосвала; край тени смягчает фильтр (24.12.2026)
	add_child(sun)
	_make_precip()
	set_weather("clear")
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

func _make_precip() -> void:
	precip = GPUParticles3D.new(); precip.amount = 12000; precip.lifetime = 6.0; precip.visibility_aabb = AABB(Vector3(-100, -60, -100), Vector3(200, 120, 200))
	var pm := ParticleProcessMaterial.new(); pm.emission_shape = ParticleProcessMaterial.EMISSION_SHAPE_BOX; pm.emission_box_extents = Vector3(90, 1, 90)
	pm.direction = Vector3(0, -1, 0); pm.spread = 8.0; pm.initial_velocity_min = 3.0; pm.initial_velocity_max = 5.0; pm.gravity = Vector3(0.8, -1.5, 0.3)
	precip.process_material = pm
	var q := QuadMesh.new(); q.size = Vector2(0.12, 0.12)
	var m := StandardMaterial3D.new(); m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED; m.billboard_mode = BaseMaterial3D.BILLBOARD_ENABLED; m.albedo_color = Color(1, 1, 1, 0.85); m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	q.material = m; precip.draw_pass_1 = q; precip.emitting = false
	add_child(precip)

func set_weather(w: String) -> void:
	weather = w; weather_timer = 600.0 + randf() * 1800.0
	# сила ветра по погоде (м/с): от неё громкость ветра
	wind = Vector3(0.94, 0, 0.34) * float({"clear": 2.5, "cloudy": 4.0, "rain": 5.0, "snow": 6.0, "blizzard": 15.0, "fog": 1.0}[w])
	var snowy := w == "snow" or w == "blizzard"
	precip.emitting = snowy or w == "rain"
	var pm: ParticleProcessMaterial = precip.process_material
	if w == "rain": pm.initial_velocity_min = 18.0; pm.initial_velocity_max = 22.0; pm.gravity = Vector3(0.5, -9.0, 0.2)
	elif w == "blizzard": pm.initial_velocity_min = 4.0; pm.initial_velocity_max = 7.0; pm.gravity = Vector3(9.0, -2.0, 1.5)
	else: pm.initial_velocity_min = 2.0; pm.initial_velocity_max = 3.5; pm.gravity = Vector3(0.8, -1.2, 0.3)

func pick_weather() -> String:
	var s := G.season(); var r := randf()
	if s == "winter": return "clear" if r < 0.35 else "cloudy" if r < 0.65 else "snow" if r < 0.85 else "blizzard" if r < 0.94 else "fog"
	if s == "summer": return "clear" if r < 0.55 else "cloudy" if r < 0.8 else "rain" if r < 0.95 else "fog"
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
	if weather == "rain": target = 1.0
	elif weather == "fog": target = maxf(target, 0.45)
	elif weather == "cloudy": target = maxf(target, target + 0.1)
	if temp > 0.5 and snow_cover > 0.03: target = maxf(target, 0.8)                  # оттепель: тает снег — слякоть
	var rate := 0.0018 if target > ground_wet else 0.00012 * (1.0 + maxf(temp, 0.0) * 0.08) * (1.0 - cloudy * 0.6)
	ground_wet = move_toward(ground_wet, target, rate * sim_dt)
	if wet_fixed >= 0.0: ground_wet = wet_fixed
	RenderingServer.global_shader_parameter_set("ground_wet", ground_wet)
	RenderingServer.global_shader_parameter_set("ground_rain", 1.0 if weather == "rain" else 0.0)
	RenderingServer.global_shader_parameter_set("ground_freeze", clampf((0.5 - temp) / 2.0, 0.0, 1.0))
	RenderingServer.global_shader_parameter_set("ground_snow", snow_cover)
	if G.world != null and G.world.fx != null: G.world.fx.wet = ground_wet * (1.0 if temp > 0.0 else 0.4)   # мокрый грунт не пылит
func _process(dt: float) -> void:
	if G.fixed_dt > 0.0: dt = G.fixed_dt
	anim_t += dt; RenderingServer.global_shader_parameter_set("anim_time", anim_t)
	_wt += dt      # ветер для ткани и волос: направление погоды, порывы (медленная огибающая) — общий параметр шейдеров
	wind_now = wind * (0.75 + 0.4 * sin(_wt * 0.37) * sin(_wt * 0.13 + 1.3) + 0.15 * sin(_wt * 1.7))
	RenderingServer.global_shader_parameter_set("wind_vec", wind_now)
	var sim_dt := 0.0 if G.paused else dt * Engine.time_scale
	weather_timer -= sim_dt
	if weather_timer <= 0.0: set_weather(pick_weather())
	var d := G.date(); var h := G.hour_f()
	var base_t: float = [-22, -20, -10, 0, 9, 17, 20, 17, 9, 0, -10, -18][d.month]
	temp = base_t + sin((h - 9.0) / 24.0 * TAU) * 5.0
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
	var cloudy: float = {"clear": 0.0, "cloudy": 0.55, "rain": 0.8, "snow": 0.7, "blizzard": 0.95, "fog": 0.75}[weather]
	sun.look_at_from_position(sun_dir * 100.0, Vector3.ZERO, Vector3.UP)
	sun.light_energy = daylight * 3.2 * (1.0 - cloudy * 0.7) + 0.02   # ясный день: солнце в 5–8 раз ярче неба в тени
	sun.light_color = Color.from_hsv(0.08, 0.35 * (1.0 - smoothstep(0.0, 0.4, sun_dir.y)) + 0.05, 1.0)
	sun.shadow_enabled = daylight > 0.05
	var top_c := Color.from_hsv(0.6, 0.6 * (1.0 - cloudy), 0.08 + 0.55 * daylight)
	var hor_c := Color.from_hsv(0.58, 0.25 * (1.0 - cloudy), 0.12 + 0.68 * daylight)
	sky_mat.set_shader_parameter("top_color", top_c); sky_mat.set_shader_parameter("horizon_color", hor_c)
	sky_mat.set_shader_parameter("ground_color", Color(0.2, 0.2, 0.22) * (0.3 + daylight))
	sky_mat.set_shader_parameter("daylight", daylight)
	# облачность по погоде: ясно — редкие кучевые, облачно — разорванная, осадки — сплошная серая пелена
	var cov: float = {"clear": 0.28, "cloudy": 0.62, "rain": 0.9, "snow": 0.88, "blizzard": 1.0, "fog": 0.8}[weather]
	sky_mat.set_shader_parameter("coverage", cov)
	sky_mat.set_shader_parameter("cloud_dark", 1.0 if weather in ["rain", "snow", "blizzard"] else (0.4 if weather == "cloudy" else 0.0))
	cloud_off += Vector2(wind_now.x, wind_now.z) * dt * 0.00035
	sky_mat.set_shader_parameter("cloud_offset", cloud_off)
	env.ambient_light_energy = 0.3 + daylight * (0.85 + cloudy * 0.10)   # с отражением от светлого грунта (около 0,2 солнца): при 0,45 теневая сторона машин была чёрной
	_wet_update(sim_dt, cloudy)   # в пасмурную погоду свет рассеянный — небо светлее, солнце слабее
	env.fog_light_color = hor_c
	var fog_d: float = {"clear": 0.0002, "cloudy": 0.0004, "rain": 0.0012, "snow": 0.0016, "blizzard": 0.006, "fog": 0.008}[weather]
	env.fog_density = lerpf(env.fog_density, fog_d, minf(1.0, dt * 0.3))
	# снежный покров
	if weather == "snow" or weather == "blizzard": snow_cover = minf(1.0, snow_cover + sim_dt * 0.0006)
	elif temp > 1.0: snow_cover = maxf(0.0, snow_cover - sim_dt * 0.0002 * temp)
	if absf(snow_cover - _snow_applied) > 0.02:
		_snow_applied = snow_cover
		if G.world and G.world.terrain: G.world.terrain.set_snow(snow_cover)
	# осадки следуют за камерой
	var cam := get_viewport().get_camera_3d()
	if cam: precip.global_position = cam.global_position + Vector3(0, 40, 0)
