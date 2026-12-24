class_name WeatherFront
extends Node
## Погода как процесс: у неё есть цель (ясно, дождь, метель…), а облачность, осадки, ветер, туман и дымка идут к ней своим темпом — десятки минут.
## Дождь начинается, когда пелена закрыла небо; ветер порывистый и меняет направление; гроза — со вспышками и громом с задержкой по расстоянию.
## То, что видно сейчас, — observed(); на него смотрят машины, взрывные работы, табло. Числа по видам погоды — ОЦЕНКА по обычным метеосводкам.

## кучевые, пелена, перистые, основание м, толщина м, дождь мм/ч, снег мм/ч (воды), туман (ослабление 1/м), ветер м/с, порывистость, дымка 1/м, гроза
const KIND := {
	"clear": [0.16, 0.0, 0.35, 1700.0, 750.0, 0.0, 0.0, 0.0, 3.0, 0.25, 1.2e-5, 0.0], "cloudy": [0.52, 0.0, 0.6, 1300.0, 1100.0, 0.0, 0.0, 0.0, 5.0, 0.3, 1.6e-5, 0.0],
	"rain": [0.75, 1.0, 0.8, 800.0, 1200.0, 4.0, 0.0, 0.0006, 6.0, 0.3, 3.0e-5, 0.0], "storm": [0.85, 1.0, 0.8, 900.0, 3500.0, 28.0, 0.0, 0.0012, 13.0, 0.5, 3.0e-5, 1.0],
	"snow": [0.7, 1.0, 0.8, 700.0, 900.0, 0.0, 1.2, 0.0014, 5.0, 0.25, 2.0e-5, 0.0], "blizzard": [0.8, 1.0, 0.8, 500.0, 900.0, 0.0, 2.0, 0.008, 16.0, 0.4, 2.0e-5, 0.0],
	"fog": [0.3, 0.8, 0.3, 500.0, 600.0, 0.0, 0.0, 0.012, 1.0, 0.15, 3.0e-5, 0.0]}
## постоянная времени каждого, с игрового времени: облака 12 мин, пелена 15, перистые 20, высоты 20, осадки 4, туман 15, ветер 8, …
const TAU_S := [720.0, 900.0, 1200.0, 1200.0, 1200.0, 240.0, 300.0, 900.0, 480.0, 600.0, 1200.0, 300.0]
static var me: WeatherFront

var ctrl
var want := "clear"
var v: Array = KIND["clear"].duplicate()
var wind_fix := -1.0                              # отладка (--wind): сила ветра задана
var ang := 0.35; var ang_to := 0.35               # направление ветра (куда дует), рад от оси x к z
var _g := 0.0; var _g2 := 0.0                     # порывы: случайный процесс с памятью 9 с и 1,6 с
var now := Vector3.ZERO                           # ветер в этот момент, м/с
var off := Vector2.ZERO                           # снос облаков, м
var boil := 0.0                                   # подъём клубов внутри облака, м
var shade_cam := 1.0                              # то же, но только кучевые облака
var sunlight := 1.0                               # доля прямого солнца над камерой (тень облака)
var flash := 0.0; var fdir := Vector3(0, 0.3, 1); var _next := 20.0
var _thunder: Array = []
var _snd: AudioStreamPlayer
var _bolt: DirectionalLight3D

static func full(e) -> void: me = WeatherFront.new(); me.ctrl = e; me.name = "WeatherFront"; e.add_child(me)
func _ready() -> void:
	CloudField.bake(); _bolt = DirectionalLight3D.new(); _bolt.light_color = Color(0.80, 0.87, 1.0); _bolt.sky_mode = DirectionalLight3D.SKY_MODE_LIGHT_ONLY; _bolt.visible = false; _bolt.shadow_enabled = true; add_child(_bolt)
	off = Vector2(3000, 1500); RenderingServer.global_shader_parameter_set("cloud_map", CloudField.tex)

var cov: float:
	get: return v[0]
var st: float:
	get: return v[1]
var rain: float:
	get: return v[5] * smoothstep(0.72, 0.95, v[1])
var snow: float:
	get: return v[6] * smoothstep(0.72, 0.95, v[1])
var fog: float:
	get: return v[7]
var haze: float:
	get: return v[10]
## Доля неба под облаками — для расчётов тепла и испарения
func cloudy() -> float: return clampf(maxf(v[0] * 0.8, v[1]), 0.0, 1.0)

func aim(w: String, at_once := false) -> void:
	want = w if KIND.has(w) else "clear"; ang_to = ang + randf_range(-0.9, 0.9)
	if at_once: v = KIND[want].duplicate(); ang_to = ang
func observed() -> String:
	if snow > 0.15: return "blizzard" if v[8] > 11.0 else "snow"
	if rain > 0.15: return "rain"
	if v[7] > 0.004: return "fog"
	return "cloudy" if v[1] > 0.45 or v[0] > 0.36 else "clear"
