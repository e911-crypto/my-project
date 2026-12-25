class_name StoneSense
extends Node
## Каждый камень россыпи (StoneField) для физики. Место, размер и форму камня видеокарта считает по номеру экземпляра; здесь — тот же расчёт на процессоре,
## поэтому колесо наезжает ровно на тот камень, который виден на земле, а не на случайный толчок.
## Камень помнит наезды: вдавлен в грунт (кривая CBR, как в SpillWorld), выжат из-под плеча шины и отлетел, раздавлен. Глыбы от 16 см передаются в SpillWorld —
## там они настоящие тела: колесо их сдвигает, давит или переезжает.
## ОЦЕНКА: доля упругой энергии вылета (3 %, как в SpillWorld), прочность мелочи — Is50 крепкой породы.

const KEEP3 := 5000            # участков дресвы (3 × 3 м), которые помнят каждый камешек; старые забываются — их накатанность хранит карта следов
const KEEP := 24000
const FLY_MAX := 96
const RHO := 2700.0

class Lay:
	var q := 0; var cell := 8.0; var n := 0; var a := 0.0; var b := 0.0; var jit := 0.0; var bare := 0.0; var road := 0.0; var rmax := 0.0
	var ox := PackedFloat32Array(); var oz := PackedFloat32Array(); var nb := 1; var bs := 1.0; var at := PackedInt32Array(); var ids := PackedInt32Array()
	var ext: Array[Vector3] = []; var sl: ScatterLayer
	var own := {}              # участок → {номер камня → Color(сдвиг x, высота, сдвиг z, поворот; > 0,5 — камня здесь больше нет)}
	var moved := {}            # клетка 1 м → [[участок, номер], …]: камни, которые лежат не там, где посчитаны
class Stone:
	var l: Lay; var c: Vector2i; var k := 0; var p := Vector2.ZERO; var sz := 0.0; var d := 0.0; var hs := 0.0; var kg := 0.0; var a := 0.0; var hit := false; var spill := -1

static var me: StoneSense = null
static func get_me() -> StoneSense: return me if me != null and is_instance_valid(me) else null
var T: Terrain
var R: Roads:
	get: return G.world.roads
var lay: Array[Lay] = []
var fly: Array = []            # [Stone, место, скорость, сдвиг до вылета]
static var bumps: Array = []   # искусственные неровности: [x, z, полуширина по x, полудлина по z, [[полуширина ступени, высота], …]]
var n_hit := 0; var n_press := 0; var n_kick := 0; var n_crush := 0; var n_give := 0
var _vm := PackedByteArray(); var _rough := PackedFloat32Array()

func _init() -> void: me = self; name = "StoneSense"
func setup(sf: StoneField, t: Terrain) -> void:
	T = t
	for q in StoneField.LAYERS.size():
		var A: Dictionary = StoneField.LAYERS[q]; var L := Lay.new(); L.q = q; L.cell = A.cell; L.n = A.n; L.a = A.size.x; L.b = A.size.y; L.jit = A.cell / sqrt(float(A.n)) * 0.9; L.sl = sf._l[q]
		L.bare = 0.55 if q == 0 else 0.8 if q == 3 else 0.0; L.road = 0.7 if q == 3 else 0.0; L.rmax = L.b * 0.6
		for k in L.n: L.ox.append(L.sl.buf[k * 12 + 3]); L.oz.append(L.sl.buf[k * 12 + 11])
		L.nb = int(sqrt(float(L.n))); L.bs = L.cell / L.nb; var bin: Array = []; for i in L.nb * L.nb: bin.append(PackedInt32Array())
		for k in L.n: bin[mini(L.nb - 1, int(L.oz[k] / L.bs)) * L.nb + mini(L.nb - 1, int(L.ox[k] / L.bs))].append(k)
		for b: PackedInt32Array in bin: L.at.append(L.ids.size()); L.ids.append_array(b)
		L.at.append(L.ids.size()); for w in 3: var bb := (RockShapes.hull(w * 3 + 1) if q == 1 else RockShapes.small(w + q)).get_aabb(); L.ext.append(bb.size * 0.5)
		L.sl.sense = L; lay.append(L)
	var f := FileAccess.open("res://assets/data/iso8608_64m.bin", FileAccess.READ); if f != null: _rough = f.get_buffer(f.get_length()).to_float32_array()
	if VegMap.get_me() != null: VegMap.me.baked.connect(func() -> void: _vm = VegMap.me.raw_b)
