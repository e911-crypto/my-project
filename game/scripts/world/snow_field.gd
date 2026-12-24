class_name SnowField
extends Node
## Снег как слой с толщиной (docs/WINTER.md): ровный покров, сугробы по ветру, голые гребни, расчищенные дороги с валами по краям, гололедица.
## Сугроб: ветер несёт снег, за препятствием он ложится до поверхности, которая падает от гребня примерно 1:6 (равновесный намёт, Р. Таблер), гуще всего —
## сразу за гребнем. Наветренные склоны и гребни сдуваются. Рисунок намёта считается для текущего ветра в отдельном потоке и растёт, пока метёт;
## при смене ветра прежние сугробы остаются. ОЦЕНКА: толщины по месяцам, предел сугроба 2,4 м, скорость роста, доля сдува, снег на дороге.

const N := 501                 # узлы через 4 м
const RES := 4.0
const CAP := 2.4               # самый большой сугроб, м
const FALL := 0.16             # падение поверхности намёта от гребня
const HS_MONTH := [0.24, 0.27, 0.16, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.06, 0.16]
static var me: SnowField
static func get_me() -> SnowField: return me if me != null and is_instance_valid(me) else null

var T: Terrain
var hs := 0.0                  # ровный снег в степи, м
var fresh := 0.0               # свежий рыхлый снег сверху, м — его и поднимает ветер
var glaze := 0.0               # гололедица 0…1: ледяная корка на дороге и камнях
var storm := 0.0               # сколько намело при нынешнем ветре 0…1
var drift := 0.0               # позёмок прямо сейчас 0…1
var base := PackedFloat32Array()      # сугробы от прежних ветров, м
var pat := PackedFloat32Array()       # намёт при нынешнем ветре, м
var expo := PackedFloat32Array()      # доля снега, которая остаётся на открытом месте
var gone := PackedFloat32Array()      # сколько снега убрано с этого места ножом и колёсами, м
var pile := PackedFloat32Array()      # сдвинутый снег: валы и кучи, м (плотнее лежачего)
var pack := PackedFloat32Array()      # прикатан колёсами 0…1
var way := PackedByteArray()          # 1 — дорога, 2 — площадка
var roof := PackedByteArray()         # 1 — под крышей: снега нет
var out_x := PackedFloat32Array()     # направление от дороги наружу: туда грейдер складывает вал
var out_z := PackedFloat32Array()
const DENSE := 0.55                   # сдвинутый ножом снег уплотняется: объём ×0,55 (≈200 → ≈360 кг/м³) — ОЦЕНКА
const PILE_MAX := 1.9                 # выше вал осыпается дальше от дороги, м
var tex: ImageTexture
var _ang := 99.0
var _task := -1
var _busy := false
var _late := true
var _t := 0.0
var _hs_up := -1.0
var _melt := 0.0
var _new := 0.0
var _tv := 0.0
var _rf := 3.0

func setup(t: Terrain) -> void:
	me = self; name = "SnowField"; T = t; base.resize(N * N); pat.resize(N * N); expo.resize(N * N); expo.fill(1.0); _roads()
	tex = ImageTexture.create_from_image(Image.create(N, N, false, Image.FORMAT_RGBAH)); RenderingServer.global_shader_parameter_set("snow_map", tex)

## Где дороги и площадки и в какую сторону от них складывать снег
func _roads() -> void:
	for A in [gone, pile, pack, out_x, out_z]: A.resize(N * N)
	way.resize(N * N); roof.resize(N * N); var sd: RoadSide = G.world.roads.side if G.world != null and G.world.roads != null else (T.get_node_or_null("../Roads") as Roads).side if T.get_node_or_null("../Roads") is Roads else null
	for j in N:
		for i in N:
			var k := j * N + i; var x := i * RES - 1000.0; var z := j * RES - 1000.0; var d := sd.sd_at(x, z) if sd != null else 40.0
			for P in Layout.PAVED: if x > P[0] and x < P[2] and z > P[1] and z < P[3]: way[k] = 2
			if d < 0.5: way[k] = 1
			if d < 3.0: var g := Vector2(sd.sd_at(x + 3.0, z) - sd.sd_at(x - 3.0, z), sd.sd_at(x, z + 3.0) - sd.sd_at(x, z - 3.0)); g = g.normalized() if g.length() > 0.3 else Vector2(0.7, 0.7); out_x[k] = g.x; out_z[k] = g.y
