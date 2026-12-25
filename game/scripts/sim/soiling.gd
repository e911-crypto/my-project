class_name Soiling
extends Node
## Загрязнение самосвала: сколько пыли и грязи на верхних поверхностях, бортах, раме, протекторе и боковинах шин — копится по пробегу,
## пылению дороги, влажности грунта и смывается дождём. Картинку даёт шейдер soil.gdshaderinc (один проход вместо material_overlay).
## Постоянные времени — ОЦЕНКА: борта сереют за ≈ 4 ч работы, боковины шин — за ≈ 20 мин хода, протектор — за ≈ 300 м.

const SH := preload("res://shaders/soiled.gdshader")
const SH_COAT := preload("res://shaders/soiled_coat.gdshader")
const SH_GLASS := preload("res://shaders/soiled_glass.gdshader")
const E_REF := 53.0            ## выброс пыли гружёной машины на 8 м/с, г/с — к нему приведены времена

static var _mats := {}
static var _noise_ok := false

var truck: Node3D
var top := 0.0                 ## пыль на горизонтальных поверхностях, 0…1
var side := 0.0                ## пыль на бортах и задних стенках
var mud := 0.0                 ## грязь, брошенная колёсами на раму, крылья, подвеску
var wet := 0.0                 ## влажность налипшей грязи
var tread := 0.0
var wall := 0.0
var groove := 0.0              ## грунт в канавках протектора
var wash := 0.0                ## промоины после дождя
var film := PackedFloat32Array([0, 0, 0, 0, 0, 0])      ## вода на каждом колесе: 1 — только что из лужи; сохнет на ходу и на солнце
var hull := 0.0                ## дождевая вода на краске и стёклах
var _lh := -1.0
var _wi: Array[int] = []       ## номер колеса сетки _mi, −1 — не колесо
var _lf := PackedFloat32Array([-1, -1, -1, -1, -1, -1])
var _t := 0.0
var _mi: Array[MeshInstance3D] = []
var _last := PackedFloat32Array([-1, -1, -1, -1, -1, -1, -1, -1])

## Трёхмерный шум рисунка загрязнений — один на все машины
static func noise() -> void:
	if _noise_ok: return
	_noise_ok = true; var n := FastNoiseLite.new(); n.seed = 785; n.frequency = 0.05; n.fractal_octaves = 4; n.fractal_gain = 0.55
	var im: Array[Image] = n.get_seamless_image_3d(64, 64, 64, false, 0.15, true)
	for i in im: i.convert(Image.FORMAT_R8); i.generate_mipmaps()
	var all: Array[Image] = im.duplicate(); var d := 32                       # уровни уменьшения строятся вручную: Texture3D ждёт полный набор
	while d >= 1:
		for k in d: var a: Image = im[mini(63, k * 64 / d)].duplicate(); a.clear_mipmaps(); a.resize(d, d, Image.INTERPOLATE_CUBIC); all.append(a)
		d /= 2
	for i in 64: all[i] = im[i].duplicate(); all[i].clear_mipmaps()
	var t := ImageTexture3D.new(); t.create(Image.FORMAT_R8, 64, 64, 64, true, all); RenderingServer.global_shader_parameter_set("soil_noise", t); _keep = t
static var _keep: Texture3D

static func _mat(b: BaseMaterial3D, org: Vector3, wheel: bool) -> ShaderMaterial:
	var key := "%d|%s|%s" % [b.get_instance_id(), org, wheel]
	if _mats.has(key): return _mats[key]
	var glass := b.transparency != BaseMaterial3D.TRANSPARENCY_DISABLED; var m := ShaderMaterial.new(); m.shader = SH_GLASS if glass else SH_COAT if b.clearcoat_enabled else SH; m.resource_name = b.resource_name
	m.set_shader_parameter("albedo", b.albedo_color); m.set_shader_parameter("rough", b.roughness); m.set_shader_parameter("metal", b.metallic); m.set_shader_parameter("spec", b.metallic_specular)
	if b.albedo_texture != null: m.set_shader_parameter("albedo_tex", b.albedo_texture)
	if b.emission_enabled: m.set_shader_parameter("emit", b.emission * b.emission_energy_multiplier)
	m.set_shader_parameter("part_org", org); m.set_shader_parameter("wheel", 1.0 if wheel else 0.0); _mats[key] = m; return m

func _init(t: Node3D) -> void:
	truck = t; name = "Soiling"; noise()

func _ready() -> void:
	var inv := truck.global_transform.affine_inverse()
	for mi: MeshInstance3D in truck.find_children("*", "MeshInstance3D", true, false):
		if not (str(mi.name).begins_with("v2_") or str(mi.name).begins_with("far")): continue
		var wheel := false; var p: Node = mi; var wi := -1
		while p != null and p != truck:
			if p is VehicleWheel3D: wheel = true; wi = truck.wheels.find(p)
			p = p.get_parent()
		var org := Vector3.ZERO if wheel else (inv * mi.global_position).snappedf(0.001); mi.material_overlay = null
		for i in mi.mesh.get_surface_count():
			var b := mi.get_active_material(i) as BaseMaterial3D
			if b != null: mi.set_surface_override_material(i, _mat(b, org, wheel))
		_mi.append(mi); _wi.append(wi)
	age(1.2)                       # машина в работе: сутки без мойки, шины в дорожной пыли (сохранение ставит свои числа позже)
	if G.world != null and G.world.get("env_ctrl") != null and float(G.world.env_ctrl.snow_cover) > 0.2: top *= 0.15; side *= 0.5; wall *= 0.35; tread *= 0.3; _push()