func _exit_tree() -> void: if me == self: me = null

# ================= поля местности (то же, что в шейдере) =================
static func hash2(kx: int, kz: int, id: int) -> Vector2i:
	var x := ((kx & 0xFFFFFFFF) + id * 7919) & 0xFFFFFFFF; var y := kz & 0xFFFFFFFF
	x = (x * 1664525 + 1013904223) & 0xFFFFFFFF; y = (y * 1664525 + 1013904223) & 0xFFFFFFFF
	x = (x + y * 1664525) & 0xFFFFFFFF; y = (y + x * 1664525) & 0xFFFFFFFF; x ^= x >> 16; y ^= y >> 16
	x = (x + y * 1664525) & 0xFFFFFFFF; y = (y + x * 1664525) & 0xFFFFFFFF; x ^= x >> 16; y ^= y >> 16
	return Vector2i(x - 0x80000000, y - 0x80000000)      # Vector2i — 32 бита со знаком
static func lf_hash(p: Vector2) -> float:
	var q := Vector3(p.x, p.y, p.x) * Vector3(0.1031, 0.1030, 0.0973); q -= q.floor(); var s := q.dot(Vector3(q.y, q.z, q.x) + Vector3(33.33, 33.33, 33.33)); q += Vector3(s, s, s); return fposmod((q.x + q.y) * q.z, 1.0)
static func lf_noise(p: Vector2) -> float:
	var i := p.floor(); var f := p - i; var ux := f.x * f.x * f.x * (f.x * (f.x * 6.0 - 15.0) + 10.0); var uy := f.y * f.y * f.y * (f.y * (f.y * 6.0 - 15.0) + 10.0)
	return lerpf(lerpf(lf_hash(i), lf_hash(i + Vector2(1, 0)), ux), lerpf(lf_hash(i + Vector2(0, 1)), lf_hash(i + Vector2(1, 1)), ux), uy)
static func town(x: float, z: float) -> float:
	var a := maxf(absf(x - 219.0) - 121.0, absf(z - 188.5) - 58.5); var b := maxf(absf(x - 376.0) - 39.0, absf(z - 151.5) - 21.0); var c := maxf(absf(x - 164.0) - 11.0, absf(z - 112.0) - 20.0)
	return 1.0 - smoothstep(-1.5, 0.5, minf(minf(a, b), c))
func _veg(x: float, z: float, ch: int) -> float:
	if _vm.is_empty(): return 0.0
	var fx := clampf(x + 999.5, 0.0, 1998.99); var fz := clampf(z + 999.5, 0.0, 1998.99); var i := int(fx); var j := int(fz); var u := fx - i; var v := fz - j; var o := (j * 2000 + i) * 4 + ch
	return (lerpf(_vm[o], _vm[o + 4], u) * (1.0 - v) + lerpf(_vm[o + 8000], _vm[o + 8004], u) * v) / 255.0
## Густота слоя в точке — то, с чем шейдер сравнивает порог камня
func dens(L: Lay, x: float, z: float) -> float:
	if absf(x) > 990.0 or absf(z) > 990.0: return 0.0
	var B := DumpSite.BOX; if x > B.x0 and z > B.z0 and x < B.x1 and z < B.z1: return 0.0
	var dn := _veg(x, z, 2) + (_veg(x, z, 3) * L.bare if L.bare > 0.0 else 0.0)
	if L.road > 0.0:
		var e := -R.side.sd_at(x, z)
		if e > -5.0 and e < 7.0:
			var p := Vector2(x, z); var nz := 0.35 + 1.1 * smoothstep(0.38, 0.68, lf_noise(p / 1.7 + Vector2(19, 19)) * 0.6 + lf_noise(p / 5.1 + Vector2(4, 4)) * 0.4)
			dn = maxf(dn, L.road * nz * maxf(smoothstep(-5.0, -0.5, e) * (1.0 - smoothstep(1.2, 3.0, e)), 0.38 * smoothstep(4.6, 5.3, e) * (1.0 - smoothstep(6.2, 7.0, e))))
	return dn * (1.0 - town(x, z)) if dn > 0.0 else 0.0
func _track(x: float, z: float) -> float:
	if T.track_img == null: return 0.0
	return T.track_img.get_pixel(clampi(int((x + 1000.0) * 1.024), 0, 2047), clampi(int((z + 1000.0) * 1.024), 0, 2047)).r
