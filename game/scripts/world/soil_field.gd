class_name SoilField
extends Node3D
## Живой грунт (docs/WORLD_PHYSICS.md, раздел 3): колея, выпор по бокам, уплотнение и память о прежних проходах. Сетка 0,125 м, только там, где прошла техника.
## Глубина — от нагрузки колеса, давления шины и прочности грунта (CBR), а не от типа машины: гружёный самосвал оставляет колею глубже пустого сам собой.
## Вдавливание — кривая CBR (ASTM D1883) с подобием по поперечнику пятна, та же, что у камней в SpillWorld. Повторные проходы: z(N) = z1·N^A; запись
## z' = (z^(1/A) + z1^(1/A))^A сама помнит нагрузки: лёгкая машина готовую колею почти не углубляет, а размокший грунт она продавливает заново.
## Сопротивление качению: 1,5 % + 0,6 % на 1 см погружения шины (R. Thompson, Mining Road Design). ОЦЕНКА: CBR, показатель A, доля выпора, влияние воды и мороза.
## Клетка: h — высота к исходной поверхности, м (колея < 0 < валик); s — путь колеса, м; l — место поперёк следа −1…1; k — чёткость следа (шина > 0, гусеница < 0).

const C := 0.125
const N := 128                 # клеток на сторону плитки (16 м)
const TS := C * N
const A := 0.25
const W0 := 1000.0             # начало карты −1000 м
const WIN := 8                 # окно для шейдера: 8 × 8 плиток вокруг камеры
const RR0 := 0.015
const RRZ := 0.6               # на 1 м погружения
const Z_MAX := 0.60            # глубже — машина сидит на мостах
const REPOSE := 0.75

class Tile:
	var d := PackedFloat32Array()        # h, s, l, k подряд
	var up := true                       # перерисовать слой
	var used := 0.0
	func _init() -> void: d.resize(N * N * 4)

static var me: SoilField = null
static func get_me() -> SoilField: return me if me != null and is_instance_valid(me) else null

var tiles := {}                # Vector2i → Tile
var cold := {}                 # давно не тронутые плитки: сжатые байты
var ground := Callable()       # (x, z) → [CBR, доля выпора]; пусто — по миру игры
var extra: Array = []          # машины вне списка мира (съёмка, испытания)
var clock := 0.0
var ms := 0.0
var rows := 0
var _wh := {}                  # колесо → [последняя точка, путь]
var _tex: Texture2DArray
var _slot := {}                # слой → плитка, которая в нём лежит
var _up_t := 0.0
var _swp := 0.0

func _init() -> void: me = self; name = "SoilField"
func _ready() -> void:
	var im: Array[Image] = []; for i in WIN * WIN: im.append(Image.create(N + 2, N + 2, false, Image.FORMAT_RGBAF))
	_tex = Texture2DArray.new(); _tex.create_from_images(im)
	if DisplayServer.get_name() != "headless": RenderingServer.global_shader_parameter_set("soil_map", _tex); RenderingServer.global_shader_parameter_set("soil_win", Vector4.ZERO)

# ================= грунт =================
## Вдавливание штампа поперечника dia давлением q за первый проход, м
static func sink1(q: float, dia: float, cbr: float) -> float:
	return minf(Z_MAX, dia * 0.25 * pow(q / (17.9e6 * cbr / 100.0), 1.0 / 0.6))
## Накопленная глубина после ещё одного прохода
static func pile_up(z: float, z1: float) -> float: return minf(Z_MAX, pow(pow(maxf(z, 0.0), 1.0 / A) + pow(z1, 1.0 / A), A))