## Крыши и навесы: луч сверху по площадкам
func _roofs() -> void:
	var sp := T.get_world_3d().direct_space_state
	for k in N * N:
		if way[k] != 2: continue
		var x := (k % N) * RES - 1000.0; var z := (k / N) * RES - 1000.0; var y := T.height_at(x, z)
		var h := sp.intersect_ray(PhysicsRayQueryParameters3D.create(Vector3(x, y + 40.0, z), Vector3(x, y + 2.2, z)))
		if not h.is_empty() and not (h.collider is RigidBody3D): for q in [0, 1, -1, N, -N]: roof[clampi(k + q, 0, N * N - 1)] = 1
	_late = true

# ================= уборка: снег не исчезает, а переезжает =================
func layer(k: int) -> float: return maxf(0.0, hs * expo[k] + maxf(base[k], pat[k] * storm) - gone[k])      # лежащий слой без вала
func _cell(x: float, z: float) -> int: return clampi(roundi((z + 1000.0) / RES), 0, N - 1) * N + clampi(roundi((x + 1000.0) / RES), 0, N - 1)
## Снять с клетки часть слоя share (0…1), оставить не меньше keep м. Возвращает снятый объём, м³ (в плотности вала)
func take(k: int, share: float, keep := 0.0) -> float:
	var a := maxf(0.0, layer(k) - keep) * share; gone[k] += a; var b := pile[k] * share; pile[k] -= b; _late = true; return (a * DENSE + b) * RES * RES
## Положить м³ в вал у точки; dx, dz — куда осыпается лишнее
func put(x: float, z: float, m3: float, dx: float, dz: float) -> void:
	var d := m3 / (RES * RES)
	for n in 12:
		var k := _cell(x + dx * n * RES, z + dz * n * RES); var room := maxf(0.0, PILE_MAX * (1.0 - 0.06 * n) - pile[k]); var q := minf(d, room) if n < 11 else d
		if way[k] == 1 and n < 11: continue
		pile[k] += q; d -= q; if d <= 1e-6: break
	_late = true
## Нож: середина кромки c, вдоль ножа u (вправо), ход f, полуширина hb, пройдено ds, снег уходит вправо (side 1) или влево (−1)
func blade(c: Vector3, u: Vector3, f: Vector3, hb: float, ds: float, side: float) -> float:
	var v := 0.0; for q in 5: v += take(_cell(c.x + u.x * hb * (q - 2) * 0.4, c.z + u.z * hb * (q - 2) * 0.4), clampf(hb * 0.4 * ds / (RES * RES), 0.0, 1.0), 0.02)
	var o := c + u * side * (hb + 1.4) - f * 0.5; var k := _cell(o.x, o.z); pile[k] += v / (RES * RES); moved_m3 += v; pack[_cell(c.x, c.z)] = 1.0; return v
var moved_m3 := 0.0
## Расчистить дороги и площадки в круге R (служба ночью, начало зимы): снег — в валы по обочинам
func sweep(x: float, z: float, R: float, keep := 0.025) -> float:
	var v := 0.0
	for k in N * N:
		if way[k] == 0: continue
		var px := (k % N) * RES - 1000.0; var pz := (k / N) * RES - 1000.0; if (px - x) * (px - x) + (pz - z) * (pz - z) > R * R: continue
		var q := take(k, 1.0, keep); v += q; pack[k] = 1.0; if q > 0.0: put(px + out_x[k] * RES, pz + out_z[k] * RES, q, out_x[k], out_z[k])
	moved_m3 += v; return v
## Снега на карте, м³ в плотности вала — для проверки, что он не пропадает
func volume() -> float:
	var v := 0.0
	for k in N * N: v += (layer(k) * DENSE + pile[k]) * RES * RES
	return v

# ================= намёт по ветру =================
## h — высоты карты (2 м, 1001 узел); a — куда дует ветер. Возвращает [намёт, доля оставшегося снега]
static func blow(h: PackedFloat32Array, n: int, a: float) -> Array:
	var P := PackedFloat32Array(); var X := PackedFloat32Array(); var E := PackedFloat32Array(); var L := PackedFloat32Array(); P.resize(N * N); X.resize(N * N); E.resize(N * N); L.resize(N * N)
	var wx := cos(a); var wz := sin(a); var major := absf(wx) >= absf(wz); var sx := 1 if (wx if major else wz) > 0.0 else -1; var sl: float = (wz / absf(wx)) if major else (wx / absf(wz)); var ds := RES * sqrt(1.0 + sl * sl)
	for q in N:
		var u := q if sx > 0 else N - 1 - q
		for w in N:
			var k := (w * N + u) if major else (u * N + w); var y := h[((w * n + u) if major else (u * n + w)) * 2]; var e := y; var l := 0.0; X[k] = 1.0
			if q > 0:
				var ww := w - sl; var w0 := floori(ww); var f := ww - w0; w0 = clampi(w0, 0, N - 1); var w1 := mini(w0 + 1, N - 1); var up := u - sx
				var k0 := (w0 * N + up) if major else (up * N + w0); var k1 := (w1 * N + up) if major else (up * N + w1); var eu := lerpf(E[k0], E[k1], f)
				e = maxf(y, eu - FALL * ds)
				if e > y + 0.03: l = lerpf(L[k0], L[k1], f) + ds
				var yu := lerpf(h[((w0 * n + up) if major else (up * n + w0)) * 2], h[((w1 * n + up) if major else (up * n + w1)) * 2], f)
				X[k] = clampf(0.95 - 5.0 * (y - yu) / ds, 0.12, 1.0) if e <= y + 0.03 else 1.0
			E[k] = e; L[k] = l; P[k] = minf((e - y) * 0.85, CAP * exp(-maxf(l - 6.0, 0.0) / 13.0)) if l > 0.0 else 0.0
	return [P, X]
