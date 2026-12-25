class_name GroundState
extends Node3D
## Вода на земле (docs/WORLD_PHYSICS.md: дождь, лужи, грязь, лёд). Лужа — это впадина настоящего рельефа: объём чаши, площадь водосбора и баланс
## «сток дождя и талого снега − впитывание − испарение» в мм/ч. Лишняя вода переливается через край. Уровень — по объёму, кромка — там, где он пересекает землю.
## Меняется рельеф (навал, нож, взрыв) — чаши пересчитываются, вода остаётся в мире. Мороз наращивает лёд (формула Стефана), тепло его топит.
## Сцепление — своё под каждым колесом: по покрытию, сырости, воде, снегу и льду. ОЦЕНКА: силы дождя, доли стока и впитывания — данных участка нет.

const RES := 2.0
const TL := 64                 # клеток на сторону плитки (128 м)
const PAD := 8
const WN := 256                # окно для шейдера, клеток (512 м)
const SWE := 60.0              # запас воды в полном снежном покрове, мм — ОЦЕНКА
## покрытие: сток 0…1; впитывание стоячей воды, мм/ч; сцепление сухое, мокрое.
## Сцепление шин — таблица Komatsu (Specifications & Application Handbook, раздел «Production», пневматические шины): сухой щебень 0,70, мокрый 0,65,
## сухая грунтовая дорога 0,60, сухой грунт 0,55, мокрый 0,45, рыхлый сухой 0,40, рыхлый гравий 0,36, песок 0,27, грязь 0,25, укатанный снег 0,20, лёд 0,12.
## Какая строка таблицы подходит какому покрытию карьера — ОЦЕНКА.
const KIND := {"road": [0.70, 1.0, 0.60, 0.45], "pit": [0.60, 0.5, 0.60, 0.45], "bench": [0.55, 2.0, 0.60, 0.45], "dump": [0.25, 15.0, 0.40, 0.25], "steppe": [0.15, 3.0, 0.55, 0.25], "waste": [0.30, 6.0, 0.40, 0.25]}
const MU_SNOW := 0.20
const MU_ICE := 0.12

class Basin:
	var cells: PackedInt32Array      # клетки чаши и кромка вокруг (номера карты высот)
	var bed: PackedFloat32Array      # их высоты, м, по возрастанию
	var wet := 0                     # сколько из них — чаша (без кромки)
	var vmax := 0.0; var catch := 0.0; var spill := 0.0
	var vol := 0.0; var ice := 0.0; var lvl := -1.0e9; var area := 0.0; var kind := "steppe"
	var near_: float = -1.0      # ливнёвка рядом: сколько воды уводит решётка, мм/ч; −1 — ещё не искали

static var me: GroundState = null
static func get_me() -> GroundState: return me if me != null and is_instance_valid(me) else null

var T: Terrain
var tiles := {}                # Vector2i → Array[Basin]
var deep := {}                 # клетка → уровень воды минус земля, м (со знаком: на кромке — меньше нуля)
var lev := {}                  # клетка → высота зеркала воды, м
var damp := {}                 # клетка → местная сырость (полив, вода с колёс)
var pond := 0.0                # вода в колеях и мелких ямках, м
var _stale := {}
var _busy := false
var _res: Array = []
var _snow := -1.0
var _min := -1.0
var _keep: Array = []          # вода из сохранения: [x, z, объём, лёд]
var _tex: ImageTexture
var _win := Vector2(1e9, 1e9)
var _dirty := true
var _t := 0.0
var _drops: GPUParticles3D
var _mist: GPUParticles3D      # водяная взвесь и рваные лоскуты воды из-под шины

## Пятно брызг: рваная плёнка с каплями по краю
static func _splat() -> ImageTexture:
	var n := FastNoiseLite.new(); n.seed = 7; n.frequency = 0.055; n.fractal_octaves = 4; var im := Image.create(96, 96, true, Image.FORMAT_RGBA8)
	for j in 96: for i in 96: var r := Vector2(i - 47.5, j - 47.5).length() / 47.5; im.set_pixel(i, j, Color(1, 1, 1, clampf((n.get_noise_2d(i, j) * 1.7 + 0.62 - r * 1.05) * 2.4, 0.0, 1.0) * smoothstep(1.0, 0.75, r)))
	im.generate_mipmaps(); return ImageTexture.create_from_image(im)
