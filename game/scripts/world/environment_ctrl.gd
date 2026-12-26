class_name EnvironmentCtrl
extends Node3D
## Небо, солнце, смена дня и ночи (северные широты: короткий зимний день), погода, туман,
## постобработка (SSAO, SSIL, свечение, тональная компрессия), снежный покров.

const WEATHER_NAMES := {"clear": "Ясно", "cloudy": "Облачно", "rain": "Дождь", "snow": "Снег", "blizzard": "Метель", "fog": "Туман", "dust": "Пыльный ветер", "storm": "Гроза"}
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
			M.set_shader_parameter("veg_color", VegWater.color(doy, (VEG[i][1] as Color).lerp(VEG[i + 1][1], t)))
			M.set_shader_parameter("veg_k", lerpf(float(VEG[i][2]), float(VEG[i + 1][2]), t))
			return
## Снежный покров при старте игры — по месяцу (декабрь — 0,45, середина зимы больше, весной остатки, летом нет)
static func snow_for_month(m: int) -> float:
	return [0.6, 0.55, 0.2, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.15, 0.45][clampi(m, 0, 11)]

func _ready() -> void:
	env = Environment.new()
	sky_mat = ShaderMaterial.new(); sky_mat.shader = preload("res://shaders/sky.gdshader"); sky_mat.set_shader_parameter("ci_map", load("res://assets/sky/cirrus.png"))
	var sky := Sky.new(); sky.sky_material = sky_mat
	sky.process_mode = Sky.PROCESS_MODE_INCREMENTAL; sky.radiance_size = Sky.RADIANCE_SIZE_512   # отражения неба обновляются постепенно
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
	env.adjustment_enabled = true; env.adjustment_saturation = 1.10   # AgX сам по себе блёклый: к нему положена кривая контраста (ставит _expose, ночью её нет)
	var we := WorldEnvironment.new(); we.environment = env; add_child(we)
	if RenderingServer.get_rendering_device() != null: FireflyGuard.attach(we)      # белые шары: одиночные перегоревшие точки гасятся до свечения
	sun = DirectionalLight3D.new(); sun.shadow_enabled = true
	sun.directional_shadow_mode = DirectionalLight3D.SHADOW_PARALLEL_4_SPLITS
	# экранные контактные тени выключены: без TAA они дают шахматную рябь и чёрные точки на траве, листве и шерсти, а стойки отбрасывают ложные «штрихованные» пятна (проверка 25.12.2026, docs/RENDER_TECH.md); мелкие тени даёт карта 8192
	sun.directional_shadow_max_distance = 700.0; sun.directional_shadow_split_1 = 0.045; sun.directional_shadow_split_2 = 0.14; sun.directional_shadow_split_3 = 0.38; sun.directional_shadow_blend_splits = true; sun.shadow_contact_shadows_allow = false; sun.shadow_bias = 0.04; sun.shadow_normal_bias = 0.9      # прежний сдвиг (2 точки карты) отрывал тень от тонких стенок
	sun.shadow_blur = 0.45; sun.light_angular_distance = 0.0   # расчёт полутени по диаметру Солнца (0,53° и 0,25°) давал рябь и точки на краске самосвала; край тени смягчает фильтр (24.12.2026)
	add_child(sun); NightLight.full(self); WeatherFront.full(self)
	WeatherFront.me.aim("clear", true)
	SkyTraffic.full(self)      # самолёты и их следы
	get_tree().create_timer(1.5, false).timeout.connect(_probes)

## Отражения — трассировка лучей по геометрии мира (scripts/world/ray_scene.gd)
func _probes() -> void: RayScene.ensure(); RayScene.me._use()

## Новая цель погоды; сама погода приходит постепенно (WeatherFront). at_once — сразу (съёмка, проверки)
func set_weather(w: String, at_once := false) -> void:
	weather_timer = 2400.0 + randf() * 7200.0; WeatherFront.me.aim(w, at_once); if at_once: weather = WeatherFront.me.observed(); wind = _mean()
func title() -> String: var q := WeatherFront.me.title(); return q if q != "" else str(WEATHER_NAMES[weather])
func _mean() -> Vector3: var F := WeatherFront.me; return Vector3(cos(F.ang), 0.0, sin(F.ang)) * float(F.v[8])

func pick_weather() -> String:
	var s := G.season(); var r := randf()
	if s == "winter": return "clear" if r < 0.35 else "cloudy" if r < 0.65 else "snow" if r < 0.85 else "blizzard" if r < 0.94 else "fog"
	if s == "summer": return "clear" if r < 0.55 else "cloudy" if r < 0.8 else "rain" if r < 0.90 else "storm" if r < 0.95 else "dust" if r < 0.985 else "fog"
	return "clear" if r < 0.35 else "cloudy" if r < 0.6 else "rain" if r < 0.85 else "snow" if r < 0.92 else "fog"

