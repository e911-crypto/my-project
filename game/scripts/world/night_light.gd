class_name NightLight
extends Node
## Ночь: Луна (место и фаза по дате), свет звёздного неба, привыкание глаза к темноте. Освещённость считается в люксах:
## Солнце в зените ≈ 100 000, пасмурный день ≈ 10 000, полная Луна 0,25, звёздное небо 0,002 (справочные величины).
## Единица движка днём = LUX люкс; ночью всё умножается на pre — глаз раскрылся (степень 0,7 — ОЦЕНКА: полного привыкания нет, ночь остаётся тёмной).

const LUX := 31250.0
const PRE_MAX := 9000.0
static var pre := 1.0          # привыкание к лампам: по нему светят фары и фонари
static var pre_sky := 1.0      # привыкание к природному свету: глаз видит тёмные места рядом со светлыми по-своему (местная адаптация), иначе от фар вокруг полная чернота
static var me: NightLight

var moon: DirectionalLight3D
var ctrl
var phase := 0.5              # 0 — новолуние, 0,5 — полнолуние
var dir := Vector3.UP
var _lamp := 0.0
var scot := 0.0               # ночное зрение: 0 — выше 10 лк, 1 — ниже 0,1 лк
var _ps := 0.0

static func k() -> float: return pre / LUX
static func ks() -> float: return pre_sky / LUX
static func full(e) -> void:
	if me != null and is_instance_valid(me): return
	me = NightLight.new(); me.ctrl = e; me.name = "NightLight"; e.add_child(me)

func _ready() -> void:
	moon = DirectionalLight3D.new(); moon.light_color = Color(0.82, 0.88, 1.0); moon.sky_mode = DirectionalLight3D.SKY_MODE_LIGHT_ONLY; moon.light_angular_distance = 0.0; moon.light_energy = 0.0; moon.visible = false
	moon.directional_shadow_mode = DirectionalLight3D.SHADOW_PARALLEL_2_SPLITS; moon.directional_shadow_max_distance = 300.0; add_child(moon)

## doy — день года, ha — часовой угол Солнца. Возраст Луны — от новолуния 06.01.2000 18:14 UT, месяц 29,530588 сут.
func place(jd: float, doy: float, ha: float) -> void:
	phase = fposmod((jd - 2451550.26) / 29.530588, 1.0)
	var lam := TAU * (doy - 80.0) / 365.25 + TAU * phase; var decl := asin(sin(deg_to_rad(23.44)) * sin(lam)); var h := ha - TAU * phase; var lat := deg_to_rad(45.0)
	var alt := asin(sin(lat) * sin(decl) + cos(lat) * cos(decl) * cos(h)); var az := atan2(-sin(h), tan(decl) * cos(lat) - sin(lat) * cos(h))
	dir = Vector3(sin(az) * cos(alt), sin(alt), -cos(az) * cos(alt)).normalized()

## Юлианская дата; часы игры — местные, UTC+5 (Казахстан)
static func jd(d: Dictionary, h: float) -> float:
	return Time.get_unix_time_from_datetime_dict({"year": int(d.year), "month": int(d.month) + 1, "day": int(d.day), "hour": 0, "minute": 0, "second": 0}) / 86400.0 + 2440587.5 + (h - 5.0) / 24.0

func sky(m: ShaderMaterial, sun_dir: Vector3) -> void:
	m.set_shader_parameter("moon_dir", dir); m.set_shader_parameter("sun_true", sun_dir); m.set_shader_parameter("moon_glow", lit() * clampf((pre - 1.0) / 400.0, 0.0, 1.0))

func lit() -> float: return pow((1.0 - cos(TAU * phase)) * 0.5, 2.2)              # половина диска даёт не половину, а ≈ 1/9…1/5 света

func step(dt: float, sun_y: float, cloudy: float, cam: Camera3D) -> void:
	var sun_lx := 1.0e5 * pow(clampf(sun_y, 0.0, 1.0), 1.15) * (1.0 - cloudy * 0.85) + 420.0 * pow(10.0, clampf(sun_y, -0.31, 0.0) * 17.5)      # сумерки: 400 лк на закате, 3,4 лк при −6…−7°, тысячные при −18°
	var moon_lx := 0.25 * lit() * maxf(dir.y, 0.0) * (1.0 - cloudy * 0.9); var sky_lx := 0.002 * (1.0 - cloudy * 0.7)
	if cam != null: _lamp = lerpf(_lamp, VehicleLights.lux_at(cam.global_position + cam.global_basis * Vector3(0, 0, -14.0)), minf(1.0, dt * 1.2))
	var L := maxf(sun_lx + moon_lx + sky_lx + _lamp, 0.001); var want := clampf(pow(2.0e4 / L, 0.7), 1.0, PRE_MAX)
	pre = want if dt > 0.4 or pre <= 0.0 else exp(lerpf(log(pre), log(want), minf(1.0, dt * (1.6 if want < pre else 0.35))))      # к свету глаз привыкает быстрее, чем к темноте
	var N := maxf(sun_lx + moon_lx + sky_lx, 0.001); var wn := clampf(pow(2.0e4 / N, 0.7 + 0.13 * smoothstep(1.0, -1.0, log(N) / log(10.0))), 1.0, 2.5e5)      # от 10 до 0,1 лк привыкание полнее: степень 0,70 → 0,83 (ОЦЕНКА)
	scot = smoothstep(1.0, -1.0, log(N) / log(10.0))
	_ps = wn if dt > 0.4 or _ps <= 0.0 else exp(lerpf(log(_ps), log(wn), minf(1.0, dt * (1.6 if wn < _ps else 0.35)))); pre_sky = exp(lerpf(log(pre), log(maxf(_ps, pre)), 0.9))
	moon.look_at_from_position(dir * 100.0, Vector3.ZERO, Vector3.UP if absf(dir.y) < 0.99 else Vector3.RIGHT); moon.light_energy = 0.25 * lit() * (1.0 - cloudy * 0.9) * ks() * 0.5 if dir.y > 0.0 else 0.0
	moon.visible = moon.light_energy > 0.0005; moon.shadow_enabled = moon.light_energy > 0.004

## Рассеянный свет ночного неба в единицах движка
func sky_k(cloudy: float) -> float: return (0.002 * (1.0 - cloudy * 0.7) + 0.06 * lit() * maxf(dir.y, 0.0)) * ks()