var _sum := PackedFloat64Array([0, 0, 0, 0, 0])
var _seen := {}
var _q: Array = []
var splashed := 0.0            # выплеснуто колёсами за сеанс, м³
var _task := -1

func _init() -> void: me = self; name = "GroundState"

func _ready() -> void:
	T = get_parent() as Terrain; _tex = ImageTexture.create_from_image(Image.create(WN, WN, false, Image.FORMAT_RGF))
	if DisplayServer.get_name() != "headless": RenderingServer.global_shader_parameter_set("water_map", _tex); RenderingServer.global_shader_parameter_set("water_win", Vector4.ZERO)
	_drops = GPUParticles3D.new(); _drops.amount = 9000; _drops.lifetime = 1.1; _drops.local_coords = false; _drops.visibility_aabb = AABB(Vector3(-2000, -400, -2000), Vector3(4000, 1200, 4000)); _drops.emitting = false
	var pm := ParticleProcessMaterial.new(); pm.gravity = Vector3(0, -9.81, 0); pm.scale_min = 0.5; pm.scale_max = 1.6; pm.damping_min = 0.4; pm.damping_max = 1.2; pm.particle_flag_align_y = true; _drops.process_material = pm
	var q := QuadMesh.new(); q.size = Vector2(0.022, 0.085); var m := StandardMaterial3D.new(); m.billboard_mode = BaseMaterial3D.BILLBOARD_DISABLED; m.cull_mode = BaseMaterial3D.CULL_DISABLED; m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA; m.albedo_color = Color(0.80, 0.78, 0.74, 0.62); m.roughness = 1.0; m.backlight_enabled = true; m.backlight = Color(0.5, 0.5, 0.48); q.material = m      # капля светится небом насквозь — светлее воды в луже
	_drops.draw_pass_1 = q; _drops.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF; add_child(_drops)
	_mist = GPUParticles3D.new(); _mist.amount = 3000; _mist.lifetime = 0.75; _mist.local_coords = false; _mist.visibility_aabb = _drops.visibility_aabb; _mist.emitting = false; _mist.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	var pq := ParticleProcessMaterial.new(); pq.gravity = Vector3(0, -7.5, 0); pq.scale_min = 0.6; pq.scale_max = 1.5; pq.damping_min = 1.0; pq.damping_max = 3.0; pq.angle_min = -180.0; pq.angle_max = 180.0
	var cv := Curve.new(); cv.add_point(Vector2(0, 0.35)); cv.add_point(Vector2(1, 1.0)); var ct := CurveTexture.new(); ct.curve = cv; pq.scale_curve = ct; var gr := Gradient.new(); gr.set_color(0, Color(1, 1, 1, 0.9)); gr.set_color(1, Color(1, 1, 1, 0.0)); var gt := GradientTexture1D.new(); gt.gradient = gr; pq.color_ramp = gt; _mist.process_material = pq
	var q2 := QuadMesh.new(); q2.size = Vector2(0.42, 0.42); var m2 := StandardMaterial3D.new(); m2.billboard_mode = BaseMaterial3D.BILLBOARD_PARTICLES; m2.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA; m2.vertex_color_use_as_albedo = true; m2.albedo_color = Color(0.62, 0.58, 0.52, 0.55); m2.albedo_texture = _splat(); m2.roughness = 1.0; m2.backlight_enabled = true; m2.backlight = Color(0.35, 0.34, 0.32); q2.material = m2
	_mist.draw_pass_1 = q2; add_child(_mist)

