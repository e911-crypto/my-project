class_name DustStorm
extends Node3D
## Пыльный ветер — мелкий, без сплошной стены (заказчик, 25.12.2026: «не такие мощные бури — мелкие сделай только»). Ветер отрывает сухой грунт, когда скорость трения выше порога (Бэгнолд);
## поток пыли растёт как u*³·(1 + u*t/u*)·(1 − u*t²/u*²) (Уайт, 1979). Понизу бегут пыльные или снежные струи, воздух слегка буреет: видимость не меньше SEE. Вихри и порывы — DustDevils.
## Порог, коэффициент потока и толщина слоя — ОЦЕНКА.

const UT: float = 0.42                ## порог скорости трения сухой степи и площадок, м/с (≈ 8 м/с на высоте 10 м)
const KU: float = 0.0526              ## доля скорости трения от ветра на 10 м при шероховатости 5 мм
const K: float = 0.0244               ## 17 м/с по сухому → ослабление 0,02 1/м, видимость около 200 м
const DEEP: float = 260.0             ## оптическая толщина слоя: ослабление у земли × столько метров
const SEE: float = 7000.0             ## предел: лёгкая дымка, а не мгла, м (2800 — кадр 150: борт карьера пропадал в белом)
static var me: DustStorm

var sigma: float = 0.0               ## ослабление света пылью у земли, 1/м
var skim: float = 0.0                ## струи понизу сейчас, 0…1
var snowy: float = 0.0               ## несёт снег, а не пыль
var _sheet: MultiMeshInstance3D
var _sm: ShaderMaterial
var _at: Vector3 = Vector3(1.0e9, 0.0, 0.0)
var _soil_t: float = 0.0

static func ensure(e: Node) -> DustStorm:
	if me == null or not is_instance_valid(me):
		me = DustStorm.new()
		me.name = "DustStorm"
		e.add_child(me)
	return me

func _ready() -> void:
	top_level = true
	_sm = ShaderMaterial.new()
	_sm.shader = load("res://shaders/dust_skim.gdshader")
	_sheet = MultiMeshInstance3D.new()
	_sheet.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	_sheet.visible = false
	_sheet.set_meta("decal", true)
	add_child(_sheet)

## Поток пыли с поверхности при ветре u, 0…1 и больше
static func flux(u: float, dry: float) -> float:
	var us: float = u * KU
	var ut: float = UT * (1.0 + 1.2 * (1.0 - dry))      # сырой грунт держится крепче
	if us <= ut:
		return 0.0
	return us * us * us * (1.0 + ut / us) * (1.0 - ut * ut / (us * us)) * dry

static func dryness(e: EnvironmentCtrl) -> float:
	return pow(1.0 - clampf(e.ground_wet * 1.3, 0.0, 1.0), 2.0) * (1.0 - smoothstep(0.03, 0.12, e.snow_cover)) * (0.45 if e.temp < -1.0 else 1.0)

## Сразу установившийся ветер с пылью — для съёмки и проверок
func settle(e: EnvironmentCtrl) -> void:
	sigma = minf(K * flux(float(WeatherFront.me.v[8]), dryness(e)), 3.9 / SEE)

func visibility() -> float:
	return 3.9 / maxf(sigma, 1.0e-4)

func step(e: EnvironmentCtrl, dts: float) -> void:
	var F: WeatherFront = WeatherFront.me
	var u: float = float(F.v[8])
	var dry: float = dryness(e)
	var to: float = minf(K * flux(u, dry), 3.9 / SEE)
	var tau: float = 420.0 if to > sigma else 2600.0
	tau /= 1.0 + F.rain * 2.0
	if G.fixed_dt <= 0.0:
		sigma = lerpf(sigma, to, 1.0 - exp(-dts / tau))
	var gust: float = Vector2(e.wind_now.x, e.wind_now.z).length()
	snowy = smoothstep(0.05, 0.15, e.snow_cover)
	var loose: float = smoothstep(1.5, -3.0, e.temp) * smoothstep(5.5, 13.0, gust)      # снег: сухой метёт с 6 м/с
	skim = lerpf(clampf(flux(gust, dry) * 1.6, 0.0, 1.0), loose, snowy)
	_soil_t += dts
	if _soil_t > 30.0 and sigma > 0.001:
		for v: Variant in G.world.vehicles:                # садится на технику: поток к поверхности ~ концентрация × скорость оседания
			if is_instance_valid(v) and v is Node:
				var s: Soiling = v.get_node_or_null("Soiling") as Soiling
				if s != null:
					s.expose(sigma / DustClouds.EXT * 0.06 * _soil_t * 40.0)
		_soil_t = 0.0