func soil(x: float, z: float) -> Array:
	if ground.is_valid(): return ground.call(x, z)
	var W = G.world; if W == null: return [18.0, 0.35]
	var pad := false; for P in Layout.PAVED: if x > P[0] and x < P[2] and z > P[1] and z < P[3]: pad = true      # площадки — то же щебёночное покрытие
	var e = W.env_ctrl; var gs := GroundState.get_me(); var wet: float = gs.wet(x, z) if gs != null else clampf(e.ground_wet, 0.0, 1.0) if e != null else 0.0; var frost: float = clampf((0.5 - e.temp) / 4.0, 0.0, 1.0) if e != null else 0.0
	var b := 10.0; var kw := 0.22                                                                        # степной суглинок: сухой и размокший
	if pad or W.roads.lift_at(x, z) > 0.0: b = 60.0; kw = 0.45                                                   # щебёночное покрытие
	else:
		match W.terrain.zone_at(x, z):
			1: b = 40.0; kw = 0.60                                                                        # подошва уступа: битая скала
			2: b = 45.0; kw = 0.45
			3: b = 45.0; kw = 0.45
			4: b = 18.0; kw = 0.45                                                                        # отсыпка отвала
			5: b = 5.0; kw = 0.35                                                                         # полигон отходов
	return [b * lerpf(1.0, kw, wet) * lerpf(1.0, 6.0, frost), lerpf(0.30, 0.85, wet * (1.0 - frost))]    # сухой грунт больше уплотняется, мокрый сжать нельзя — он вылезает по бокам

# ================= клетки =================
func _tile(tx: int, tz: int, make := true) -> Tile:
	var k := Vector2i(tx, tz); var t: Tile = tiles.get(k)
	if t == null and cold.has(k): t = _thaw(cold[k]); cold.erase(k); tiles[k] = t
	if t == null and make: t = Tile.new(); tiles[k] = t
	if t != null: t.used = clock
	return t
func height(x: float, z: float) -> float:
	var ix := int((x + W0) / C); var iz := int((z + W0) / C); var t: Tile = tiles.get(Vector2i(ix >> 7, iz >> 7)); if t == null: return 0.0
	return t.d[((iz & 127) * N + (ix & 127)) * 4]
## Средняя высота под отпечатком шины шириной w (r — поперёк следа)
func under(p: Vector3, r: Vector3, w: float) -> float: return (height(p.x, p.z) * 2.0 + height(p.x + r.x * w * 0.3, p.z + r.z * w * 0.3) + height(p.x - r.x * w * 0.3, p.z - r.z * w * 0.3)) * 0.25

# ================= проход колеса =================
## Колесо или гусеница прокатились от прошлой точки до p. F — нагрузка, Н; q — давление, Па; w — ширина. Возвращает погружение за этот проход, м
func roll(id: int, p: Vector3, f: Vector3, F: float, q: float, w: float, track := false) -> float:
	var W: Array = _wh.get(id, []); if W.is_empty() or (W[0] as Vector3).distance_to(p) > 3.0: _wh[id] = [p, float(id % 97) * 10.0, 0.0]; return 0.0
	var a: Vector3 = W[0]; var ds := Vector2(p.x - a.x, p.z - a.z).length(); if ds < 0.10 or F < 2000.0: return W[2]
	var so := soil(p.x, p.z); W[0] = p; if so[0] == INF: W[1] += ds; W[2] = 0.0; return 0.0
	var ar := F / q; var len_ := ar / w; var dia := sqrt(4.0 * ar / PI) if not track else w * 1.3      # гусеница: полоса — поперечник по ширине
	if track: q = F / (w * len_)
	var z1 := sink1(q, dia, so[0]); var dir := (p - a) / ds; dir.y = 0.0; var r := Vector3(-dir.z, 0, dir.x); var hw := w * 0.5; var n := int(ceil(ds / 0.10)); var pen := 0.0; var cnt := 0; var L := minf(len_, 1.2) * 0.5 + 0.2
	for j in n:
		var c := a.lerp(p, (j + 1.0) / n); var s := fposmod(float(W[1]) + ds * (j + 1.0) / n, 1000.0); var vol := 0.0; rows += 1; var m := int(ceil(hw / 0.10))
		for i in range(-m, m + 1):
			var o := clampf(i * 0.10, -hw, hw); var x := c.x + r.x * o; var z := c.z + r.z * o; var ix := int((x + W0) / C); var iz := int((z + W0) / C); if ix < 0 or iz < 0 or ix >= 16000 or iz >= 16000: continue
			var t := _tile(ix >> 7, iz >> 7); var k := ((iz & 127) * N + (ix & 127)) * 4; if t.d[k + 3] != 0.0 and absf(t.d[k + 1] - s) < L: continue      # эту клетку колесо уже прошло
			var h0 := t.d[k]; var z0 := maxf(0.0, -h0); var e := 1.0 - 0.25 * pow(absf(o) / hw, 4.0); var h1 := -pile_up(z0, z1 * e); t.d[k] = h1; t.d[k + 1] = s; t.d[k + 2] = o / hw; t.d[k + 3] = (-1.0 if track else 1.0); t.up = true
			vol += h0 - h1; pen += (-h1 - z0); cnt += 1
		if vol * float(so[1]) > 0.0015:                                                                   # выпор: часть вытесненного грунта ложится валиками у краёв следа
			var v := vol * float(so[1]) * 0.5; for sd in [-1.0, 1.0]: for q2 in [[0.06, 0.30], [0.17, 0.30], [0.28, 0.24], [0.40, 0.16]]: _heave(c + r * sd * (hw + q2[0]), v * q2[1])
	W[1] = fposmod(float(W[1]) + ds, 1000.0); if cnt > 0: W[2] = lerpf(float(W[2]), pen / cnt, minf(1.0, ds / 0.5))
	return W[2]