# ================= чаши рельефа =================
## Чаши одной плитки: заливка рельефа до уровня перелива (Planchon — Darboux), связные впадины, водосбор — по наибольшему уклону. Работает в отдельном потоке
static func find(h: PackedFloat32Array, n: int, tx: int, tz: int) -> Array:
	var S := TL + 2 * PAD; var z := PackedFloat32Array(); z.resize(S * S); var x0 := tx * TL - PAD; var z0 := tz * TL - PAD
	for j in S: for i in S: z[j * S + i] = h[clampi(z0 + j, 0, n - 1) * n + clampi(x0 + i, 0, n - 1)]
	var w := PackedFloat32Array(); w.resize(S * S); w.fill(1.0e9); var nb := PackedInt32Array([-1, 1, -S, S, -S - 1, -S + 1, S - 1, S + 1])
	for i in S: w[i] = z[i]; w[(S - 1) * S + i] = z[(S - 1) * S + i]; w[i * S] = z[i * S]; w[i * S + S - 1] = z[i * S + S - 1]
	for it in 60:
		var ch := false
		for a in range(1, S - 1):
			var j := a if it % 2 == 0 else S - 1 - a
			for b in range(1, S - 1):
				var c := j * S + (b if (it >> 1) % 2 == 0 else S - 1 - b); var wc := w[c]; var zc := z[c]; if wc <= zc: continue
				var lo := wc
				for d in nb: lo = minf(lo, w[c + d])
				lo = maxf(lo, zc); if lo < wc: w[c] = lo; ch = true
		if not ch: break
	var lab := PackedInt32Array(); lab.resize(S * S); lab.fill(-1); var comps: Array = []
	for c in S * S:
		if lab[c] >= 0 or w[c] - z[c] < 0.015: continue
		var id := comps.size(); var q := PackedInt32Array([c]); lab[c] = id; var p := 0
		while p < q.size():
			var e := q[p]; p += 1; var ex := e % S; var ey := e / S
			for v in 4:
				var f := e + nb[v]; if (v == 0 and ex == 0) or (v == 1 and ex == S - 1) or f < 0 or f >= S * S: continue
				if lab[f] < 0 and w[f] - z[f] >= 0.015 and absf(w[f] - w[e]) < 0.002: lab[f] = id; q.append(f)
		comps.append(q)
	var cnt := PackedInt32Array(); cnt.resize(comps.size()); var own := PackedInt32Array(); own.resize(S * S); own.fill(-2)
	for c in S * S:
		var path := PackedInt32Array(); var e := c; var r := -1
		while true:
			if lab[e] >= 0: r = lab[e]; break
			if own[e] != -2: r = own[e]; break
			var ex := e % S; var ey := e / S; if ex == 0 or ey == 0 or ex == S - 1 or ey == S - 1: break
			path.append(e); var best := -1; var bs := 1.0e-5
			for v in 8: var s := (w[e] - w[e + nb[v]]) * (1.0 if v < 4 else 0.7071); if s > bs: bs = s; best = e + nb[v]
			if best < 0: break
			e = best
		for g in path: own[g] = r
		if r >= 0: cnt[r] += 1
	var out: Array = []
	for id in comps.size():
		var q: PackedInt32Array = comps[id]; var mn := q[0]; for c in q: if z[c] < z[mn]: mn = c
		var mx := mn % S; var my := mn / S; if mx < PAD or my < PAD or mx >= S - PAD or my >= S - PAD or q.size() < 2: continue      # чаша принадлежит плитке, где её дно
		var B := Basin.new(); B.spill = w[mn]; B.catch = cnt[id] * RES * RES; var it2: Array = []; var ring := {}
		for c in q: it2.append([z[c], c]); B.vmax += maxf(0.0, B.spill - z[c]) * RES * RES
		it2.sort_custom(func(a, b): return a[0] < b[0]); B.wet = it2.size()
		for c in q:
			var ex := c % S; var ey := c / S; if ex == 0 or ey == 0 or ex == S - 1 or ey == S - 1: continue
			for d in nb: if lab[c + d] != id: ring[c + d] = true
		for c in ring: it2.append([z[c], c])
		for e in it2: B.bed.append(e[0]); B.cells.append(clampi(z0 + int(e[1]) / S, 0, n - 1) * n + clampi(x0 + int(e[1]) % S, 0, n - 1))
		if B.vmax > 0.08: out.append(B)
	return out

## Рельеф изменён — плитки, задетые правкой, пересчитать
func changed(b: Rect2) -> void:
	for j in range(int((b.position.y + 1000.0) / 128.0 - 0.13), int((b.end.y + 1000.0) / 128.0 + 0.13) + 1): for i in range(int((b.position.x + 1000.0) / 128.0 - 0.13), int((b.end.x + 1000.0) / 128.0 + 0.13) + 1): if tiles.has(Vector2i(i, j)): _stale[Vector2i(i, j)] = true