## Свет сквозь пыль. hz — цвет дымки у горизонта; возвращает новый
func light(m: ShaderMaterial, sun: DirectionalLight3D, hz: Vector3, sun_y: float) -> Vector3:
	if sigma < 1.0e-4:
		return hz
	var tau: float = sigma * DEEP
	var path: float = tau / maxf(sun_y, 0.15) * 0.5
	var pass_: Vector3 = Vector3(exp(-path * 0.50), exp(-path * 0.66), exp(-path * 0.95))
	var k: float = 1.0 - exp(-tau * 1.1)
	var l: float = hz.x * 0.25 + hz.y * 0.65 + hz.z * 0.10
	var tan_: Vector3 = Vector3(0.98, 0.78, 0.56) * l * 0.80
	var c: Color = sun.light_color.srgb_to_linear()
	var q: Vector3 = Vector3(c.r, c.g, c.b) * pass_
	var mx: float = maxf(maxf(q.x, q.y), maxf(q.z, 1.0e-5))
	sun.light_energy *= mx
	sun.light_color = Color(q.x / mx, q.y / mx, q.z / mx).linear_to_srgb()
	var out: Vector3 = hz.lerp(tan_, k)
	var wb: Vector3 = WeatherFront.me.wb
	m.set_shader_parameter("fogk", maxf(clampf(WeatherFront.me.fog / 0.008, 0.0, 1.0), k * 0.97))
	m.set_shader_parameter("fog_col", Vector3(out.x / wb.x, out.y / wb.y, out.z / wb.z) * 1.05)
	return out

## Доля света, доходящая до земли: по ней ставится выдержка
func dim() -> float:
	return exp(-sigma * DEEP * 0.16)

## Стена и позёмка вокруг камеры. hz — цвет дымки (пыль освещена небом и солнцем)
func draw(e: EnvironmentCtrl, sun_dir: Vector3, hz: Vector3) -> void:
	var cam: Camera3D = get_viewport().get_camera_3d()
	if cam == null or G.world == null or G.world.terrain == null:
		return
	var c: Vector3 = cam.global_position
	var a: float = WeatherFront.me.ang
	var w: Vector3 = Vector3(cos(a), 0.0, sin(a))      # куда дует
	_sheet.visible = skim > 0.03 and c.y - G.world.terrain.height_at(c.x, c.z) < 60.0
	if _sheet.visible:
		_sm.set_shader_parameter("k", skim)
		var sl: Color = sun_light()
		var up: Vector3 = WeatherFront.me.amb_u + Vector3(sl.r, sl.g, sl.b) * maxf(sun_dir.y, 0.0)      # освещённость площадки
		_sm.set_shader_parameter("dust", Vector3(0.42, 0.335, 0.235).lerp(Vector3(0.80, 0.83, 0.87), snowy) * up)
		_sm.set_shader_parameter("wdir", Vector2(w.x, w.z))
		if Vector2(c.x - _at.x, c.z - _at.z).length() > 12.0:
			_lay(c)

func sun_light() -> Color:
	var s: DirectionalLight3D = WeatherFront.me.ctrl.sun
	return s.light_color.srgb_to_linear() * s.light_energy

## Лист над грунтом: сетка по рельефу, шесть слоёв на высоте 4 см … 1,1 м
func _lay(c: Vector3) -> void:
	_at = Vector3(snappedf(c.x, 2.0), 0.0, snappedf(c.z, 2.0))
	var T: Terrain = G.world.terrain
	var n: int = 72
	var v: PackedVector3Array = PackedVector3Array()
	var ix: PackedInt32Array = PackedInt32Array()
	for j: int in n + 1:
		for i: int in n + 1:
			var u: float = 2.0 * i / n - 1.0
			var q: float = 2.0 * j / n - 1.0
			var x: float = _at.x + 95.0 * u * (0.28 + 0.72 * absf(u))      # у камеры сетка гуще
			var z: float = _at.z + 95.0 * q * (0.28 + 0.72 * absf(q))
			v.append(Vector3(x - _at.x, maxf(T.height_at(x, z), G.world.ground_at(x, z)), z - _at.z))
	for j: int in n:
		for i: int in n:
			var k: int = j * (n + 1) + i
			for t: int in [k, k + 1, k + n + 2, k, k + n + 2, k + n + 1]:
				ix.append(t)
	var A: Array = []
	A.resize(Mesh.ARRAY_MAX)
	A[Mesh.ARRAY_VERTEX] = v
	A[Mesh.ARRAY_INDEX] = ix
	var m: ArrayMesh = ArrayMesh.new()
	m.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, A)
	m.surface_set_material(0, _sm)
	var mm: MultiMesh = MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.use_custom_data = true
	mm.mesh = m
	mm.instance_count = 6
	for i: int in 6:
		var h: float = 0.04 + 1.06 * pow(i / 5.0, 1.7)
		mm.set_instance_transform(i, Transform3D(Basis.IDENTITY, Vector3(0.0, h, 0.0)))
		mm.set_instance_custom_data(i, Color(h, float(i) / 5.0, 0.0, 0.0))
	_sheet.multimesh = mm
	_sheet.global_position = _at

func state() -> Dictionary:
	return {"sigma": sigma}

func restore(d: Dictionary) -> void:
	sigma = minf(float(d.get("sigma", 0.0)), 3.9 / SEE)