func _heave(p: Vector3, dh: float) -> void:                                                               # объём делится на четыре ближайшие клетки — валик без зубцов
	var gx := (p.x + W0) / C - 0.5; var gz := (p.z + W0) / C - 0.5; var x0 := floori(gx); var z0 := floori(gz); if x0 < 1 or z0 < 1 or x0 >= 15998 or z0 >= 15998: return
	var u := gx - x0; var v := gz - z0
	for q in [[x0, z0, (1.0 - u) * (1.0 - v)], [x0 + 1, z0, u * (1.0 - v)], [x0, z0 + 1, (1.0 - u) * v], [x0 + 1, z0 + 1, u * v]]:
		var ix: int = q[0]; var iz: int = q[1]; var f: float = q[2]; var t := _tile(ix >> 7, iz >> 7); var k := ((iz & 127) * N + (ix & 127)) * 4; t.d[k] += dh * f; t.d[k + 3] *= 1.0 - 0.4 * f; t.up = true      # рыхлый валик засыпает прежний рисунок протектора

## Осыпание стенок колеи и валиков до угла откоса в круге радиуса R. Объём сохраняется
func relax(p: Vector3, R: float, it := 2) -> void:
	var x0 := int((p.x - R + W0) / C); var x1 := int((p.x + R + W0) / C); var z0 := int((p.z - R + W0) / C); var z1 := int((p.z + R + W0) / C)
	for n in it:
		for v in [[1, 0], [0, 1]]:
			for iz in range(z0, z1 + 1): for ix in range(x0, x1 + 1):
				var ta: Tile = tiles.get(Vector2i(ix >> 7, iz >> 7)); var jx: int = ix + v[0]; var jz: int = iz + v[1]; var tb: Tile = tiles.get(Vector2i(jx >> 7, jz >> 7)); if ta == null or tb == null: continue
				var a := ((iz & 127) * N + (ix & 127)) * 4; var b := ((jz & 127) * N + (jx & 127)) * 4; var dh := ta.d[a] - tb.d[b]; var ex := absf(dh) - REPOSE * C
				if ex > 0.0: var m := signf(dh) * ex * 0.4; ta.d[a] -= m; tb.d[b] += m; ta.up = true; tb.up = true