var _wt := 0.0
var wind_now := Vector3.ZERO   # ветер с порывами в этот момент (флаги, ткань, волосы)
var anim_t := 0.0
var _run := Vector3.ZERO      # путь порыва и фаза листа: копятся, поэтому при смене силы ветра трава не дёргается
var _veg_day := -1; var _vh := 0.0; var _vg := -1.0
## Сырость грунта: дождь мочит быстро (≈ 10 мин), сохнет медленно (часы); весной оттепель (талый снег) — слякоть,
## осенью сыро, летом сухо, в мороз вода — лёд. Отладка: --wet=0..1 — сырость для снимков (не меняется).
var _bow: Rainbow
var ground_wet := 0.0
var wet_fixed := -1.0
func _wet_update(sim_dt: float, cloudy: float) -> void:
	var s := G.season()
	var target: float = {"spring": 0.35, "summer": 0.03, "autumn": 0.3, "winter": 0.0}[s]
	if WeatherFront.me.rain > 0.05: target = 1.0
	elif weather == "fog": target = maxf(target, 0.45)
	elif weather == "cloudy": target = maxf(target, target + 0.1)
	if temp > 0.5 and snow_cover > 0.03: target = maxf(target, 0.8)                  # оттепель: тает снег — слякоть
	var rate := (0.0018 if weather != "rain" else 0.0006 + 0.0006 * WeatherFront.me.rain) if target > ground_wet else 0.000042 * (1.0 + maxf(temp, 0.0) * 0.08) * (1.0 - cloudy * 0.6) * (0.35 + 0.65 * daylight)      # грунт сохнет часами: ясный летний день — около 2,5 ч, ночь — втрое дольше
	ground_wet = move_toward(ground_wet, target, rate * sim_dt)
	if wet_fixed >= 0.0: ground_wet = wet_fixed
	RenderingServer.global_shader_parameter_set("ground_wet", ground_wet)
	RenderingServer.global_shader_parameter_set("rain_mm", WeatherFront.me.rain)
	RenderingServer.global_shader_parameter_set("ground_rain", clampf(WeatherFront.me.rain / 6.0, 0.0, 1.0))
	RenderingServer.global_shader_parameter_set("ground_freeze", clampf((0.5 - temp) / 2.0, 0.0, 1.0))
	RenderingServer.global_shader_parameter_set("ground_snow", snow_cover)
	if G.world != null and G.world.fx != null: G.world.fx.wet = ground_wet * (1.0 if temp > 0.0 else 0.4)   # мокрый грунт не пылит