func title() -> String: return "Гроза" if rain > 8.0 and v[11] > 0.4 else ("Ливень" if rain > 8.0 else "")

func step(dt: float, sim_dt: float, sun_dir: Vector3) -> void:
	var k: Array = KIND[want]; for i in v.size(): v[i] = lerpf(v[i], k[i], 1.0 - exp(-sim_dt / TAU_S[i]))
	if wind_fix >= 0.0: v[8] = wind_fix
	ang = lerp_angle(ang, ang_to, 1.0 - exp(-sim_dt / 1500.0))
	_g += -_g * dt / 9.0 + randfn(0.0, 1.0) * sqrt(2.0 * dt / 9.0); _g2 += -_g2 * dt / 1.6 + randfn(0.0, 1.0) * sqrt(2.0 * dt / 1.6); _g = clampf(_g, -1.6, 2.0); _g2 = clampf(_g2, -1.8, 1.8)
	var s: float = v[8] * maxf(0.1, 1.0 + float(v[9]) * (_g * 0.8 + _g2 * 0.35)); var a: float = ang + _g2 * 0.06 * v[9] + _g * 0.05; now = Vector3(cos(a) * s, 0.0, sin(a) * s)
	off -= Vector2(cos(ang), sin(ang)) * v[8] * 1.7 * sim_dt; off = Vector2(fposmod(off.x, CloudField.TILE * 100.0), fposmod(off.y, CloudField.TILE * 100.0))      # на высоте облаков ветер в 1,7 раза сильнее
	CloudField.evo = fposmod(CloudField.evo + (0.9 + v[8] * 0.06) * sim_dt, CloudField.TILE * 100.0); boil = fposmod(boil + (0.9 + 1.8 * v[0]) * sim_dt, 412300.0)      # облако живёт 10–30 мин; клубы поднимаются 1–2 м/с
	var cam := get_viewport().get_camera_3d(); var p := cam.global_position if cam != null else Vector3.ZERO
	shade_cam = CloudField.shade(p, sun_dir, off, v[0], v[3], v[4]); sunlight = shade_cam * (1.0 - smoothstep(0.1, 0.9, v[1])) * exp(-v[7] * 60.0)
	_storm(dt, p)

func _storm(dt: float, p: Vector3) -> void:
	flash = maxf(0.0, flash - dt * (9.0 if flash > 0.35 else 2.2)); _bolt.visible = flash > 0.02
	if _bolt.visible: _bolt.light_energy = flash * 3.0 * NightLight.pre_sky ** 0.35; _bolt.look_at_from_position(fdir * 100.0, Vector3.ZERO, Vector3.UP)
	if v[11] > 0.4 and rain > 5.0:
		_next -= dt
		if _next <= 0.0:
			_next = -log(maxf(randf(), 0.001)) * 22.0 / v[11] + 1.5; var a := randf() * TAU; var r := randf_range(700.0, 9000.0); fdir = Vector3(cos(a), randf_range(0.18, 0.5), sin(a)).normalized(); flash = clampf(2600.0 / r, 0.25, 2.0); _thunder.append([r / 335.0, r])
	for q in _thunder.duplicate():
		q[0] -= dt; if q[0] <= 0.0: _thunder.erase(q); _boom(q[1])
func _boom(r: float) -> void:
	if DisplayServer.get_name() == "headless": return
	if _snd == null: _snd = AudioStreamPlayer.new(); add_child(_snd); _snd.stream = _rumble(); _snd.max_polyphony = 4
	_snd.volume_db = clampf(2.0 - 20.0 * log(r / 700.0) / log(10.0), -26.0, 4.0); _snd.pitch_scale = clampf(1.15 - r / 14000.0, 0.55, 1.15); _snd.play()
## Раскат грома: треск и гул с несколькими отзвуками, 5 с
static func _rumble() -> AudioStreamWAV:
	var n := 22050 * 5; var d := PackedByteArray(); d.resize(n * 2); var a := 0.0; var b := 0.0; var r := RandomNumberGenerator.new(); r.seed = 4
	for i in n:
		var t := i / 22050.0; var w := r.randf() * 2.0 - 1.0; a = lerpf(a, w, 0.035); b = lerpf(b, w, 0.25); var e := exp(-t * 1.0) + 0.8 * exp(-pow((t - 0.9) * 2.6, 2.0)) + 0.55 * exp(-pow((t - 2.1) * 2.0, 2.0)) + 0.3 * exp(-pow((t - 3.3) * 1.6, 2.0))
		d.encode_s16(i * 2, int(clampf((a * 5.5 * e + b * 0.9 * exp(-t * 7.0)) * minf(1.0, (5.0 - t) * 2.0) * 0.8, -1.0, 1.0) * 32000.0))
	var s := AudioStreamWAV.new(); s.format = AudioStreamWAV.FORMAT_16_BITS; s.mix_rate = 22050; s.data = d; return s