## Микронеровность дороги единичного класса (ISO 8608), м: умножается на √G0. Поле постоянное — на одной и той же кочке качает каждую машину
func rough(x: float, z: float) -> float:
	if _rough.is_empty(): return 0.0
	var fx := (x + 1024.0) * 4.0; var fz := (z + 1024.0) * 4.0; var i := int(fx); var j := int(fz); var u := fx - i; var v := fz - j; var i1 := (i + 1) & 255; var j1 := ((j + 1) & 255) << 8; i &= 255; j = (j & 255) << 8
	return lerpf(lerpf(_rough[j + i], _rough[j + i1], u), lerpf(_rough[j1 + i], _rough[j1 + i1], u), v)
func bump(x: float, z: float) -> float:
	var h := 0.0
	for b: Array in bumps:
		var dx := absf(x - b[0]); if dx > b[2] or absf(z - b[1]) > b[3]: continue
		var P: Array = b[4]; var w0: float = b[2]; var h0 := 0.0
		for q: Array in P:                                                        # от подошвы к гребню: между ступенями — наклон
			if dx >= q[0]: h = maxf(h, lerpf(h0, q[1], (w0 - dx) / maxf(0.001, w0 - q[0]))); w0 = -1.0; break
			w0 = q[0]; h0 = q[1]
		if w0 >= 0.0: h = maxf(h, h0)
	return h

# ================= камни на участке =================
func _stone(L: Lay, c: Vector2i, k: int, dn := -1.0) -> Stone:
	var ox := c.x * L.cell + L.ox[k]; var oz := c.y * L.cell + L.oz[k]; var h := hash2(int(floor(ox * 64.0 + 0.5)), int(floor(oz * 64.0 + 0.5)), k); var hx: int = h.x + 0x80000000; var hy: int = h.y + 0x80000000
	var rx := (hx & 0xFFFF) / 65535.0; var ry := (hx >> 16) / 65535.0; var s := Stone.new(); s.l = L; s.c = c; s.k = k; s.p = Vector2(ox + (rx - 0.5) * L.jit, oz + (ry - 0.5) * L.jit)
	if dn >= 0.0:
		var th := (k + 0.5) / L.n
		if absf(th - dn) < 0.3 and th >= dens(L, s.p.x, s.p.y): return null
		if th >= dn + 0.3: return null
	var qx := (hy & 0xFFFF) / 65535.0; var qy := ((hy >> 16) & 0xFF) / 255.0; var r3 := (hy >> 24) / 255.0; var e := L.ext[posmod(c.x + c.y * 2, 3)]; s.sz = lerpf(L.a, L.b, qx * qx)
	var sx := (0.8 + 0.5 * ry) * e.x; var sy := (0.62 + 0.4 * qy) * e.y; var sz := (0.8 + 0.45 * r3) * e.z; s.d = s.sz * (sx + sz); s.hs = s.sz * (0.10 + sy); s.kg = RHO * 4.19 * sx * sy * sz * s.sz * s.sz * s.sz
	return s