func want(p: Vector3, r := 0.0) -> void:
	for d in ([Vector2.ZERO] if r <= 0.0 else [Vector2.ZERO, Vector2(r, 0), Vector2(-r, 0), Vector2(0, r), Vector2(0, -r), Vector2(r, r), Vector2(-r, r), Vector2(r, -r), Vector2(-r, -r)]):
		var k := Vector2i(int((p.x + d.x + 1000.0) / 128.0), int((p.z + d.y + 1000.0) / 128.0)); if k.x < 0 or k.y < 0 or k.x > 15 or k.y > 15: continue
		if not tiles.has(k): _stale[k] = true

func _pump() -> void:
	if not _res.is_empty():
		var r: Array = _res.pop_front(); _busy = false; _accept(r[0], r[1])
	if _busy or _stale.is_empty(): return
	var key: Vector2i = _stale.keys()[0]; _stale.erase(key); _busy = true; var h := T.h; var n := T.n
	if _task >= 0: WorkerThreadPool.wait_for_task_completion(_task)
	_task = WorkerThreadPool.add_task(func() -> void: var L := GroundState.find(h, n, key.x, key.y); _done.call_deferred(key, L))
func _exit_tree() -> void: if _task >= 0: WorkerThreadPool.wait_for_task_completion(_task); _task = -1
func _done(key: Vector2i, L: Array) -> void: _res.append([key, L])

## Чужие чаши (зумпф и пруд, PitDrain): объём и уровень ведёт хозяин, здесь — только показ, колёса и лёд
var own := {}                  # клетка → Basin
func adopt(b: Basin) -> void:
	for i in b.wet: own[b.cells[i]] = b
	for key in tiles: tiles[key] = tiles[key].filter(func(o: Basin) -> bool: return not own.has(o.cells[0]))
func drop(b: Basin) -> void:
	for i in b.wet: own.erase(b.cells[i])
func _accept(key: Vector2i, L: Array) -> void:
	if not own.is_empty(): L = L.filter(func(o: Basin) -> bool: return not own.has(o.cells[0]))
	var old: Array = tiles.get(key, []); tiles[key] = L; var at := {}
	for b: Basin in L:
		b.kind = kind_at(_x(b.cells[0]), _z(b.cells[0])); b.catch = maxf(b.catch, b.wet * 4.0); for i in b.wet: at[b.cells[i]] = b
	for o: Basin in old:                                          # вода из прежних чаш переходит в те, что оказались на их месте
		for i in o.cells.size(): deep.erase(o.cells[i]); lev.erase(o.cells[i])
		if o.vol <= 0.0: continue
		var sh := {}; for i in o.wet: var b = at.get(o.cells[i]); if b != null: sh[b] = sh.get(b, 0) + 1
		var tot := 0; for b in sh: tot += sh[b]
		for b in sh: b.vol = minf(b.vmax, b.vol + o.vol * float(sh[b]) / tot); b.ice = maxf(b.ice, o.ice)
	for i in range(_keep.size() - 1, -1, -1):
		var q: Array = _keep[i]; if Vector2i(int((q[0] + 1000.0) / 128.0), int((q[1] + 1000.0) / 128.0)) != key: continue
		var b = at.get(_kn(q[0], q[1])); if b != null: b.vol = minf(b.vmax, q[2]); b.ice = q[3]
		_keep.remove_at(i)
	for b: Basin in L: _level(b)

func _x(k: int) -> float: return (k % T.n) * RES - 1000.0
func _z(k: int) -> float: return int(k / T.n) * RES - 1000.0
func _kn(x: float, z: float) -> int: return clampi(roundi((z + 1000.0) / RES), 0, T.n - 1) * T.n + clampi(roundi((x + 1000.0) / RES), 0, T.n - 1)