func _want(a: float) -> void:
	_busy = true; var h := T.h; var n := T.n
	if _task >= 0: WorkerThreadPool.wait_for_task_completion(_task)
	_task = WorkerThreadPool.add_task(func() -> void: var R := SnowField.blow(h, n, a); _got.call_deferred(a, R))
func _got(a: float, R: Array) -> void:
	_busy = false
	for k in N * N: base[k] = maxf(base[k], minf(pat[k], CAP) * storm)
	pat = R[0]; expo = R[1]; _ang = a; storm = 0.0; _late = true
func _exit_tree() -> void:
	if _task >= 0: WorkerThreadPool.wait_for_task_completion(_task); _task = -1

# ================= ход погоды =================
func start(month: int) -> void:                            # начало игры: снег, который уже лежит, и сугробы прошлых метелей
	hs = HS_MONTH[month]; fresh = minf(0.05, hs); if hs <= 0.02: return
	var R := blow(T.h, T.n, WeatherFront.me.ang if WeatherFront.me != null else 0.35); pat = R[0]; expo = R[1]; _ang = WeatherFront.me.ang if WeatherFront.me != null else 0.35; storm = clampf(hs * 2.2, 0.0, 0.7); _late = true; sweep(0.0, 0.0, 3000.0)      # к началу игры дороги уже чистили: валы лежат по обочинам

func step(e, hours: float) -> void:
	var F := WeatherFront.me; var w: float = F.v[8]
	if F.snow > 0.0 and e.temp < 1.5: hs += F.snow * hours * 0.011; fresh += F.snow * hours * 0.011; _new += F.snow * hours * 0.011               # 1 мм воды — 1,1 см свежего снега
	if e.temp > 0.0:
		_melt += (0.0011 * e.temp + F.rain * 0.0012) * hours
		if _melt > 0.004:                                                                                         # тает порциями по 4 мм — не каждый кадр
			hs = maxf(0.0, hs - _melt); fresh = maxf(0.0, fresh - _melt * 2.0); storm = maxf(0.0, storm - _melt * 0.5); _late = true
			for k in N * N: base[k] = maxf(0.0, base[k] - _melt); pile[k] = maxf(0.0, pile[k] - _melt * 0.45); gone[k] = minf(gone[k], hs * expo[k] + maxf(base[k], pat[k] * storm))      # плотный вал тает дольше
			_melt = 0.0
	if _new > 0.01: for k in N * N: pack[k] *= 0.75                                                             # на каждый сантиметр нового снега накат заметает
	if _new > 0.01: _new = 0.0
	fresh = maxf(0.0, fresh - hours * 0.0008); hs = maxf(0.0, hs - fresh * hours * 0.004)                          # оседает и уплотняется
	drift = smoothstep(5.5, 14.0, F.now.length()) * smoothstep(0.004, 0.03, fresh) * (1.0 if e.temp < 0.5 else 0.0)
	if drift > 0.05:
		if _ang > 90.0 or (absf(angle_difference(F.ang, _ang)) > 0.55 and not _busy): _want(F.ang)
		storm = minf(1.0, storm + hours * 0.16 * pow(w / 14.0, 3.0) * smoothstep(0.0, 0.03, fresh))              # метель 14 м/с наметает полный сугроб примерно за 6 ч
	# гололедица: ледяной дождь, замёрзшая сырость, оттепель и мороз
	var wet: float = e.ground_wet; var froze: float = smoothstep(0.3, -1.5, e.temp)
	if e.temp < 0.6 and F.rain > 0.05: glaze = minf(1.0, glaze + hours * F.rain * 0.9)
	elif froze > 0.0: glaze = minf(1.0, glaze + hours * froze * maxf(0.0, wet - 0.45) * 1.4)
	if e.temp > 0.5: glaze = maxf(0.0, glaze - hours * (0.25 + 0.2 * e.temp))
	else: glaze = maxf(0.0, glaze - hours * 0.012 * (1.0 + 3.0 * e.daylight))                                       # на морозе лёд испаряется медленно
	e.snow_cover = clampf(hs / 0.12, 0.0, 1.0)