## Камни в прямоугольнике (план), их место и высота — с учётом прошлых наездов
func query(x0: float, z0: float, x1: float, z1: float, out: Array[Stone], big := true) -> void:
	var cx := (x0 + x1) * 0.5; var cz := (z0 + z1) * 0.5
	for L in lay:
		if not big and (L.q == 1 or L.q == 2): continue
		if not L.moved.is_empty():
			for i in range(floori(x0), floori(x1) + 1): for j in range(floori(z0), floori(z1) + 1):
				for m: Array in L.moved.get(Vector2i(i, j), []):
					var s := _stone(L, m[0], m[1]); var w: Color = L.own[m[0]][m[1]]; s.p += Vector2(w.r, w.b); s.hs += w.g; if s.hs > 0.002 and s.p.x > x0 and s.p.x < x1 and s.p.y > z0 and s.p.y < z1: out.append(s)
		var dn := dens(L, cx, cz); if dn < 0.002: continue
		var m := L.jit * 0.5 + L.b * 0.3; var top := int((dn + 0.3) * L.n)
		for ix in range(floori((x0 - m) / L.cell), floori((x1 + m) / L.cell) + 1):
			var bx0 := clampi(int((x0 - m - ix * L.cell) / L.bs), 0, L.nb - 1); var bx1 := clampi(int((x1 + m - ix * L.cell) / L.bs), 0, L.nb - 1)
			for iz in range(floori((z0 - m) / L.cell), floori((z1 + m) / L.cell) + 1):
				var c := Vector2i(ix, iz); var O: Dictionary = L.own.get(c, {}); var bz0 := clampi(int((z0 - m - iz * L.cell) / L.bs), 0, L.nb - 1); var bz1 := clampi(int((z1 + m - iz * L.cell) / L.bs), 0, L.nb - 1)
				for bz in range(bz0, bz1 + 1): for bx in range(bx0, bx1 + 1):
					var b := bz * L.nb + bx
					for u in range(L.at[b], L.at[b + 1]):
						var k := L.ids[u]; if k >= top: break
						var w: Variant = O.get(k); if w != null and (w.a > 0.5 or w.r != 0.0 or w.b != 0.0): continue
						var s := _stone(L, c, k, dn); if s == null or s.p.x < x0 or s.p.x > x1 or s.p.y < z0 or s.p.y > z1: continue
						if w != null: s.hs += w.g
						else:
							var tk := smoothstep(0.08, 0.3, _track(s.p.x, s.p.y))
							if tk > 0.0 and (k + 0.5) / L.n >= dens(L, s.p.x, s.p.y) * (1.0 - tk): continue      # раскатан раньше
						if s.hs > 0.002: out.append(s)
## Записать новое состояние камня: сдвиг, высота, поворот (> 0,5 — убран)
func put(s: Stone, v: Color) -> void:
	var L := s.l; var O: Variant = L.own.get(s.c)
	if O == null:
		O = {}; L.own[s.c] = O; var lim := KEEP3 if L.q == 3 else KEEP
		if L.own.size() > lim: var c0: Vector2i = L.own.keys()[0]; _forget(L, c0)
	var old: Variant = O.get(s.k); if old != null and (old.r != 0.0 or old.b != 0.0): _unmove(L, s.c, s.k, old)
	O[s.k] = v; L.sl.redraw(s.c, s.k, v)
	if v.a <= 0.5 and (v.r != 0.0 or v.b != 0.0):
		var o := _stone(L, s.c, s.k).p + Vector2(v.r, v.b); var g := Vector2i(floori(o.x), floori(o.y)); if not L.moved.has(g): L.moved[g] = []
		L.moved[g].append([s.c, s.k])
func _unmove(L: Lay, c: Vector2i, k: int, w: Color) -> void:
	var o := _stone(L, c, k).p + Vector2(w.r, w.b); var g := Vector2i(floori(o.x), floori(o.y)); var a: Array = L.moved.get(g, [])
	for i in a.size(): if a[i][0] == c and a[i][1] == k: a.remove_at(i); break
	if a.is_empty(): L.moved.erase(g)
func _forget(L: Lay, c: Vector2i) -> void:
	var O: Dictionary = L.own[c]; for k: int in O: var w: Color = O[k]; if w.a <= 0.5 and (w.r != 0.0 or w.b != 0.0): _unmove(L, c, k, w)
	L.own.erase(c); L.sl.own.erase(c)
func state(s: Stone) -> Color: return (s.l.own.get(s.c, {}) as Dictionary).get(s.k, Color(0, 0, 0, 0))

# ================= наезд =================
## Камень под шиной: F — нагрузка колеса, pt — давление, Kw — жёсткость пятна на площадь, tt — толщина протектора с брекером, cb — CBR грунта, off — насколько камень вышел за плечо шины
## (0…1 поперечника), side — в какую сторону от колеса. Меняет s.hs; возвращает силу на камень, Н
func press(s: Stone, F: float, pt: float, Kw: float, tt: float, cb: float, off: float, side: Vector2, fw: Vector2, sp: float) -> float:
	n_hit += 1; var a := PI / 4.0 * pow(0.7 * s.d + 2.0 * tt, 2.0); var f := minf(F, (pt + Kw * s.hs) * a); var w := state(s)
	if off > 0.0 and s.hs > 0.3 * s.d and s.l.q != 1 and s.l.q != 2:                 # под плечом: обжатый каркас выжимает камень вбок
		var cx := minf(minf(s.hs * 0.5, 0.12), F / (Kw * a)); var ve := minf(9.0, sqrt(2.0 * 0.03 * 0.5 * Kw * a * cx * cx / maxf(0.0005, s.kg)))
		if ve > 0.4: throw_(s, Vector3(side.x + fw.x * 0.2 * signf(sp), 0.35, side.y + fw.y * 0.2 * signf(sp)) * ve); return f * 0.5
	var de := 0.82 * s.d
	if f > SpillWorld.IS50 * pow(0.05 / maxf(de, 0.004), 0.45) * de * de * SpillWorld.K_SOFT:      # раздавлен: остаётся лепёшка крошки вровень с дорогой
		n_crush += 1; w.g -= s.hs * 0.85; s.hs *= 0.15; put(s, w); return f
	var lo := 0.0; var hi := s.hs
	for i in 7:
		var z := (lo + hi) * 0.5
		if SpillWorld.f_ground(z, s.d, cb) < minf(F, (pt + Kw * (s.hs - z)) * a): lo = z
		else: hi = z
	if lo > 0.0004: n_press += 1; w.g -= lo; s.hs -= lo
	else: w.g -= 0.00002      # цел и на месте, но колесо по нему прошло: камень остаётся виден и после следа
	put(s, w); return f