func _process(dt: float) -> void:
	if G.fixed_dt > 0.0: dt = G.fixed_dt
	anim_t += dt; RenderingServer.global_shader_parameter_set("anim_time", anim_t)
	_wt += dt      # ветер для ткани и волос: направление погоды, порывы (медленная огибающая) — общий параметр шейдеров
	wind_now = WeatherFront.me.now; wind = _mean()
	_run += Vector3(wind_now.x * dt, wind_now.z * dt, (4.0 + 0.7 * wind_now.length()) * dt); _run.z = fposmod(_run.z, TAU * 100.0)
	RenderingServer.global_shader_parameter_set("wind_vec", wind_now); RenderingServer.global_shader_parameter_set("wind_run", _run)
	var sim_dt := 0.0 if G.paused else dt * Engine.time_scale
	weather_timer -= sim_dt
	if weather_timer <= 0.0: set_weather(pick_weather())
	var d := G.date(); var h := G.hour_f()
	var base_t: float = [-22, -20, -10, 0, 9, 17, 20, 17, 9, 0, -10, -18][d.month]
	temp = base_t + sin((h - 9.0) / 24.0 * TAU) * 6.5 * (1.0 - 0.65 * WeatherFront.me.cloudy()) - 2.5 * smoothstep(0.0, 6.0, WeatherFront.me.rain)      # под облаками суточный ход меньше, ливень холодит
	# положение Солнца для широты ~45° с.ш.: склонение по дню года, часовой угол по местному времени
	var doy := float([0, 31, 59, 90, 120, 151, 181, 212, 243, 273, 304, 334][d.month] + d.day)
	_vh += sim_dt * G.GAME_SEC_PER_SIM_SEC / 3600.0
	if _vh > 0.02: VegWater.step(doy, minf(_vh, 1.0), WeatherFront.me.rain, temp, daylight * (1.0 - WeatherFront.me.cloudy()), wind_now.length(), 1.2 if snow_cover > 0.02 and temp > 0.5 else 0.0); _vh = 0.0
	if int(doy) != _veg_day or absf(VegWater.g + VegWater.fresh - _vg) > 0.015: _veg_day = int(doy); _vg = VegWater.g + VegWater.fresh; _veg(doy)
	var decl := deg_to_rad(-23.44) * cos(TAU / 365.0 * (doy + 10.0))
	var lat := deg_to_rad(45.0)
	var eb := TAU * (doy - 81.0) / 364.0; var eot := 9.87 * sin(2.0 * eb) - 7.53 * cos(eb) - 1.5 * sin(eb)      # уравнение времени, мин: истинный полдень в ноябре раньше на 16 мин, в феврале позже на 14
	var ha := deg_to_rad((h - 12.5) * 15.0 + eot * 0.25)
	var alt := asin(sin(lat) * sin(decl) + cos(lat) * cos(decl) * cos(ha))
	var ad := rad_to_deg(alt); if ad > -2.0: alt += deg_to_rad(1.02 / tan(deg_to_rad(ad + 10.3 / (ad + 5.11))) / 60.0) * smoothstep(-2.0, -1.0, ad)      # преломление в воздухе: у горизонта Солнце видно на 0,5° выше
	var az := atan2(-sin(ha), tan(decl) * cos(lat) - sin(lat) * cos(ha))  # от севера по часовой
	var sun_dir := Vector3(sin(az) * cos(alt), sin(alt), -cos(az) * cos(alt)).normalized()
	daylight = smoothstep(-0.12, 0.18, sun_dir.y); ParticleShadows.sun(sun_dir)
	var F := WeatherFront.me; F.step(dt, sim_dt, sun_dir); weather = F.observed(); var cloudy: float = F.cloudy()
	sun.look_at_from_position(sun_dir * 100.0, Vector3.ZERO, Vector3.UP)
	NightLight.me.place(NightLight.jd(d, h), doy, ha); NightLight.me.step(dt, sun_dir.y, cloudy, get_viewport().get_camera_3d())
	var hz := F.light(sky_mat, sun, sun_dir, dt); hz *= 1.0 - 0.27 * (1.0 - F.flat_k()) * smoothstep(0.10, 0.35, sun_dir.y) * (1.0 - smoothstep(0.45, 0.85, sun_dir.y)); var hor_c := Color(hz.x, hz.y, hz.z).linear_to_srgb()      # свет Солнца и неба — из расчёта атмосферы
	var DS: DustStorm = DustStorm.ensure(self)      # пыль в воздухе гасит и окрашивает свет
	DS.step(self, sim_dt)
	hz = DS.light(sky_mat, sun, hz, sun_dir.y)
	hor_c = Color(hz.x, hz.y, hz.z).linear_to_srgb()
	DS.draw(self, sun_dir, hz)
	env.ambient_light_color = Color.BLACK; env.ambient_light_energy = 1.0; env.ambient_light_sky_contribution = lerpf(0.59, 1.0, smoothstep(0.2, 0.8, cloudy))      # доля неба ослабляет только рассеянный свет: отражения неба в лаке и стекле остаются в полную силу
	# в ясный день тени плотнее: плёнка и глаз видят их темнее, чем даёт рассеянный свет без препятствий
	env.fog_sky_affect = 0.0; _expose(dt, F.lum * DS.dim())
	if _bow == null: _bow = Rainbow.new(); add_child(_bow)
	_bow.step(sim_dt, sun_dir, sun)
	_wet_update(sim_dt, cloudy)   # в пасмурную погоду свет рассеянный — небо светлее, солнце слабее
	env.fog_light_color = hor_c
	env.fog_density = AirVolume.step(env, F, daylight, 0.0001 + F.rain * 0.000028 + F.fog + DS.sigma)      # сам дождь: крупные капли гасят контраст вдвое слабее, чем считает полное ослабление
	if G.world != null and G.world.terrain != null and G.world.terrain.maps != null: G.world.terrain.maps.air(hor_c, env.fog_density, sun.light_energy / 3.6 * clampf(sun_dir.y * 1.6, 0.0, 1.0))      # дымка у горизонта и отражённый от земли свет
	# снежный покров
	if SnowField.get_me() != null: SnowField.me.step(self, sim_dt / 3600.0)      # толщина, сугробы, гололедица — SnowField
	if absf(snow_cover - _snow_applied) > 0.02:
		_snow_applied = snow_cover
		if G.world and G.world.terrain: G.world.terrain.set_snow(snow_cover)
	# осадки следуют за камерой
	var cam := get_viewport().get_camera_3d()
	Precip.step(self, cam, dt)