## Уровень по объёму: клетки по возрастанию высоты затапливаются одна за другой
func _level(b: Basin) -> void:
	if b.vol < 0.002: if b.lvl > -1.0e8: b.lvl = -1.0e9; b.area = 0.0; _dirty = true; for k in b.cells: deep.erase(k); lev.erase(k)
	if b.vol < 0.002: return
	var left := b.vol / (RES * RES); var L := b.bed[0]; var m := 1
	while m < b.wet and left > (b.bed[m] - L) * m: left -= (b.bed[m] - L) * m; L = b.bed[m]; m += 1
	L = minf(L + left / m, b.spill); if absf(L - b.lvl) < 0.0005: return
	b.lvl = L; b.area = m * RES * RES; _dirty = true
	for i in b.cells.size(): deep[b.cells[i]] = maxf(L - b.bed[i], -0.6); lev[b.cells[i]] = L

# ================= баланс воды =================
func evap(e) -> float: return (0.02 + 0.016 * maxf(e.temp, 0.0) * (0.25 + 0.75 * e.daylight)) * (0.7 + 0.06 * (e.wind as Vector3).length()) * (0.25 if e.weather in ["rain", "storm", "fog", "snow", "blizzard"] else 1.0)      # мм/ч: ясный летний день ≈ 6…8 мм/сут

func step(hours: float, all := true) -> void:
	var e = G.world.env_ctrl; if e == null or hours <= 0.0: return
	if _snow < 0.0: _snow = e.snow_cover
	if e.wet_fixed >= 0.0:                                         # отладка (--wet): сырость задана — воды столько же
		pond = clampf((e.wet_fixed - 0.35) * 0.09, 0.0, 0.055)
		for key in tiles: for b: Basin in tiles[key]: b.vol = b.vmax * smoothstep(0.4, 1.0, e.wet_fixed) * float(KIND[b.kind][0]) / 0.7; _level(b)
		return
	var melt := maxf(0.0, _snow - e.snow_cover) * SWE; _snow = e.snow_cover                     # мм талой воды за шаг
	var inp := WeatherFront.me.rain * hours + melt; var ev := evap(e) * hours; var warm: float = clampf(e.temp / 2.0 + 0.5, 0.0, 1.0)
	pond = clampf(pond + (inp * 6.0 - (4.0 * warm + evap(e)) * hours) * 0.001, 0.0, 0.055)      # в колею стекает с полосы вшестеро шире её
	_sum[0] += inp; _sum[1] += warm * hours; _sum[2] += ev; _sum[3] += maxf(0.0, -e.temp) * hours; _sum[4] += maxf(0.0, e.temp) * hours
	if all: for key in tiles: _tile_step(key)
	for k in damp.keys(): damp[k] -= (0.10 + evap(e) * 0.6) * hours * 2.0; if damp[k] <= 0.01: damp.erase(k); _dirty = true

## Одна плитка: всё, что накопилось с её прошлого расчёта (дождь мм, часы впитывания, испарение мм, градусо-часы мороза и тепла)
func _tile_step(key: Vector2i) -> void:
	var was: PackedFloat64Array = _seen.get(key, _sum); _seen[key] = _sum.duplicate(); var inp := _sum[0] - was[0]; var wh := _sum[1] - was[1]; var ev := _sum[2] - was[2]; var fz := _sum[3] - was[3]; var th := _sum[4] - was[4]
	for b: Basin in tiles[key]:
			var k: Array = KIND[b.kind]; if inp <= 0.0 and b.vol <= 0.0: continue
			b.vol = clampf(b.vol + (inp * float(k[0]) * b.catch - (float(k[1]) * wh + (ev if b.ice < 0.002 else 0.0)) * b.area) * 0.001, 0.0, b.vmax)
			if fz > 0.0 and b.vol > 0.0: b.ice = minf(sqrt(b.ice * b.ice + 2.0 * 2.2 * fz * 3600.0 / (917.0 * 334000.0)), maxf(0.0, b.lvl - b.bed[0]))      # Стефан: лёд растёт тем медленнее, чем толще
			if th > 0.0 and b.ice > 0.0: b.ice = maxf(0.0, b.ice - 0.0004 * th)
			if b.near_ < 0.0 and StormDrains.me != null:
				b.near_ = StormDrains.drain(_x(b.cells[0]), _z(b.cells[0]))
			if b.near_ > 0.0 and b.ice < 0.002:      # решётка забирает воду, пока лужа выше её края
				b.vol = maxf(0.0, b.vol - b.near_ * wh * b.area * 0.001)
			_level(b)