## Камень вылетел: полёт по баллистике, падает на землю там, куда долетел
func throw_(s: Stone, v: Vector3) -> void:
	if s.l.q == 1 or s.l.q == 2: give(s, v); return
	if fly.size() >= FLY_MAX: return
	for q in fly: if q[0].l == s.l and q[0].c == s.c and q[0].k == s.k: return
	n_kick += 1; var w := state(s); var b := _stone(s.l, s.c, s.k).p; fly.append([s, Vector3(b.x + w.r, 0.004, b.y + w.b), v, b]); s.hs = 0.0
## Крупный камень становится записью или телом SpillWorld — с массой, прочностью и столкновениями
func give(s: Stone, v := Vector3.INF) -> int:
	var W := SpillWorld.get_me(); if W == null: return -1
	n_give += 1; var kd := posmod(s.k * 7 + s.c.x, RockLoad.VARIANTS); var q := s.d * 1.05; var bs := Basis(Vector3.UP, s.k * 2.399); var low := 1e9; for u: Vector3 in RockLoad._hull[kd]: low = minf(low, (bs * u).y)
	var y: float = G.world.ground_at(s.p.x, s.p.y); var i := W.take(kd, q, s.kg, Transform3D(bs, Vector3(s.p.x, y - low * q - (0.0 if v.is_finite() else maxf(0.0, q * 0.7 - s.hs)), s.p.y)), v); if v == Vector3.INF: W.emb[i] = maxf(0.0, q * 0.7 - s.hs)
	put(s, Color(0, 0, 0, 1.0)); s.hs = 0.0; return i
func _physics_process(dt: float) -> void:
	if fly.is_empty(): return
	var keep := []
	for q: Array in fly:
		var s: Stone = q[0]; var p: Vector3 = q[1]; var v: Vector3 = q[2]; var b: Vector2 = q[3]; v.y -= 9.81 * dt; p += v * dt; q[1] = p; q[2] = v
		var g0: float = G.world.ground_at(b.x, b.y); var g: float = G.world.ground_at(p.x, p.z) - g0
		if p.y <= g and v.y < 0.0:
			if v.length() > 1.6: q[2] = Vector3(v.x * 0.45, -v.y * 0.28, v.z * 0.45); p.y = g; q[1] = p      # отскок щебня от дороги — ОЦЕНКА
			else: put(s, Color(p.x - b.x, g - 0.02 * s.sz, p.z - b.y, fposmod(p.x * 3.7 + p.z * 5.3, 0.49))); continue
		s.l.sl.redraw(s.c, s.k, Color(p.x - b.x, p.y, p.z - b.y, fposmod(p.y * 4.0 + p.x, 0.49))); keep.append(q)
	fly = keep

