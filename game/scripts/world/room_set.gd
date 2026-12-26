class_name RoomSet
extends Node3D
## Обстановка помещения (assets/rooms/<имя>.scn): отделка, мебель и мелочи с заранее рассчитанным рассеянным светом.
## Свет светильников и неба складывается каждую секунду по времени суток; прямое солнце, тени от него и отражения — в реальном времени.
## Неподвижная обстановка (слой 11) берёт рассеянный свет из расчёта; людей и двери (слой 1) освещают лампы и средний свет помещения.
const LAYER := 1 << 10
const PROBE := 1 << 18              # слой самих зондов: при съёмке камера видит только их
const SMALL := 1 << 11              # мелочь: в снимки отражений не входит
const DIR := "res://assets/rooms/"
static var all: Array[RoomSet] = []
static var lazy := false              # съёмка кадров: зонды отражений снимаются только в том помещении, где камера (warm)
var L0 := 17.0                       # яркость светильников (в единицах сцены; небо в полдень ≈ 0,5–1)
var mats: Array[ShaderMaterial] = []
var dyn := {}                        # подвижные предметы: имя → сетка (поднос, обед, гастроёмкость)
var lights: Array[OmniLight3D] = []
var probes: Array[ReflectionProbe] = []
var _amb: Array[ReflectionProbe] = []
var _t := 0.0
var _sky := Vector3(-1, -1, -1)
var _shot := 0
var _cap := 1.0
var e_avg := 0.023
const LAMP_C := Vector3(1.0, 0.985, 0.95)

## Большое здание рассчитано частями: у каждой своя сцена и своя карта света, начало координат общее
const PARTS := {"abk": ["abk_1w", "abk_c", "abk_1e", "abk_2w", "abk_2e"]}
const FAR := 40.0                    # дальше зонды отражений помещения отключены (в атласе движка всего 64 места)
var zones := []

## Правка материалов готовых комнат без пересборки (значения те же, что в tools/interiors/rm_mats.py):
## экраны и подсвеченные таблички не выжигаются добела; зерно кожи мелкое, а не «камнями»
static func tune(m: ShaderMaterial) -> void:
	var n := m.resource_name
	if n.ends_with("_tv"):
		m.set_shader_parameter("glow_k", 0.05)
	elif n.ends_with("_lit"):
		m.set_shader_parameter("glow_k", 0.045)
	elif n.begins_with("leather_"):
		m.set_shader_parameter("scale", 2.5)
		m.set_shader_parameter("nk", 0.3)

static func has(name: String) -> bool:
	for p: String in PARTS.get(name, [name]): if not ResourceLoader.exists(DIR + p + ".scn"): return false
	return true
var far := FAR
static func make(name: String, parent: Node3D, pos: Vector3, rot_y := 0.0, far_probe := FAR) -> RoomSet:
	if PARTS.has(name):
		var first: RoomSet = null
		for p: String in PARTS[name]: var q := make(p, parent, pos, rot_y, far_probe); first = q if first == null else first
		return first
	var r := RoomSet.new(); r.far = far_probe; r.name = "room_" + name; r.position = pos; r.rotation.y = rot_y; parent.add_child(r); r._load(name); return r