## Состояние после h часов работы без мойки (сухая дорога; w — доля сырых смен)
func age(h: float, w := 0.15) -> void:
	top = 0.85 * (1.0 - exp(-h / 6.0)); side = 0.9 * (1.0 - exp(-h / 4.0)); wall = 0.85 * (1.0 - exp(-h * 3.0)); tread = 0.7 * (1.0 - exp(-h * 60.0)); mud = clampf(w * 5.0, 0.0, 1.0) * (1.0 - exp(-h / 2.0)); groove = maxf(0.35 * tread, mud * 0.8); wet = 0.0; _push()

## Пыль из воздуха: облако grams граммов рядом с машиной (разгрузка, погрузка, встречная машина) оседает на верхние поверхности и борта
func expose(grams: float) -> void:
	top = move_toward(top, 1.0, (1.0 - top) * grams / 60000.0); side = move_toward(side, 1.0, (1.0 - side) * grams / 160000.0)

func step(dt: float) -> void:
	var gw := 0.0; var rain := 0.0; var e = G.world.env_ctrl if G.world != null else null
	if e != null: gw = GroundState.get_me().wet(truck.global_position.x, truck.global_position.z) if GroundState.get_me() != null else e.ground_wet; rain = 1.0 if e.weather in ["rain", "storm"] else 0.0
	_water(dt, gw, rain, e)
	var v := absf(float(truck.speed())); var es := DustClouds.road_gps(v, truck.mass, gw) / E_REF; var ds := v * dt
	side += (1.0 - side) * es * dt / 14400.0; top += (1.0 - top) * es * dt / 21600.0; wall += (0.95 - wall) * es * dt / 1200.0
	var tg := lerpf(0.75, 0.35, gw); tread = lerpf(tread, tg, 1.0 - exp(-ds / 300.0))                                                       # протектор трётся о дорогу: быстро приходит к равновесию
	var stick := smoothstep(0.30, 0.65, gw) * (1.0 - 0.4 * smoothstep(0.85, 1.0, gw))                                                         # липнет влажный грунт: сухой осыпается, жидкий стекает
	groove += (stick - groove) * (1.0 - exp(-ds / (250.0 if stick > groove else 2500.0))); mud += (stick - mud) * (1.0 - exp(-ds * v / (60000.0 if stick > mud else 1.2e6)))
	wet = move_toward(wet, gw if mud > 0.02 else 0.0, dt / (300.0 if gw > wet else 5400.0))
	if rain > 0.0:
		var k := exp(-dt / 5400.0); top *= k; side *= k; wall *= exp(-dt / 2700.0); wash = move_toward(wash, 1.0, dt / 1800.0)
	elif es > 0.0: wash = move_toward(wash, 0.0, es * dt / 10800.0)

## Вода на колёсах. Лужа или залитая колея смачивает за пол-оборота, сырой грунт — за десятки метров, дождь — за минуты.
## Сохнет: на ходу вода сбрасывается и втирается в дорогу (≈ 500 м сухой дороги), стоя — испаряется. Постоянные — ОЦЕНКА.
func _water(dt: float, gw: float, rain: float, e) -> void:
	var gs := GroundState.get_me(); var ds := absf(float(truck.speed())) * dt; var sum := 0.0
	for i in mini(6, truck.wheels.size()):
		var c: Vector3 = (truck.wheels[i] as Node3D).global_position; var w: float = gs.wet(c.x, c.z) if gs != null else gw
		var d: float = gs.depth(c.x, c.z) if gs != null else 0.0; var tg := 1.0 if d > 0.01 else smoothstep(0.40, 0.70, w); var f: float = film[i]
		if tg > f: f += (tg - f) * (1.0 - exp(-ds / (4.0 if d > 0.01 else 20.0)))
		if rain > 0.0: f += (1.0 - f) * (1.0 - exp(-dt / 150.0))
		elif tg < f: f = tg + (f - tg) * exp(-ds / 500.0 - dt * (gs.evap(e) if gs != null and e != null else 0.3) / 900.0)
		film[i] = f; sum += f / 6.0
	hull = 1.0 - (1.0 - hull) * exp(-dt / 60.0) if rain > 0.0 else hull * exp(-dt / 700.0)      # намокает за минуту, сохнет минут за десять (ОЦЕНКА)
	var k := exp(-ds / 80.0 * smoothstep(0.5, 1.0, sum)); wall = lerpf(minf(wall, 0.18), wall, k); tread = lerpf(minf(tread, 0.15), tread, k)      # вода смывает сухую пыль с шин

func wash_down() -> void: top = 0.0; side = 0.0; mud = 0.0; wall = 0.05; groove = 0.0; wash = 0.0; tread = 0.1; _push()

func _process(dt: float) -> void:
	_t += dt
	if _t >= 0.5: step(_t); _t = 0.0; _push()

func _push() -> void:
	var a := PackedFloat32Array([top, side, mud, wet, tread, wall, groove, wash]); var ch := false
	for i in 8: ch = ch or absf(a[i] - _last[i]) > 0.003
	for i in 6: ch = ch or absf(film[i] - _lf[i]) > 0.01
	ch = ch or absf(hull - _lh) > 0.01
	if not ch: return
	_last = a; _lf = film.duplicate(); _lh = hull
	for k in _mi.size():
		var mi := _mi[k]
		if not is_instance_valid(mi): continue
		mi.set_instance_shader_parameter("soil_film", film[mini(_wi[k], 5)] if _wi[k] >= 0 else hull)
		mi.set_instance_shader_parameter("soil", Vector4(top, side, mud, wet)); mi.set_instance_shader_parameter("soil_w", Vector4(tread, wall, groove, wash))