# ================= под одним колесом =================
## Камни, на которых стоит шина или на которые она сейчас наедет. Один такой список — у каждого колеса каждой машины
class Run:
	var B := 0.25; var R := 0.37; var F := 6000.0; var pt := 2.4e5; var Kw := 1.0e7; var tt := 0.025; var L2 := 0.09; var st: Array[Stone] = []; var p := Vector2.INF; var cb := 60.0; var crunch := 0.0; var _cb_s := 9.0; var _sp := 0.0
	func setup(b: float, r: float, f: float, q: float, kt: float, tread: float) -> void: B = b; R = r; F = f; pt = q; tt = tread; var A := f / q; Kw = kt / A; L2 = A / b * 0.5
	## Колесо переехало в точку c, ход вперёд — fw (единичный), скорость sp со знаком
	func roll(c: Vector2, fw: Vector2, sp: float, veh) -> void:
		var S := StoneSense.me; if S == null: return
		if p == Vector2.INF or p.distance_squared_to(c) > 9.0: p = c; st.clear(); return
		var ds := p.distance_to(c); if ds < 0.0005: return
		var sd := Vector2(fw.y, -fw.x); var u := fw * signf(sp); var reach := minf(R * 0.9, sqrt(2.0 * R * (0.075 if R < 1.0 else 0.09)) + L2); var a := p + u * reach; var b := c + u * reach; var hw := B * 0.5 + 0.03
		_cb_s += ds; if _cb_s > 0.7: _cb_s = 0.0; cb = SoilField.get_me().soil(c.x, c.y)[0] if SoilField.get_me() != null else 60.0
		var x0 := minf(a.x, b.x) - absf(sd.x) * hw; var x1 := maxf(a.x, b.x) + absf(sd.x) * hw; var z0 := minf(a.y, b.y) - absf(sd.y) * hw; var z1 := maxf(a.y, b.y) + absf(sd.y) * hw; var got: Array[Stone] = []; S.query(x0, z0, x1, z1, got)
		for s in got:
			var al := (s.p - a).dot(u); if al < 0.0 or al >= ds or absf((s.p - a).dot(sd)) > B * 0.5 + 0.35 * s.d: continue
			if s.l.q == 1 or s.l.q == 2: S.give(s); continue      # глыба: дальше её ведёт SpillWorld
			st.append(s)
		p = c; var keep: Array[Stone] = []; _sp = sp
		for s in st:
			var r := s.p - c; var al := r.dot(u); var lt := r.dot(sd); if al < -reach or absf(lt) > B * 0.5 + 0.6: continue
			if not s.hit and al < L2 * 0.4:
				s.hit = true; var off := (absf(lt) - (B * 0.5 - 0.15 * s.d)) / s.d; var f := S.press(s, F, pt, Kw, tt, cb, off, sd * signf(lt), fw, sp); crunch += f * 0.001
				s.a = PI / 4.0 * pow(0.7 * s.d + 2.0 * tt, 2.0) * clampf((B * 0.5 + 0.35 * s.d - absf(lt)) / (0.7 * s.d), 0.0, 1.0)
			elif s.a == 0.0: s.a = PI / 4.0 * pow(0.7 * s.d + 2.0 * tt, 2.0) * clampf((B * 0.5 + 0.35 * s.d - absf(lt)) / (0.7 * s.d), 0.0, 1.0)
			if s.hs > 0.001: keep.append(s)
		st = keep
	## Добавка к силе шины от камней, Н. pen0 — вдавливание шины в ровную дорогу под осью, м: камень работает как бугор на жёсткости своего пятна
	func lift(c: Vector2, fw: Vector2, pen0: float) -> float:
		var f := 0.0
		for s in st:
			var dx := (s.p - c).dot(fw); if absf(dx) > R * 0.95: continue
			var y := R - sqrt(R * R - dx * dx); var e := pen0 + s.hs - y; if e > 0.0: f += Kw * s.a * (e - maxf(0.0, pen0 - y))
		return f

# ================= сохранение =================
func to_dict() -> Dictionary:
	var o := {}
	for L in lay:
		if L.q == 3: continue
		var c := PackedInt32Array(); var v := PackedFloat32Array(); for k: Vector2i in L.own: for i: int in L.own[k]: var w: Color = L.own[k][i]; c.append_array([k.x, k.y, i]); v.append_array([w.r, w.g, w.b, w.a])
		o[L.q] = [c, v]
	return o
func from_dict(d: Dictionary) -> void:
	for L in lay:
		if not d.has(L.q): continue
		L.own.clear(); L.moved.clear(); var c: PackedInt32Array = d[L.q][0]; var v: PackedFloat32Array = d[L.q][1]
		for i in c.size() / 3: var s := Stone.new(); s.l = L; s.c = Vector2i(c[i * 3], c[i * 3 + 1]); s.k = c[i * 3 + 2]; put(s, Color(v[i * 4], v[i * 4 + 1], v[i * 4 + 2], v[i * 4 + 3]))