## Нож (грейдер, бульдозер): всё выше кромки срезано и уложено в колеи перед ножом. a — b — концы кромки, y — её высота над исходной поверхностью, ds — ход. Возвращает избыток, м³
func blade(a: Vector3, b: Vector3, f: Vector3, y: float, ds: float, carry := 0.0) -> float:
	var n := int(ceil(a.distance_to(b) / 0.10)); var got := carry / (C * C); var cells: Array = []; var seen := {}
	for j in int(ceil(ds / 0.10)) + 1: for i in n + 1:
		var p := a.lerp(b, float(i) / n) + f * j * 0.10; var ix := int((p.x + W0) / C); var iz := int((p.z + W0) / C); var id := iz * 16000 + ix; if seen.has(id): continue
		seen[id] = true; var t: Tile = tiles.get(Vector2i(ix >> 7, iz >> 7)); if t == null: continue
		var k := ((iz & 127) * N + (ix & 127)) * 4; if t.d[k] > y: got += t.d[k] - y; t.d[k] = y
		t.d[k + 3] *= 0.15; t.up = true; if t.d[k] < y: cells.append([t, k])
	for q in cells:                                                                                       # колеи заполняются тем, что несёт нож; чего не хватило — остаётся впадиной
		if got <= 0.0: break
		var v := minf(got, y - (q[0] as Tile).d[q[1]]); (q[0] as Tile).d[q[1]] += v; got -= v
	return got * C * C

# ================= машины =================
func _physics_process(dt: float) -> void:
	clock += dt; if G.world == null or not G.world.get("vehicles"): return
	var t0 := Time.get_ticks_usec(); var L: Array = (G.world.vehicles as Array) + extra
	for v in L:
		if not is_instance_valid(v): continue
		var id: int = (v.get_instance_id() >> 4) & 0xffffff
		if v is HaulTruck and v.hd != null and not v.freeze:
			var f: Vector3 = v.fwd(); var pen := 0.0; var tot := 0.0; var so = v.get_node_or_null("Soiling")
			for k in v.wheels.size():
				var w: VehicleWheel3D = v.wheels[k]; if not w.is_in_contact(): continue
				var F: float = v.hd.tyre[k] * HaulDrive.K_TIRE; pen += roll(id * 8 + k, w.global_position, f, F, 7.0e5, 0.69) * F; tot += F
				if GroundState.get_me() != null: GroundState.get_me().wheel(w.get_contact_point(), v.linear_velocity, 0.69, v.linear_velocity.length() * dt)
				if GroundState.get_me() != null and so != null: GroundState.get_me().fling(w.global_position, v.linear_velocity, 1.30, 0.69, so.film[mini(k, 5)], dt)
				if v.linear_velocity.length_squared() > 0.6: MachineTracks.mud(w.get_contact_point(), v.linear_velocity, 1.30, 0.69, MachineTracks.wet_at(w.global_position), v.linear_velocity.length() * dt)
			v.hd.sink = pen / maxf(tot, 1.0)
		elif v is Node3D and not (v is HaulTruck): MachineTracks.step(self, v, dt)
	ms = lerpf(ms, (Time.get_ticks_usec() - t0) / 1000.0, 0.05)

# ================= окно для шейдера, хранение =================
func _process(dt: float) -> void:
	_up_t += dt; _swp += dt; if _up_t < 0.05: return
	_up_t = 0.0; var cam := get_viewport().get_camera_3d(); if cam == null: return
	var c := cam.global_position; var bx := int(round((c.x + W0) / TS)) - WIN / 2; var bz := int(round((c.z + W0) / TS)) - WIN / 2; var left := 6
	for j in WIN: for i in WIN:
		var tx := bx + i; var tz := bz + j; var s := posmod(tz, WIN) * WIN + posmod(tx, WIN); var key := Vector2i(tx, tz); var t := _tile(tx, tz, false); var was = _slot.get(s)
		if was == key and (t == null or not t.up): continue
		if t == null and (was == null or (was is Vector2i and was.x == -99999)): _slot[s] = Vector2i(-99999, 0) if t == null else key; continue
		if left <= 0 and was == key: continue
		left -= 1; _slot[s] = key if t != null else Vector2i(-99999, 0); _tex.update_layer(_image(tx, tz, t), s); if t != null: t.up = false
	RenderingServer.global_shader_parameter_set("soil_win", Vector4(bx * TS - W0, bz * TS - W0, WIN * TS, 1.0))
	if _swp > 5.0: _swp = 0.0; _freeze_old()