func _load(nm: String) -> void:
	for a in OS.get_cmdline_user_args(): if a.begins_with("--seasons"): lazy = true
	var sc: Node3D = (load(DIR + nm + ".scn") as PackedScene).instantiate(); add_child(sc); all.append(self); e_avg = sc.get_meta("e_avg"); var seen := {}
	for c in sc.get_children():
		if not (c is MeshInstance3D): continue
		var mi: MeshInstance3D = c; var n := str(mi.name)
		for i in mi.mesh.get_surface_count():
			var m := mi.mesh.surface_get_material(i) as ShaderMaterial
			if m != null and not seen.has(m) and m.shader.resource_path.contains("interior"): seen[m] = true; mats.append(m); tune(m)
		if n.begins_with("подвижное_"): dyn[n.trim_prefix("подвижное_")] = mi.mesh; sc.remove_child(mi); mi.queue_free(); continue
		mi.layers = SMALL if n.contains("мелочь") else LAYER
		if n.contains("мелочь"): mi.set_meta("rt", false); mi.visibility_range_end = 32.0
		elif n.contains("мебель"): mi.visibility_range_end = 75.0
		elif n.contains("стекло"): mi.visibility_range_end = 40.0; mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	zones = sc.get_meta("zones")
	for z in zones:
		var b: Array = z.box; var lo := Vector3(b[0], b[1], b[2]); var hi := Vector3(b[3], b[4], b[5]); var c := (lo + hi) * 0.5
		for k in 2:                                                    # зеркальные отражения: снимок помещения; для людей и дверей — ещё и средний рассеянный свет
			var rp := ReflectionProbe.new(); rp.update_mode = ReflectionProbe.UPDATE_ONCE; rp.size = hi - lo + Vector3(0.3, 0.1, 0.3); rp.position = c; rp.origin_offset = Vector3(z.eye[0], z.eye[1], z.eye[2]) - c if z.has("eye") else Vector3(0, 1.75 - (c.y - lo.y), 0); rp.box_projection = true; rp.blend_distance = 0.0; rp.max_distance = 60.0; rp.enable_shadows = true; rp.layers = PROBE; rp.cull_mask = 0xFFFFF & ~SMALL
			rp.reflection_mask = (LAYER | SMALL) if k == 0 else (0xFFFFF & ~(LAYER | SMALL)); rp.ambient_mode = ReflectionProbe.AMBIENT_DISABLED if k == 0 else ReflectionProbe.AMBIENT_COLOR; probes.append(rp)
			if not lazy: add_child(rp)
			if k == 1: _amb.append(rp)
	for p in sc.get_meta("lamps"):
		var o := OmniLight3D.new(); o.set_meta("no_shadow", true); o.position = Vector3(p[0], p[1] - 0.25, p[2]); o.light_color = Color(1.0, 0.95, 0.87); o.omni_range = p[3] if p.size() > 3 else 5.0; o.omni_attenuation = 1.0; o.light_energy = p[4] if p.size() > 4 else 0.55; o.light_specular = 0.25; o.light_size = 0.3; o.light_cull_mask = 0xFFFFF & ~(LAYER | SMALL); o.shadow_enabled = false
		o.distance_fade_enabled = true; o.distance_fade_begin = minf(45.0, far * 2.0); o.distance_fade_length = minf(10.0, far); add_child(o); lights.append(o)
	_light(Vector3.ONE * 0.5)

func _exit_tree() -> void: all.erase(self)
func _zone(p: Vector3) -> int:
	var q := to_local(p)
	for i in range(0, probes.size(), 2): if AABB(probes[i].position - probes[i].size * 0.5, probes[i].size).has_point(q): return i / 2
	return -1
## Помещение, внутри которого находится точка (или null)
static func at(p: Vector3) -> RoomSet:
	for r in all:
		if r.global_position.distance_squared_to(p) > 3600.0: continue
		if r._zone(p) >= 0: return r
	return null
func _process(dt: float) -> void:
	_t -= dt
	if _t > 0.0: return
	_t = 1.0; var cam := get_viewport().get_camera_3d()
	if not lazy and cam != null:
		var q := to_local(cam.global_position)
		for rp in probes: rp.visible = ((q - rp.position).abs() - rp.size * 0.5).max(Vector3.ZERO).length() < far
	var g := get_node_or_null("/root/G"); var w = g.world if g != null else null; var s := Vector3.ONE * 0.5
	if w != null and w.env_ctrl != null: var c: Color = (w.env_ctrl.env.fog_light_color as Color).srgb_to_linear(); s = Vector3(c.r, c.g, c.b)
	if (s - _sky).length() > 0.02 * maxf(_sky.length(), 0.02): _light(s)
	_shot += 1
	if not lazy and (_shot in [2, 5] or (_shot > 5 and absf(log(maxf(s.length(), 0.01) / maxf(_cap, 0.01))) > 0.8)): _cap = s.length(); refresh()      # рассвет и сумерки: в отражениях меняются окна

## Яркость неба в окнах → рассеянный дневной свет помещения
func _light(s: Vector3) -> void:
	_sky = s; var ke := LAMP_C * L0
	for m in mats: m.set_shader_parameter("k_el", ke); m.set_shader_parameter("k_sky", s); m.set_shader_parameter("k_lamp", L0); m.set_shader_parameter("e_dyn", Vector2(e_avg * 1.05, 0.05))
	var a := ke * e_avg * 0.75 + s * 0.045
	for rp in _amb: rp.ambient_color = Color(a.x, a.y, a.z).linear_to_srgb(); rp.ambient_color_energy = 1.0