## Сдвинуть часы воды сразу на несколько часов (проверка, прокрутка времени)
func skip(hours: float) -> void:
	for i in int(ceil(hours / 0.1)): step(minf(0.1, hours))

func _process(dt: float) -> void:
	_t += dt; _pump()
	if not tiles.is_empty():                                       # за кадр — по чуть-чуть: вся карта обходится за несколько секунд, вода не теряется
		if _q.is_empty(): _q = tiles.keys()
		var t0 := Time.get_ticks_usec(); while not _q.is_empty() and Time.get_ticks_usec() - t0 < 700: var key = _q.pop_back(); if tiles.has(key): _tile_step(key)
	if _t < 0.5:                                                   # камера перескочила (перелёт, съёмка мест) — окно воды сразу, не ждёт полсекунды: понтон насосной висел над сухим дном
		var c0 := get_viewport().get_camera_3d(); if c0 != null and G.world != null and _far(c0.global_position) and DisplayServer.get_name() != "headless": want(c0.global_position, 128.0); _window(c0.global_position)
		return
	var d := _t; _t = 0.0; if G.world == null: return
	if _min < 0.0: _min = G.minutes
	var hours := clampf((G.minutes - _min) / 60.0, 0.0, 2.0); _min = G.minutes; step(hours, false)
	var cam := get_viewport().get_camera_3d(); if cam != null: want(cam.global_position, 128.0)
	for v in G.world.vehicles: if is_instance_valid(v): want(v.global_position)
	RenderingServer.global_shader_parameter_set("ground_pond", pond); if cam != null and DisplayServer.get_name() != "headless": _window(cam.global_position)

func _far(c: Vector3) -> bool: return Vector2(floorf(c.x / 64.0) * 64.0 - 224.0, floorf(c.z / 64.0) * 64.0 - 224.0) != _win
func _window(c: Vector3) -> void:
	var o := Vector2(floorf(c.x / 64.0) * 64.0 - 224.0, floorf(c.z / 64.0) * 64.0 - 224.0); if o == _win and not _dirty: return
	_win = o; _dirty = false; var a := PackedFloat32Array(); a.resize(WN * WN * 2); var i0 := int((o.x + 1000.0) / RES); var j0 := int((o.y + 1000.0) / RES); a.fill(-1000.0); for i in WN * WN: a[i * 2 + 1] = 0.0
	for k in lev: var i: int = k % T.n - i0; var j: int = k / T.n - j0; if i >= 0 and j >= 0 and i < WN and j < WN: a[(j * WN + i) * 2] = lev[k]
	for k in damp: var i: int = k % T.n - i0; var j: int = k / T.n - j0; if i >= 0 and j >= 0 and i < WN and j < WN: a[(j * WN + i) * 2 + 1] = damp[k]
	for k in lev: if own.has(k) and lev[k] - T.h[k] > -0.25: var i: int = k % T.n - i0; var j: int = k / T.n - j0; if i >= 0 and j >= 0 and i < WN and j < WN: a[(j * WN + i) * 2 + 1] = 2.0      # зумпф и пруд: воду рисует своя поверхность (pool_water.gdshader), здесь — сырой берег
	_tex.update(Image.create_from_data(WN, WN, false, Image.FORMAT_RGF, a.to_byte_array())); RenderingServer.global_shader_parameter_set("water_win", Vector4(o.x - 1.0, o.y - 1.0, WN * RES, 1.0))

# ================= что под колесом =================
func kind_at(x: float, z: float) -> String:
	for P in Layout.PAVED: if x > P[0] and x < P[2] and z > P[1] and z < P[3]: return "road"
	if G.world.roads != null and G.world.roads.lift_at(x, z) > 0.0: return "road"
	return ["steppe", "pit", "bench", "bench", "dump", "waste"][clampi(T.zone_at(x, z), 0, 5)]