func _image(tx: int, tz: int, t: Tile) -> Image:
	var im := Image.create(N + 2, N + 2, false, Image.FORMAT_RGBAF); if t == null: return im
	im.blit_rect(Image.create_from_data(N, N, false, Image.FORMAT_RGBAF, t.d.to_byte_array()), Rect2i(0, 0, N, N), Vector2i(1, 1))
	for q in [[-1, 0], [1, 0], [0, -1], [0, 1]]:                                                           # кайма от соседних плиток — без швов
		var o: Tile = tiles.get(Vector2i(tx + q[0], tz + q[1])); if o == null: continue
		for i in N:
			var x: int = N - 1 if q[0] < 0 else 0 if q[0] > 0 else i; var z: int = N - 1 if q[1] < 0 else 0 if q[1] > 0 else i; var k := (z * N + x) * 4
			im.set_pixel(0 if q[0] < 0 else N + 1 if q[0] > 0 else i + 1, 0 if q[1] < 0 else N + 1 if q[1] > 0 else i + 1, Color(o.d[k], o.d[k + 1], o.d[k + 2], o.d[k + 3]))
	return im
func _freeze_old() -> void:
	for key in tiles.keys(): var t: Tile = tiles[key]; if not t.up and clock - t.used > 30.0: cold[key] = _pack(t); tiles.erase(key)
## Плитка → байты: высота 0,1 мм (2 Б), путь 2 см (2 Б), место поперёк и чёткость (по 1 Б), сжатие ZSTD
static func _pack(t: Tile) -> PackedByteArray:
	var b := PackedByteArray(); b.resize(N * N * 6); var n := N * N
	for i in n: b.encode_s16(i * 2, clampi(roundi(t.d[i * 4] * 10000.0), -32000, 32000)); b.encode_u16(n * 2 + i * 2, clampi(roundi(t.d[i * 4 + 1] * 50.0), 0, 65000)); b.encode_s8(n * 4 + i, roundi(t.d[i * 4 + 2] * 127.0)); b.encode_s8(n * 5 + i, roundi(clampf(t.d[i * 4 + 3], -1.0, 1.0) * 127.0))
	return b.compress(FileAccess.COMPRESSION_ZSTD)
static func _thaw(z: PackedByteArray) -> Tile:
	var t := Tile.new(); var n := N * N; var b := z.decompress(n * 6, FileAccess.COMPRESSION_ZSTD); if b.size() != n * 6: return t
	for i in n: t.d[i * 4] = b.decode_s16(i * 2) / 10000.0; t.d[i * 4 + 1] = b.decode_u16(n * 2 + i * 2) / 50.0; t.d[i * 4 + 2] = b.decode_s8(n * 4 + i) / 127.0; t.d[i * 4 + 3] = b.decode_s8(n * 5 + i) / 127.0
	return t
func save_to(path: String) -> int:
	var f := FileAccess.open(path, FileAccess.WRITE); if f == null: return -1
	f.store_32(0x534F494C); f.store_32(1); f.store_32(tiles.size() + cold.size())
	for key in tiles: var b := _pack(tiles[key]); f.store_32(key.x); f.store_32(key.y); f.store_32(b.size()); f.store_buffer(b)
	for key in cold: var b: PackedByteArray = cold[key]; f.store_32(key.x); f.store_32(key.y); f.store_32(b.size()); f.store_buffer(b)
	var n := f.get_position(); f.close(); return n
func load_from(path: String) -> bool:
	var f := FileAccess.open(path, FileAccess.READ); if f == null or f.get_32() != 0x534F494C or f.get_32() != 1: return false
	tiles.clear(); cold.clear(); _slot.clear(); for i in f.get_32(): var k := Vector2i(f.get_32(), f.get_32()); cold[k] = f.get_buffer(f.get_32())
	return true