## Весь свет неба: числа шейдеру, яркость и цвет Солнца. Возвращает цвет дымки у горизонта (линейный).
func light(m: ShaderMaterial, sun: DirectionalLight3D, s: Vector3, dt: float) -> Vector3:
	var pre: float = NightLight.pre_sky; var T := Atmosphere.trans(300.0, s.y, haze) * Atmosphere.SUN * smoothstep(-0.018, 0.0, s.y); _dt += dt
	if _dt > 0.2 or _df == Vector3.ZERO: _dt = 0.0; _df = Atmosphere.diffuse(s, haze); var ax := Vector3(s.z, 0, -s.x).normalized() if absf(s.y) < 0.999 else Vector3.RIGHT; _hz = Atmosphere.sky(Vector3(ax.x, 0.02, ax.z).normalized(), s, haze)
	var total := T * maxf(s.y, 0.0) + _df; var oc := total * lerpf(0.30, 0.13, clampf(v[4] / 3500.0, 0.0, 1.0)); var g := (oc.x + oc.y + oc.z) / 3.0; oc = oc.lerp(Vector3(g, g, g) * Vector3(0.97, 1.0, 1.04), 0.8)      # под сплошной облачностью доходит 13–30 % света, он серый
	var nk: Vector3 = Vector3(0.62, 0.78, 1.0) * NightLight.me.sky_k(cloudy()); var mx := maxf(maxf(T.x, T.y), maxf(T.z, 1e-6))
	sun.light_energy = maxf(0.0002, mx * pre * sunlight); sun.light_color = Color(T.x / mx, T.y / mx, T.z / mx).linear_to_srgb() if s.y > -0.018 else Color(1.0, 0.6, 0.35); sun.shadow_enabled = sun.light_energy > 0.02
	var dl := T.y * maxf(s.y, 0.0); var fd := dl * (1.0 - smoothstep(0.1, 0.9, st)) / maxf(dl + _df.y, 1e-6); var h1: float = v[3] + v[4] * 0.2      # тени облаков на земле (cloud_shadow.gdshaderinc)
	RenderingServer.global_shader_parameter_set("cloud_evo", CloudField.evo); RenderingServer.global_shader_parameter_set("cloud_a", Vector4(off.x, off.y, v[0], shade_cam)); RenderingServer.global_shader_parameter_set("cloud_b", Vector4(s.x / maxf(s.y, 0.02), s.z / maxf(s.y, 0.02), h1, fd * smoothstep(0.02, 0.08, s.y)))
	lum = lerpf(dl * sunlight + _df.y, oc.y, st) * pre
	var hz := (_hz * pre + nk).lerp(oc * pre * 0.62 + nk, st); var moon_k: float = 0.25 * NightLight.me.lit() / 128000.0 if NightLight.me.dir.y > 0.0 and s.y < -0.06 else 0.0
	for q in [["scot", NightLight.me.scot], ["sun_true", s], ["gain", pre], ["haze", haze], ["night", nk], ["moon_dir", NightLight.me.dir], ["moon_k", moon_k], ["cl_map", CloudField.tex], ["cl_vol", CloudField.vol], ["cl_off", off], ["cl_evo", Vector4(CloudField.evo, boil, cos(ang) * v[8] * 34.0, sin(ang) * v[8] * 34.0)], ["cl_cov", v[0]], ["cl_base", v[3]], ["cl_thick", v[4]], ["cl_st", v[1]], ["cl_ci", v[2]],
		["st_col", oc * pre * 9.0 / 7.0 + nk], ["amb_up", _df * pre * 1.1 + nk], ["amb_dn", total * pre * 0.18], ["fogk", clampf(fog / 0.008, 0.0, 1.0)], ["fog_col", hz * 1.05], ["flash", Vector4(fdir.x, fdir.y, fdir.z, flash)]]: m.set_shader_parameter(q[0], q[1])
	var ro := hz.x * 0.06 + hz.y * 0.55 + hz.z * 0.39; return hz.lerp(Vector3(0.70, 0.94, 1.30) * ro * 0.34, NightLight.me.scot)      # дымка у горизонта ночью — того же тона, что небо
var lum := 1.0                 ## освещённость земли в единицах движка — по ней ставится экспозиция
var _dt := 0.0; var _df := Vector3.ZERO; var _hz := Vector3.ZERO

func to_dict() -> Dictionary: return {"want": want, "v": v.duplicate(), "ang": ang, "ang_to": ang_to, "off": off, "evo": CloudField.evo, "boil": boil}
func from_dict(d: Dictionary) -> void:
	if d.is_empty(): return
	want = d.want; v = d.v.duplicate(); ang = d.ang; ang_to = d.ang_to; off = d.off; CloudField.evo = d.get("evo", 0.0); boil = d.get("boil", 0.0)