## Глубина воды над землёй, м (0 — сухо)
func depth(x: float, z: float) -> float:
	if deep.is_empty(): return 0.0
	var gx := (x + 1000.0) / RES; var gz := (z + 1000.0) / RES; var i := int(gx); var j := int(gz); var u := gx - i; var v := gz - j; var n := T.n; var k := j * n + i
	var a: float = deep.get(k, -0.6); var b: float = deep.get(k + 1, -0.6); var c: float = deep.get(k + n, -0.6); var d: float = deep.get(k + n + 1, -0.6); if maxf(maxf(a, b), maxf(c, d)) <= 0.0: return 0.0
	return maxf(0.0, lerpf(lerpf(a, b, u), lerpf(c, d, u), v) - (G.world.roads.lift_at(x, z) if G.world.roads != null else 0.0))

func basin(x: float, z: float) -> Basin:
	var k := _kn(x, z); if own.has(k): return own[k] if (own[k] as Basin).vol > 0.0 and deep.get(k, -1.0) > 0.0 else null
	for b: Basin in tiles.get(Vector2i(int((x + 1000.0) / 128.0), int((z + 1000.0) / 128.0)), []): if b.vol > 0.0 and b.cells.has(k): return b
	return null

func wet(x: float, z: float) -> float:
	var e = G.world.env_ctrl; var w: float = (e.ground_wet if e != null else 0.0) + float(damp.get(_kn(x, z), 0.0)); return 1.0 if depth(x, z) > 0.005 else clampf(w, 0.0, 1.0)

func mu(x: float, z: float) -> float:
	var e = G.world.env_ctrl; if e == null: return 0.65
	var k: Array = KIND[kind_at(x, z)]; var w := wet(x, z); var d := depth(x, z); var m := lerpf(k[2], k[3], smoothstep(0.05, 0.7, w)); if d > 0.02: m *= 0.92
	var fr: float = clampf(-e.temp / 2.0, 0.0, 1.0); if fr > 0.0: m = lerpf(m, MU_SNOW, smoothstep(0.004, 0.03, SnowField.me.at(x, z)) if SnowField.get_me() != null else clampf(e.snow_cover * 1.4, 0.0, 1.0)); m = lerpf(m, MU_ICE, SnowField.me.glaze * (1.0 - 0.6 * smoothstep(0.01, 0.06, SnowField.me.at(x, z))) if SnowField.get_me() != null else 0.0); m = lerpf(m, MU_ICE, fr * smoothstep(0.35, 0.9, w if d <= 0.0 else 1.0))      # мокрое на морозе — гололёд
	elif e.snow_cover > 0.05: m = lerpf(m, 0.28, clampf(e.snow_cover, 0.0, 1.0))              # мокрый снег
	return m

## Колесо едет по луже: брызги, вода выплёскивается и уносится протектором, за лужей остаётся мокрый след. Возвращает глубину, м
func wheel(p: Vector3, v: Vector3, w: float, ds: float) -> float:
	var d := depth(p.x, p.z); var sp := Vector2(v.x, v.z).length(); if d < 0.004:
		if pond > 0.02 and sp > 1.0 and SoilField.get_me() != null and SoilField.get_me().height(p.x, p.z) < -0.03: d = pond * 0.5
		else: return 0.0
	if sp < 0.3 or G.world.env_ctrl.temp < -2.0: return d
	var b := basin(p.x, p.z); if b != null: var q := minf(b.vol, w * minf(d, 0.15) * ds * clampf(sp / 12.0, 0.02, 0.5)); b.vol -= q; splashed += q
	var f := v.normalized(); var k := _kn(p.x + f.x * 5.0, p.z + f.z * 5.0); damp[k] = minf(1.0, float(damp.get(k, 0.0)) + 0.25); _dirty = true
	if RenderingServer.render_loop_enabled and not get_viewport().disable_3d:
		var r := Vector3(-f.z, 0, f.x)
		if d > 0.02 and randf() < sp * minf(d, 0.15) * 1.8:
			var s2 := -1.0 if randf() < 0.5 else 1.0; var a2 := randf_range(0.35, 1.0)
			_mist.emit_particle(Transform3D(Basis(), p + r * s2 * w * 0.5 + f * randf_range(-0.4, 0.5) + Vector3(0, 0.10, 0)), r * s2 * sp * a2 * 0.42 + f * sp * randf_range(0.15, 0.5) + Vector3(0, sp * a2 * randf_range(0.22, 0.45), 0), Color.WHITE, Color.WHITE, GPUParticles3D.EMIT_FLAG_POSITION | GPUParticles3D.EMIT_FLAG_VELOCITY)
		for i in int(clampf(sp * minf(d, 0.12) * 40.0, 2.0, 26.0)):
			var s := -1.0 if randf() < 0.5 else 1.0; var a := randf_range(0.25, 1.0)
			_drops.emit_particle(Transform3D(Basis(), p + r * s * w * randf_range(0.35, 0.6) + Vector3(0, 0.03, 0)), r * s * sp * a * 0.55 + f * sp * randf_range(0.1, 0.5) + Vector3(0, sp * a * randf_range(0.25, 0.6), 0), Color.WHITE, Color.WHITE, GPUParticles3D.EMIT_FLAG_POSITION | GPUParticles3D.EMIT_FLAG_VELOCITY)
	return d