## Плёночная кривая после AgX: середина контрастнее, в тенях — мягкий подход к чёрному. Прежний множитель 1,2 обрезал в сплошную черноту всё темнее 8 %: шины, тень под машиной.
## Точки сняты с двух дневных снимков-эталонов заказчика: тень под машиной L 5, асфальт на солнце 58, белый капот 94
const FILM: Array[Vector2] = [Vector2(0.000, 0.000), Vector2(0.080, 0.022), Vector2(0.161, 0.066), Vector2(0.300, 0.205), Vector2(0.450, 0.385), Vector2(0.560, 0.535), Vector2(0.680, 0.745), Vector2(0.800, 0.915), Vector2(0.900, 0.972), Vector2(1.000, 1.000)]
var _ck := -1.0
func _curve(k: float) -> void:
	k = snappedf(k, 0.03); if k == _ck: return
	_ck = k; var im := Image.create(256, 1, false, Image.FORMAT_RGBF)
	var cv := Curve.new(); cv.min_value = 0.0; cv.max_value = 1.0
	for i in FILM.size():      # гладкая кривая через точки: наклон в точке — средний между соседями
		var a: Vector2 = FILM[maxi(i - 1, 0)]; var b: Vector2 = FILM[mini(i + 1, FILM.size() - 1)]; var t := (b.y - a.y) / maxf(b.x - a.x, 1e-4); cv.add_point(FILM[i], t, t)
	for i in 256: var x := i / 255.0; var y := clampf(lerpf(x, cv.sample_baked(x), k), 0.0, 1.0); im.set_pixel(i, 0, Color(y, y, y))
	env.adjustment_color_correction = ImageTexture.create_from_image(im)

## Экспозиция по освещённости, как у фотоаппарата и глаза: в ясный полдень 0,45, под сплошной облачностью около 1. Под крышей (луч вверх до 15 м) свет измеряется по помещению.
var _roof := 0.0; var _roof_t := 0.0; var _ex := 0.0
var tone_hold := false      # отладка: подбор тона в season_shots
var lum_now := 0.0          # освещённость на улице: ясный полдень ≈ 1; по ней светят окна кабин (cabin_light.gd)
var _cabin := 0.0
func _expose(dt: float, lum: float) -> void:
	lum_now = lum
	if tone_hold: return
	_roof_t -= dt; var cam := get_viewport().get_camera_3d()
	if _roof_t <= 0.0 and cam != null and cam.is_inside_tree():
		_roof_t = 0.4; var q := PhysicsRayQueryParameters3D.create(cam.global_position, cam.global_position + Vector3(0, 15, 0)); _roof = 0.0 if cam.get_world_3d().direct_space_state.intersect_ray(q).is_empty() else 1.0
		_cabin = 0.0 if CabinLight.at(cam.global_position) == null else 1.0
	# в отделанной комнате (RoomSet) глаз привыкает к свету комнаты
	var l := maxf(lum * lerpf(lerpf(1.0, 0.15 if cam != null and RoomSet.at(cam.global_position) != null else 0.3, _roof), 0.26, _cabin), 0.02); var to := clampf(1.02 * pow(l, -0.42 if l > 1.0 else -0.58), 0.68, lerpf(1.75, 1.15, smoothstep(5.0, 60.0, NightLight.pre_sky))) * lerpf(1.0, 0.62, WeatherFront.me.v[11] * smoothstep(0.05, 0.4, lum)) * lerpf(1.0, 1.24, clampf(WeatherFront.me.rain / 4.0, 0.0, 1.0) * smoothstep(0.05, 0.4, lum)) / (1.0 + 0.45 * SunGlare.open) * lerpf(1.0, 0.64, clampf(snow_cover, 0.0, 1.0) * smoothstep(0.3, 1.2, lum) * (1.0 - _roof))      # под грозовой тучей темно и для глаза; снежная равнина слепит — выдержка короче, иначе снег без рисунка
	RenderingServer.global_shader_parameter_set("room_dim", lerpf(lerpf(1.0, 0.30, smoothstep(0.05, 0.6, lum)), 1.0, _roof))      # в кадр с солнечной улицы комната входит тёмной: света там в десятки раз меньше
	_ex = to if _ex <= 0.0 else lerpf(_ex, to, 1.0 - exp(-dt / 1.2)); env.tonemap_exposure = _ex; _curve(1.0 - NightLight.me.scot)