## Съёмка кадров: движок снимает зонд по одной грани за кадр — сразу снять только зонды помещения, где стоит камера (остальные выключены).
## Зонду нужно один раз попасть в поле зрения, дальше движок доснимает его сам: главный вид на это время выключен, карта теней — малая
## (144 полных кадра с тенями 8192 на вестибюль АБК — было больше получаса)
var _warm := {}
static var sun_mode := 2      # солнце в снимке отражений: 2 — с тенью, 1 — без тени, 0 — погашено (замеры скорости)
static func warm(cam: Camera3D) -> void:
	if is_instance_valid(CampRooms.inst): CampRooms.inst.flush(cam.global_position)
	var r := at(cam.global_position); if r == null: return
	r._shot = 99; var cm := cam.cull_mask; cam.cull_mask = PROBE; var xf := cam.global_transform; var suns := []; var far0 := {}; var vp := cam.get_viewport(); var t0 := Time.get_ticks_msec(); var cnt := 0
	RenderingServer.directional_shadow_atlas_set_size(2048, true)
	var sc := vp.scaling_3d_scale; vp.scaling_3d_scale = minf(sc, 0.25)      # основной вид здесь нужен только чтобы движок взялся за зонд: в мелком размере
	for l: DirectionalLight3D in cam.get_tree().root.find_children("*", "DirectionalLight3D", true, false):      # солнце в снимке — с тенями, иначе оно светит сквозь крышу
		if l.visible and l.light_energy > 0.0:
			far0[l] = [l.directional_shadow_max_distance, l.directional_shadow_mode]; l.directional_shadow_max_distance = 60.0; l.directional_shadow_mode = DirectionalLight3D.SHADOW_ORTHOGONAL      # один слой тени: четыре — вчетверо больше граней на каждую из шести сторон
			if not l.shadow_enabled: suns.append(l); l.shadow_enabled = true
			if sun_mode == 1: l.shadow_enabled = false
			if sun_mode == 0: l.visible = false
	var dim: Array[Light3D] = []      # тени ламп и фар движок строит заново для каждой из шести граней снимка — в 128 точках их не видно
	for l: Light3D in cam.get_tree().root.find_children("*", "Light3D", true, false):
		if not l is DirectionalLight3D and l.shadow_enabled: dim.append(l); l.shadow_enabled = false
	print("ОТРАЖЕНИЯ: ламп с тенями погашено на время снимка ", dim.size(), ", видимых ", dim.filter(func(l: Light3D) -> bool: return l.is_visible_in_tree()).map(func(l: Light3D) -> String: return str(l.get_path()).right(60)).slice(0, 12))
	var here := r._zone(xf.origin); var shut: bool = here >= 0 and r.zones[here].get("closed", false)
	for o in all:                                                      # все зоны помещения: через проёмы видны и соседние; закрытые комнаты — только если камера в них
		if o.global_position != r.global_position: continue
		for i in range(0, o.probes.size(), 2):
			var own := o == r and i / 2 == here; var z: Dictionary = o.zones[i / 2]
			if o._warm.has(i) or (not own and (shut or z.get("closed", false) or o.probes[i].size.x * o.probes[i].size.z < 12.0 or absf(o.probes[i].position.y - r.probes[maxi(here, 0) * 2].position.y) > 2.0 and PARTS.values().any(func(p: Array) -> bool: return str(o.name).trim_prefix("room_") in p))): continue
			o._warm[i] = true
			for k in (2 if own else 1):      # второй снимок — свет для людей, нужен только в своей комнате
				var rp: ReflectionProbe = o.probes[i + k]; if rp.get_parent() == null: o.add_child(rp)
				var cl := rp.cull_mask; var cut: bool = int(G.world.args.get("cull", "1")) > 0      # в снимок отражений идёт только видимое из его точки
				if cut:
					await ShotCull.aim_probe(G.world, rp, cl); rp.cull_mask = ShotCull.PRB
					for l: DirectionalLight3D in far0: l.shadow_caster_mask = ShotCull.PCAST
				cam.look_at(rp.global_position + Vector3(0.01, 0.0, 0.02))      # движок берётся за зонд, попавший в поле зрения
				var own_gd := OS.get_environment("KADR") == "1"      # своя сборка движка: первый проход только заказывает конвейеры — все собираются разом
				for step in ([1, 0] if own_gd else [0]):
					if own_gd: OS.set_environment("KADR_SKIP", str(step)); rp.max_distance = 60.0 + 0.01 * (step + 1)
					for q in 2: await RenderingServer.frame_post_draw
					vp.disable_3d = true
					for q in (6 if step == 1 else 18): await RenderingServer.frame_post_draw
					vp.disable_3d = false
				cnt += 1; print("снимок отражений: ", o.name, " зона ", i / 2, " · ", Time.get_ticks_msec() - t0, " мс")
				if cut:
					for l: DirectionalLight3D in far0: l.shadow_caster_mask = 0xFFFFFFFF
	for l: DirectionalLight3D in far0: l.visible = true; l.shadow_enabled = true
	for l in suns: l.shadow_enabled = false
	for l: Light3D in dim: l.shadow_enabled = true
	for l in far0: l.directional_shadow_max_distance = far0[l][0]; l.directional_shadow_mode = far0[l][1]
	RenderingServer.directional_shadow_atlas_set_size(int(ProjectSettings.get_setting("rendering/lights_and_shadows/directional_shadow/size", 8192)), true)
	vp.scaling_3d_scale = sc
	cam.global_transform = xf; cam.cull_mask = cm; print("ОТРАЖЕНИЯ помещения: снимков ", cnt, " за ", Time.get_ticks_msec() - t0, " мс")
func refresh() -> void:
	for rp in probes: rp.max_distance = 60.0 + randf() * 0.01