## Вода срывается с мокрого протектора: капля уходит по касательной от точки за пятном контакта; стоя — редко капает с грунтозацепов.
## hub — центр колеса, v — скорость машины, R — радиус, w — ширина шины, f01 — вода на колесе (Soiling.film)
func fling(hub: Vector3, v: Vector3, R: float, w: float, f01: float, dt: float) -> void:
	if f01 < 0.3 or G.world.env_ctrl.temp < -2.0 or not RenderingServer.render_loop_enabled or get_viewport().disable_3d: return
	var cam := get_viewport().get_camera_3d(); if not MachineTracks.everywhere and (cam == null or cam.global_position.distance_squared_to(hub) > 14400.0): return
	var h := Vector3(v.x, 0, v.z); var sp := h.length(); if sp > 1.5 and randf() < sp * w * 1.6 * (f01 - 0.3) * dt * 5.0:      # водяная пыль висит за мокрой шиной
		var hb := h / sp; _mist.emit_particle(Transform3D(Basis(), hub - hb * R * randf_range(0.5, 1.0) + Vector3(0, randf_range(-0.8, 0.1) * R, 0)), h * randf_range(0.25, 0.6) + Vector3(randf_range(-0.6, 0.6), sp * randf_range(0.08, 0.30), randf_range(-0.6, 0.6)), Color.WHITE, Color.WHITE, GPUParticles3D.EMIT_FLAG_POSITION | GPUParticles3D.EMIT_FLAG_VELOCITY)
	var n := (6.0 + 60.0 * sp) * (f01 - 0.3) / 0.7 * dt; var k := int(n) + (1 if randf() < fmod(n, 1.0) else 0); if k == 0: return
	var f := h / sp if sp > 0.2 else Vector3(1, 0, 0); var r := Vector3(-f.z, 0, f.x)
	for i in k:
		var a := 0.12 + 1.5 * pow(randf(), 1.8) if sp > 0.6 else randf_range(-0.35, 0.35); var o := hub - f * sin(a) * R - Vector3(0, cos(a) * R, 0) + r * randf_range(-0.5, 0.5) * w
		_drops.emit_particle(Transform3D(Basis(), o), (h * (1.0 - cos(a)) + Vector3(0, sp * sin(a), 0)) * randf_range(0.75, 1.0) + r * randf_range(-0.25, 0.25) * (0.2 + sp * 0.3), Color.WHITE, Color.WHITE, GPUParticles3D.EMIT_FLAG_POSITION | GPUParticles3D.EMIT_FLAG_VELOCITY)

# ================= хранение =================
func to_dict() -> Dictionary:
	var L := []; for key in tiles: for b: Basin in tiles[key]: if b.vol > 0.0: L.append([_x(b.cells[0]), _z(b.cells[0]), b.vol, b.ice])
	return {"pond": pond, "w": L + _keep, "damp": damp}
func from_dict(d: Dictionary) -> void:
	pond = d.get("pond", 0.0); damp = d.get("damp", {}); _keep = d.get("w", []).duplicate(true); _dirty = true
	for q in _keep: want(Vector3(q[0], 0, q[1]))
func volume() -> float:
	var s := 0.0; for key in tiles: for b: Basin in tiles[key]: s += b.vol
	for q in _keep: s += q[2]
	return s