func _process(dt: float) -> void:
	if G.world == null or T == null: return
	RenderingServer.global_shader_parameter_set("snow_state", Vector4(hs, glaze, drift, fresh)); _t += dt; _tv += dt
	if _rf > 0.0: _rf -= dt; if _rf <= 0.0: _roofs()
	if _tv > 0.25 and hs > 0.005: _wheels(_tv); _tv = 0.0
	if _t < 0.5 or (not _late and absf(hs - _hs_up) < 0.01 and drift < 0.05): return
	_t = 0.0; upload()
## Колёса прикатывают снег, часть выдавливают в стороны
func _wheels(dt: float) -> void:
	for v in G.world.vehicles:
		if not (v is RigidBody3D) or v.freeze: continue
		var s: float = (v as RigidBody3D).linear_velocity.length(); if s < 0.4: continue
		var p: Vector3 = v.global_position; var k := _cell(p.x, p.z); if layer(k) < 0.01: continue
		pack[k] = minf(1.0, pack[k] + s * dt / RES * 0.45); var q := layer(k) * 0.10 * s * dt / RES; gone[k] += q * 0.6; _late = true
func upload() -> void:
	_late = false; _hs_up = hs; var a := PackedFloat32Array(); a.resize(N * N * 4); map.resize(N * N)
	if hs > 0.001 or storm > 0.001 or _any: for k in N * N:
		var p := pile[k]; var d := 0.0 if roof[k] == 1 else maxf(0.0, hs * expo[k] + maxf(base[k], pat[k] * storm) - gone[k]) + p; map[k] = d; a[k * 4] = d; a[k * 4 + 1] = pack[k]; a[k * 4 + 2] = p; _any = true
	else: map.fill(0.0)
	var im := Image.create_from_data(N, N, false, Image.FORMAT_RGBAF, a.to_byte_array()); im.convert(Image.FORMAT_RGBAH); tex.update(im)
var _any := false
var map := PackedFloat32Array()

## Толщина снега в точке, м
func at(x: float, z: float) -> float:
	if map.is_empty(): return 0.0
	var gx := clampf((x + 1000.0) / RES, 0.0, N - 1.01); var gz := clampf((z + 1000.0) / RES, 0.0, N - 1.01); var i := int(gx); var j := int(gz); var u := gx - i; var v := gz - j; var k := j * N + i
	return lerpf(lerpf(map[k], map[k + 1], u), lerpf(map[k + N], map[k + N + 1], u), v)
## Прикатанность в точке 0…1
func packed(x: float, z: float) -> float: return pack[_cell(x, z)]
## Добавка к сопротивлению качению: рыхлый снег тяжелее прикатанного (Komatsu: укатанный снег ≈ 2,5 %, рыхлый ≈ 4,5 %; глубже — ОЦЕНКА 0,28 на метр)
func drag(x: float, z: float) -> float:
	var d := at(x, z); if d < 0.01: return 0.0
	return lerpf(clampf(0.012 + 0.28 * d, 0.0, 0.22), 0.008, pack[_cell(x, z)]) * smoothstep(0.01, 0.05, d)

func to_dict() -> Dictionary: return {"hs": hs, "fresh": fresh, "glaze": glaze, "storm": storm, "ang": _ang, "base": base.to_byte_array().compress(FileAccess.COMPRESSION_ZSTD), "pat": pat.to_byte_array().compress(FileAccess.COMPRESSION_ZSTD), "expo": expo.to_byte_array().compress(FileAccess.COMPRESSION_ZSTD), "gone": gone.to_byte_array().compress(FileAccess.COMPRESSION_ZSTD), "pile": pile.to_byte_array().compress(FileAccess.COMPRESSION_ZSTD), "pack": pack.to_byte_array().compress(FileAccess.COMPRESSION_ZSTD)}
func from_dict(d: Dictionary) -> void:
	if d.is_empty(): return
	hs = d.hs; fresh = d.fresh; glaze = d.glaze; storm = d.storm; _ang = d.ang; var g := func(b: PackedByteArray) -> PackedFloat32Array: return b.decompress(N * N * 4, FileAccess.COMPRESSION_ZSTD).to_float32_array()
	base = g.call(d.base); pat = g.call(d.pat); expo = g.call(d.expo); _late = true; if d.has("gone"): gone = g.call(d.gone); pile = g.call(d.pile); pack = g.call(d.pack)
