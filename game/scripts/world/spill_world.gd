class_name SpillWorld
extends Node3D
## Просыпавшаяся порода — постоянная часть мира (docs/SPILL_CLEANUP.md). Ничего не исчезает по таймеру.
## Камень: запись (форма, размер, масса, прочность, положение, заглубление). Лежит — рисуется MultiMesh по ячейкам 8 м, тела нет; рядом нож,
## разгрузка или летящий камень — в том же месте становится телом Jolt; лёг и техника ушла — снова запись с тем же положением.
## Мелочь и грунт: слой на сетке 0,25 м. Хранится объём в плотном теле на 1 м² (м) и коэффициент разрыхления; толщина = объём × коэффициент.
## Перенос только из клетки в клетку, из рельефа в слой и обратно — масса сохраняется, счёт ведёт ledger().
## Наезд: сила на камень — от фактической нагрузки колеса и давления шины; дальше сравниваются прочность камня и сопротивление грунта.
## Источники: сопротивление щебня вдавливанию — эталонная кривая CBR (ASTM D1883: 6,9 / 10,3 / 13,1 / 15,9 / 17,9 МПа на 2,5 / 5,1 / 7,6 / 10,2 / 12,7 мм
## при плунжере Ø 50 мм); прочность куска — точечное нагружение P = Is·De², Is = Is50·(50/De)^0,45 (ISRM, Broch — Franklin).
## ОЦЕНКА: Is50 породы карьера, CBR покрытия и отвала, плотности, коэффициенты разрыхления и трения — данных месторождения нет.

const L_LOOSE := 1 << 8        # рыхлый слой: по нему едут колёса, камни его не видят (им слой помогает силой, см. _buoy)
const L_CAP := 1 << 9          # огибающая колеса над крупным камнем
const CELL := 8.0              # ячейка журнала камней, м
const C := 0.25                # клетка рыхлого слоя, м
const N := 32                  # клеток на сторону плитки (8 м)
const A := C * C
const RHO_B := 2000.0          # мелочь и грунт в плотном теле, кг/м³ — ОЦЕНКА
const KR := 1.30               # разрыхлённый ножом (ЕНиР Е2-1: первоначальное разрыхление 16…30 % для галечных и суглинка) — ОЦЕНКА по диапазону
const KR_MIN := 1.06           # после многих проходов (остаточное 5…9 %) — ОЦЕНКА по диапазону
const KR_DUMP := 1.12          # тело отвала: рельеф там — слежавшийся навал — ОЦЕНКА
const REPOSE := 0.78           # угол откоса мелочи 38° — ОЦЕНКА
const DMIN := 0.07             # обломки мельче — мелочь: их масса идёт в рыхлый слой, м
const IS50 := 5.0e6            # Is50 крепкого гранодиорита/диорита (предел на сжатие ≈ 24·Is50 = 120 МПа), Па — ОЦЕНКА
const IS_CV := 0.28            # разброс прочности кусков — ОЦЕНКА
const K_SOFT := 2.0            # шина давит площадкой, а не конусом прибора: предел выше — ОЦЕНКА
const FINES := 0.12            # доля мелочи при раздавливании — ОЦЕНКА
const MU_G := 0.85             # угловатый камень по щебню — ОЦЕНКА
const P_TYRE := 7.0e5          # 27.00R49, 7 бар (каталог BKT, см. HaulDrive)
const K_WRAP := 6.0e6          # жёсткость пятна шины, Н/м³: 2,28 МН/м ÷ 0,38 м² (267 кН / 7 бар)
const T_TREAD := 0.10          # протектор с брекером разносит давление под 45°, м — ОЦЕНКА
const W_TYRE := 0.69           # ширина профиля 27.00
const L_PATCH := 0.60          # длина пятна при 27 т: 0,38 м² / 0,63 м
## Масса и опора вспомогательных машин (кинематические): кг, колёс, ширина, давление, Па — ОЦЕНКА по классу машины
const AUX := {"grader": [23700.0, 6, 0.40, 3.0e5], "loader": [17000.0, 4, 0.60, 3.0e5], "ural_prm": [15000.0, 6, 0.40, 4.0e5], "uaz": [2600.0, 4, 0.22, 2.4e5], "hilux": [2300.0, 4, 0.26, 2.3e5],
	"l200": [2200.0, 4, 0.25, 2.3e5], "patriot": [2500.0, 4, 0.24, 2.3e5], "paz": [7500.0, 4, 0.24, 6.0e5], "kamaz_bus": [16000.0, 6, 0.32, 6.0e5]}

class Tile:
	var ix := 0; var iz := 0                          # первая клетка
	var b := PackedFloat32Array()                      # твёрдая поверхность, м
	var l := PackedFloat32Array()                      # превышение её над картой высот (полотно дороги)
	var v := PackedFloat32Array(); var s := PackedFloat32Array()
	var pv := PackedByteArray()                        # 1 — покрытие: коренное не срезается
	var mi: MeshInstance3D; var pm: MultiMeshInstance3D; var sb: StaticBody3D; var hs: HeightMapShape3D
	var dirty := true; var t_up := -1.0; var full := false
	var job := -1; var want := []; var out := []       # вид: работа в рабочем потоке, заказ на следующую, результат
class Cell:
	var ids := PackedInt32Array()
	var mm := {}                                       # форма → MultiMesh
	var sl := {}                                       # форма → камни по местам (−1 — свободно)
class Cap:
	var i := -1; var body: StaticBody3D; var f := Vector3.FORWARD; var lift := 0.0; var y := 0.0; var t := 0.0

static var me: SpillWorld = null
static func get_me() -> SpillWorld: return me if me != null and is_instance_valid(me) else null

# --- камни ---
var kind := PackedInt32Array(); var size := PackedFloat32Array(); var kg := PackedFloat64Array(); var is50 := PackedFloat32Array()
var emb := PackedFloat32Array()                        # заглублён, м
var hh := PackedFloat32Array()                         # верх над опорой, м
var st := PackedByteArray()                            # 0 — свободный номер, 1 — запись, 2 — тело
var xf: Array[Transform3D] = []; var rid: Array[RID] = []; var qt := PackedFloat32Array(); var slot := PackedInt32Array(); var vel := PackedVector3Array()
var act: Array[int] = []; var spare: Array[int] = []; var cells := {}; var tiles := {}
var caps := {}                                         # номер камня → Cap
var hot: Array = []                                    # [точка, радиус, до какого времени]: техника работает — тела не усыпляются
var extra: Array = []                                  # машины вне списка мира (съёмка, испытания)
var log_on := false                                    # печатать исход каждого наезда
var events: Array = []                                 # последние исходы наезда (испытания, журнал)
var ground_kg := 0.0                                   # масса, ушедшая в рельеф (+) или взятая из него (−)
var in_kg := 0.0                                       # принято из кузовов и насыпано
var ms := 0.0                                          # цена шага физики, мс (среднее)
var ms_max := 0.0                                      # наибольшая за время измерения (сбрасывает испытание)
var clock := 0.0
var _under := {}                                       # (колесо, камень) → камень уже под колесом
var _shp := {}; var _amm: Array = []; var _mat: Material; var _lmat: ShaderMaterial; var _vm: Array[ArrayMesh] = []; var _head := false
var _slump: Array = []; var _ter := {}; var _tbox := Rect2(); var _tt := 0.0; var _rng := RandomNumberGenerator.new(); var _mask_t := 0.0

func _init() -> void: me = self
func _ready() -> void:
	RockLoad._make_rocks(); _rng.seed = 7851; process_priority = 60; process_physics_priority = 60; _head = DisplayServer.get_name() == "headless"
	var m := ShaderMaterial.new(); m.shader = load("res://shaders/spill_stone.gdshader"); m.set_shader_parameter("tone", Vector3(RockMat._tone("rock").r, RockMat._tone("rock").g, RockMat._tone("rock").b)); _mat = m      # тот же скол и тон, что у груза в кузове
	for p in [["rk_d", "diff"], ["rk_n", "nor"], ["rk_a", "arh"]]: m.set_shader_parameter(p[0], PBR.tex("rock030", p[1]))
	var g := ShaderMaterial.new(); g.shader = load("res://shaders/spill_loose.gdshader"); RoadSide.dress(g); _lmat = g      # рыхлый слой — те же фотосканы, что у дорог и отвала
	for k in RockLoad.VARIANTS: _vm.append(_soft(RockLoad._mesh[k]))
	for k in RockLoad.VARIANTS:
		var mm := MultiMesh.new(); mm.transform_format = MultiMesh.TRANSFORM_3D; mm.use_colors = true; mm.use_custom_data = true; mm.mesh = _vm[k]; var mi := MultiMeshInstance3D.new(); mi.multimesh = mm; mi.material_override = _mat; mi.custom_aabb = AABB(Vector3(-3000, -300, -3000), Vector3(6000, 900, 6000)); add_child(mi); _amm.append(mm)
## Та же сетка камня, рёбра чуть скруглены нормалями (как у RockShapes): форма и тело столкновений не меняются
static func _soft(m: ArrayMesh) -> ArrayMesh:
	var a := m.surface_get_arrays(0); var v: PackedVector3Array = a[Mesh.ARRAY_VERTEX]; var n: PackedVector3Array = a[Mesh.ARRAY_NORMAL]
	for i in v.size(): n[i] = n[i].lerp(v[i].normalized(), 0.28).normalized()
	a[Mesh.ARRAY_NORMAL] = n; var o := ArrayMesh.new(); o.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, a); return o
func _exit_tree() -> void:
	_view_step(true)
	for i in act: if rid[i].is_valid(): PhysicsServer3D.free_rid(rid[i])
	act.clear()
	if me == self: me = null

# ================= камни: журнал =================
## Принять камень (из кузова, обломок, насыпь испытания). Скорость конечная — тело, INF — сразу лежит.
func take(k: int, q: float, m: float, x: Transform3D, v := Vector3.INF, strength := -1.0, w := Vector3.ZERO) -> int:
	var i: int = spare.pop_back() if not spare.is_empty() else kind.size()
	if i == kind.size(): kind.append(k); size.append(q); kg.append(m); is50.append(0.0); emb.append(0.0); hh.append(0.0); st.append(0); xf.append(x); rid.append(RID()); qt.append(0.0); slot.append(-1); vel.append(Vector3.ZERO)
	kind[i] = k; size[i] = q; kg[i] = m; emb[i] = 0.0; xf[i] = x; qt[i] = 0.0; is50[i] = strength if strength > 0.0 else IS50 * exp(clampf(_rng.randfn(0.0, IS_CV), -0.8, 0.8)); vel[i] = Vector3.ZERO
	if v.is_finite(): st[i] = 2; act.append(i); _body(i, v, w)
	else: st[i] = 1; _measure(i); _put(i)
	return i
func count() -> int: return kind.size() - spare.size()
func rocks_kg() -> float:
	var m := 0.0
	for i in kind.size(): if st[i] > 0: m += kg[i]
	return m
func loose_kg() -> float:
	var m := 0.0
	for t: Tile in tiles.values(): for q in t.v: m += q
	return m * A * RHO_B
## Баланс: камни + рыхлый слой + ушедшее в рельеф. Меняется только на принятое извне (in_kg).
func ledger() -> Dictionary: var a := rocks_kg(); var b := loose_kg(); return {"камни": a, "слой": b, "рельеф": ground_kg, "всего": a + b + ground_kg}

func _ckey(p: Vector3) -> Vector2i: return Vector2i(floori(p.x / CELL), floori(p.z / CELL))
func _tint(i: int) -> Color: var h := fposmod(sin(float(i) * 12.9898 + size[i] * 78.233) * 43758.5453, 1.0); var g := 0.78 + 0.34 * h; return Color(g * (0.96 + 0.09 * fposmod(h * 7.3, 1.0)), g, g * (0.92 + 0.10 * fposmod(h * 13.7, 1.0)))
## Для вида лежащего камня: высота его начала координат над грунтом (доли поперечника), мягкий ли грунт, лежит
func _cd(i: int) -> Color:
	var top := -1e9; for u: Vector3 in RockLoad._hull[kind[i]]: top = maxf(top, (xf[i].basis * u).y)
	return Color(clampf(hh[i] / size[i] - top, -1.0, 1.0), float(G.world.roads.lift_at(xf[i].origin.x, xf[i].origin.z) <= 0.0), 1.0, 0.0)
func _vis(i: int) -> Transform3D: return Transform3D(xf[i].basis * Basis.from_scale(Vector3.ONE * size[i]), xf[i].origin)
func _put(i: int) -> void:
	var key := _ckey(xf[i].origin); var c: Cell = cells.get(key)
	if c == null: c = Cell.new(); cells[key] = c
	c.ids.append(i); var k := kind[i]
	if not c.mm.has(k):
		var mm := MultiMesh.new(); mm.transform_format = MultiMesh.TRANSFORM_3D; mm.use_colors = true; mm.use_custom_data = true; mm.mesh = _vm[k]; mm.instance_count = 0; c.mm[k] = mm; c.sl[k] = []
		var mi := MultiMeshInstance3D.new(); mi.multimesh = mm; mi.material_override = _mat; mi.visibility_range_end = 700.0; mi.custom_aabb = AABB(Vector3(key.x * CELL - 1.0, -200.0, key.y * CELL - 1.0), Vector3(CELL + 2.0, 400.0, CELL + 2.0)); add_child(mi)
	var mm2: MultiMesh = c.mm[k]; var sl: Array = c.sl[k]; var q := sl.find(-1)
	if q < 0:
		q = sl.size(); sl.append(i)
		if q >= mm2.instance_count:                                  # место кончилось — запас ×1,5
			mm2.instance_count = maxi(8, int(q * 1.5) + 1)
			for j in mm2.instance_count:
				var o: int = sl[j] if j < sl.size() else -1
				if o >= 0: mm2.set_instance_transform(j, _vis(o)); mm2.set_instance_color(j, _tint(o)); mm2.set_instance_custom_data(j, _cd(o))
				else: mm2.set_instance_transform(j, Transform3D(Basis.from_scale(Vector3.ONE * 1e-4), Vector3(0, -900, 0)))
	sl[q] = i; slot[i] = q; mm2.set_instance_transform(q, _vis(i)); mm2.set_instance_color(q, _tint(i)); mm2.set_instance_custom_data(q, _cd(i))
func _cut(i: int) -> void:
	var c: Cell = cells.get(_ckey(xf[i].origin)); if c == null: return
	var j := c.ids.find(i); if j >= 0: c.ids[j] = c.ids[c.ids.size() - 1]; c.ids.resize(c.ids.size() - 1)
	if slot[i] >= 0: (c.sl[kind[i]] as Array)[slot[i]] = -1; (c.mm[kind[i]] as MultiMesh).set_instance_transform(slot[i], Transform3D(Basis.from_scale(Vector3.ONE * 1e-4), Vector3(0, -900, 0))); slot[i] = -1
func _redraw(i: int) -> void:
	if st[i] == 1 and slot[i] >= 0: var mm: MultiMesh = (cells[_ckey(xf[i].origin)] as Cell).mm[kind[i]]; mm.set_instance_transform(slot[i], _vis(i)); mm.set_instance_custom_data(slot[i], _cd(i))

func _shape(k: int, q: float) -> ConvexPolygonShape3D:
	var z := maxf(0.05, snappedf(q, 0.02)); var key := Vector2(k, z)
	if not _shp.has(key): var s := ConvexPolygonShape3D.new(); var pp: PackedVector3Array = []; for u in RockLoad._hull[k]: pp.append(u * z); s.points = pp; s.margin = 0.0; _shp[key] = s
	return _shp[key]
func _body(i: int, v: Vector3, w := Vector3.ZERO) -> void:
	var b := PhysicsServer3D.body_create(); PhysicsServer3D.body_set_mode(b, PhysicsServer3D.BODY_MODE_RIGID); PhysicsServer3D.body_add_shape(b, _shape(kind[i], size[i]).get_rid())
	for pr in [[PhysicsServer3D.BODY_PARAM_MASS, maxf(0.2, kg[i])], [PhysicsServer3D.BODY_PARAM_FRICTION, MU_G], [PhysicsServer3D.BODY_PARAM_BOUNCE, 0.08], [PhysicsServer3D.BODY_PARAM_ANGULAR_DAMP, 1.2], [PhysicsServer3D.BODY_PARAM_LINEAR_DAMP, 0.02]]: PhysicsServer3D.body_set_param(b, pr[0], pr[1])
	PhysicsServer3D.body_set_collision_layer(b, RockLoad.L_ROCK); PhysicsServer3D.body_set_collision_mask(b, 1 | RockLoad.L_ROCK | RockLoad.L_TRAY)
	for t in _trucks(): PhysicsServer3D.body_add_collision_exception(b, (t as CollisionObject3D).get_rid())       # рама самосвала камень не толкает — этим занято колесо (_wheel)
	for t in (G.world.vehicles as Array) + extra: if is_instance_valid(t) and t is AuxVehicle and t.kind == "grader": PhysicsServer3D.body_add_collision_exception(b, t.get_rid())      # у грейдера тело — коробка до земли: камни встречают его ножи и колёса
	PhysicsServer3D.body_set_state(b, PhysicsServer3D.BODY_STATE_TRANSFORM, xf[i]); PhysicsServer3D.body_set_space(b, get_world_3d().space)
	PhysicsServer3D.body_set_state(b, PhysicsServer3D.BODY_STATE_LINEAR_VELOCITY, v); PhysicsServer3D.body_set_state(b, PhysicsServer3D.BODY_STATE_ANGULAR_VELOCITY, w); rid[i] = b; vel[i] = v
## Запись → тело на том же месте (вдавленный камень выворачивается на глубину заглубления, иначе тело стояло бы в грунте)
func wake(i: int, v := Vector3.ZERO) -> void:
	qt[i] = 0.0
	if st[i] != 1: return
	_cut(i); st[i] = 2; if emb[i] > 0.0: xf[i].origin.y += emb[i] + 0.004; emb[i] = 0.0
	act.append(i); _body(i, v); var o := xf[i].origin
	for j in near(o, size[i] * 0.5 + 0.4): var q := xf[j].origin; if q.y > o.y + 0.15 * size[i] and Vector2(q.x - o.x, q.z - o.z).length() < (size[i] + size[j]) * 0.5: wake(j)      # лежавшие сверху остались без опоры
func _rest(i: int) -> void:
	PhysicsServer3D.free_rid(rid[i]); rid[i] = RID(); st[i] = 1; vel[i] = Vector3.ZERO; _measure(i); _put(i)
func drop_rec(i: int) -> void:                                                    # номер освобождается только вместе с передачей массы (раздавлен)
	if st[i] == 1: _cut(i)
	elif st[i] == 2: PhysicsServer3D.free_rid(rid[i]); rid[i] = RID(); act.erase(i)
	st[i] = 0; spare.append(i); _uncap(i)
func _measure(i: int) -> void:
	var o := xf[i].origin; var top := -1e9; for u: Vector3 in RockLoad._hull[kind[i]]: top = maxf(top, (xf[i].basis * u).y)
	hh[i] = maxf(0.01, o.y + top * size[i] - hard(o.x, o.z, o.y))

## Номера лежащих камней не дальше r от точки (в плане)
func near(p: Vector3, r: float) -> PackedInt32Array:
	var out := PackedInt32Array(); if cells.is_empty(): return out
	for cx in range(floori((p.x - r) / CELL), floori((p.x + r) / CELL) + 1):
		for cz in range(floori((p.z - r) / CELL), floori((p.z + r) / CELL) + 1):
			var c: Cell = cells.get(Vector2i(cx, cz)); if c == null: continue
			for i in c.ids: var o := xf[i].origin; if (o.x - p.x) * (o.x - p.x) + (o.z - p.z) * (o.z - p.z) < r * r: out.append(i)
	return out
func wake_near(p: Vector3, r: float) -> void: for i in near(p, r): wake(i)
func keep_hot(p: Vector3, r: float) -> void:
	for h in hot: if (h[0] as Vector3).distance_squared_to(p) < 4.0: h[0] = p; h[1] = r; h[2] = clock + 0.5; return
	hot.append([p, r, clock + 0.5])

## Самый засорённый участок технологической дороги (60 м, половина полотна): {e, node, axis, hw, kg}; чисто — {}
func dirty_road(limit := 400.0) -> Dictionary:
	var best := {}; var bm := limit; var R: Roads = G.world.roads; if cells.is_empty() and tiles.is_empty(): return best
	for e in R.edges:
		if e.type != "haul" or e.len < 70.0: continue
		if not R._cums.has(e.id): R._cum(e)
		for s0 in range(5, int(e.len) - 64, 20):
			var m := [0.0, 0.0]
			for k in 8:
				var at: Array = R._at(e, s0 + 4.0 + k * 8.0); var p: Vector3 = at[0]; var dr: Vector2 = at[1]
				if not _any(p, e.w * 0.5): continue
				for i in near(p, 11.0): var o := xf[i].origin - p; if absf(o.x * dr.x + o.z * dr.y) < 4.0 and absf(-o.x * dr.y + o.z * dr.x) < e.w * 0.5 - 1.9: m[int(-o.x * dr.y + o.z * dr.x > 0.0)] += kg[i]
				for a in range(-4, 4): for b in range(int(-e.w * 2 + 7.6), int(e.w * 2 - 7.6)): var x := p.x + dr.x * a - dr.y * (b + 0.5) * 0.25; var z := p.z + dr.y * a + dr.x * (b + 0.5) * 0.25; m[int(b >= 0)] += maxf(0.0, thick(x, z) - 0.004) * 0.25 / KR * RHO_B      # только проезжая полоса: вал у обочины и слой в неровностях после грейдера — не засорение
			for sd in 2:
				if m[sd] <= bm: continue
				bm = m[sd]; var ax := []; for k in 13: ax.append(R._at(e, s0 + k * 5.0)[0])
				if sd == 0: ax.reverse()                                          # нож сталкивает вправо: сторона выбирается направлением хода
				best = {"e": e, "node": e.a if sd == 1 else e.b, "axis": ax, "hw": e.w * 0.5, "kg": bm}
	return best

# ================= высоты =================
## Твёрдая поверхность под точкой (полотно дороги, грунт): лучом; нет попадания — по карте высот
func hard(x: float, z: float, y := INF) -> float:
	var g: float = G.world.ground_at(x, z); var t: Tile = _tile_at(x, z)
	if t != null: return t.b[(int((z + 1000.0) / C) - t.iz) * N + int((x + 1000.0) / C) - t.ix]
	var q := PhysicsRayQueryParameters3D.create(Vector3(x, maxf(g, minf(y, g + 1.0)) + 0.5, z), Vector3(x, g - 0.6, z), 1); var r := get_world_3d().direct_space_state.intersect_ray(q)
	return r.position.y if not r.is_empty() else g
func _tile_at(x: float, z: float) -> Tile: return tiles.get(Vector2i(int((x + 1000.0) / C) >> 5, int((z + 1000.0) / C) >> 5))
func thick(x: float, z: float) -> float:
	var t := _tile_at(x, z); if t == null: return 0.0
	var k := (int((z + 1000.0) / C) - t.iz) * N + int((x + 1000.0) / C) - t.ix; return t.v[k] * t.s[k]
func top(x: float, z: float) -> float: return (hard(x, z) if _tile_at(x, z) != null else float(G.world.ground_at(x, z))) + thick(x, z)

# ================= рыхлый слой =================
func _tile(tx: int, tz: int) -> Tile:
	var key := Vector2i(tx, tz); var t: Tile = tiles.get(key); if t != null: return t
	t = Tile.new(); t.ix = tx * N; t.iz = tz * N; for a: PackedFloat32Array in [t.b, t.l, t.v, t.s]: a.resize(N * N)
	t.pv.resize(N * N); t.s.fill(KR); var T: Terrain = G.world.terrain; var ss := get_world_3d().direct_space_state; var q := PhysicsRayQueryParameters3D.new(); q.collision_mask = 1
	var pad := false; for j in 5: for i in 5: pad = pad or G.world.roads.lift_at((t.ix + i * 8) * C - 1000.0, (t.iz + j * 8) * C - 1000.0) > 0.0
	if not pad:                                                                   # полотна рядом нет — твёрдое равно карте высот, лучи не нужны
		for j in N: for i in N: t.b[j * N + i] = T.height_at((t.ix + i + 0.5) * C - 1000.0, (t.iz + j + 0.5) * C - 1000.0)
		tiles[key] = t; return t
	for j in N: for i in N:
		var x := (t.ix + i + 0.5) * C - 1000.0; var z := (t.iz + j + 0.5) * C - 1000.0; var h := T.height_at(x, z); q.from = Vector3(x, h + 0.7, z); q.to = Vector3(x, h - 0.5, z)
		var r := ss.intersect_ray(q); var y: float = r.position.y if not r.is_empty() else h; var k := j * N + i; t.b[k] = y; t.l[k] = y - h; t.pv[k] = int(y - h > 0.06)
	tiles[key] = t; return t
## Окно клеток [твёрдое, объём, разрыхление, покрытие]; make — создать недостающие плитки
func load_win(x0: int, z0: int, nx: int, nz: int, make := true) -> Array:
	var B := PackedFloat32Array(); var V := PackedFloat32Array(); var S := PackedFloat32Array(); var P := PackedByteArray(); B.resize(nx * nz); V.resize(nx * nz); S.resize(nx * nz); P.resize(nx * nz); B.fill(NAN); S.fill(KR)
	for tz in range(z0 >> 5, ((z0 + nz - 1) >> 5) + 1): for tx in range(x0 >> 5, ((x0 + nx - 1) >> 5) + 1):
		var t: Tile = _tile(tx, tz) if make else tiles.get(Vector2i(tx, tz)); if t == null: continue
		for z in range(maxi(z0, t.iz), mini(z0 + nz, t.iz + N)):
			var a := (z - z0) * nx - x0; var b := (z - t.iz) * N - t.ix
			for x in range(maxi(x0, t.ix), mini(x0 + nx, t.ix + N)): var o := a + x; var k := b + x; B[o] = t.b[k]; V[o] = t.v[k]; S[o] = t.s[k]; P[o] = t.pv[k]
	return [B, V, S, P]
func store_win(x0: int, z0: int, nx: int, nz: int, W: Array) -> void:
	var V: PackedFloat32Array = W[1]; var S: PackedFloat32Array = W[2]
	for tz in range(z0 >> 5, ((z0 + nz - 1) >> 5) + 1): for tx in range(x0 >> 5, ((x0 + nx - 1) >> 5) + 1):
		var t: Tile = tiles.get(Vector2i(tx, tz)); if t == null: continue
		var ch := false
		for z in range(maxi(z0, t.iz), mini(z0 + nz, t.iz + N)):
			var a := (z - z0) * nx - x0; var b := (z - t.iz) * N - t.ix
			for x in range(maxi(x0, t.ix), mini(x0 + nx, t.ix + N)):
				var o := a + x; var k := b + x
				if t.v[k] != V[o] or t.s[k] != S[o]: t.v[k] = V[o]; t.s[k] = S[o]; ch = true
		if ch: _touch(tx, tz)
func _touch(tx: int, tz: int) -> void:
	for d in [Vector2i(0, 0), Vector2i(-1, 0), Vector2i(0, -1), Vector2i(-1, -1)]: var t: Tile = tiles.get(Vector2i(tx, tz) + d); if t != null: t.dirty = true      # край сетки соседа берёт высоту отсюда

## Осыпание до угла откоса, соседние клетки попарно; bar — клетки за ножом (через него материал не идёт). Возвращает наибольший перенос за последний проход, м
static func relax(nx: int, nz: int, W: Array, it: int, bar := PackedByteArray()) -> float:
	var B: PackedFloat32Array = W[0]; var V: PackedFloat32Array = W[1]; var S: PackedFloat32Array = W[2]; var H := PackedFloat32Array(); H.resize(nx * nz); var hb := not bar.is_empty(); var mx := 0.0; var lim := REPOSE * C
	for k in nx * nz: H[k] = B[k] + V[k] * S[k]
	for n in it:
		mx = 0.0
		for dir in 2:
			var st_ := 1 if dir == 0 else nx
			for z in (nz if dir == 0 else nz - 1):
				var k := z * nx
				for x in (nx - 1 if dir == 0 else nx):
					var a := k + x; var b := a + st_; var d := H[a] - H[b]
					if d < 0.0: d = -d; var c := a; a = b; b = c
					if d <= lim or V[a] <= 0.0 or (hb and bar[a] != bar[b]): continue
					var s := S[a]; var e := minf((d - lim) * 0.4, V[a] * s); var dv := e / s; if V[a] - dv < 1e-6: dv = V[a]
					var vb := V[b] + dv; S[b] = (V[b] * S[b] + dv * s) / vb; V[b] = vb; V[a] -= dv; H[a] = B[a] + V[a] * s; H[b] = B[b] + vb * S[b]
					if e > mx: mx = e
	return mx
const BAND := 16
func slump(p: Vector3, r: float) -> void: _slump.append([p, r, 0, 0, 0.0])
func _do_slump() -> void:                                                          # одна осыпь за шаг; пока течёт — очередь продолжается
	if _slump.is_empty(): return
	var q: Array = _slump.pop_front(); var r: float = q[1]; var nx := int(2.0 * r / C) + 1; var x0 := int((q[0].x - r + 1000.0) / C); var z0 := int((q[0].z - r + 1000.0) / C); var j: int = q[3]; var nz := mini(BAND, nx - j)
	var W := load_win(x0, z0 + j, nx, nz); q[4] = maxf(q[4], relax(nx, nz, W, 2)); store_win(x0, z0 + j, nx, nz, W); q[3] = j + BAND - 1      # полосами по 16 строк: цена шага не зависит от размера навала
	if q[3] < nx - 1: _slump.push_back(q)
	elif q[4] > 0.004 and q[2] < 240: _slump.append([q[0], minf(r + (0.5 if q[2] % 8 == 7 else 0.0), 9.0), q[2] + 1, 0, 0.0])
## Насыпать мелочь: масса, кг, кругом радиуса r
func pour(p: Vector3, m: float, r: float, ext := true) -> void:
	var n := maxi(1, int(r / C)); var x0 := int((p.x + 1000.0) / C); var z0 := int((p.z + 1000.0) / C); var w := []; var tot := 0.0
	for j in range(-n, n + 1): for i in range(-n, n + 1): var d := sqrt(float(i * i + j * j)) / (n + 0.5); if d < 1.0: var g := (1.0 - d * d); w.append([x0 + i, z0 + j, g]); tot += g
	for q in w: _add(q[0], q[1], m / RHO_B / A * q[2] / tot, KR)
	if ext: in_kg += m
	slump(p, r + 1.0)
func _add(ix: int, iz: int, dv: float, s: float) -> void:
	var t := _tile(ix >> 5, iz >> 5); var k := (iz - t.iz) * N + ix - t.ix; var v := t.v[k] + dv; if v <= 0.0: return
	t.s[k] = (t.v[k] * t.s[k] + dv * s) / v; t.v[k] = v; _touch(ix >> 5, iz >> 5)

# ================= рельеф ↔ слой =================
## Срезать (dv < 0) или уложить (dv > 0) плотный объём dv·A м³ в узлы карты высот 2 м; узел «весит» 4 м², поэтому объём сохраняется точно
func ground_add(x: float, z: float, dv: float) -> void:
	var T: Terrain = G.world.terrain; var fx := (x - Layout.WORLD_MIN) / Terrain.RES; var fz := (z - Layout.WORLD_MIN) / Terrain.RES; var i := int(fx); var j := int(fz); var u := fx - i; var v := fz - j; var q := dv * A * KR_DUMP / 4.0; ground_kg += dv * A * RHO_B
	for w in [[0, 0, (1.0 - u) * (1.0 - v)], [1, 0, u * (1.0 - v)], [0, 1, (1.0 - u) * v], [1, 1, u * v]]: var k := T.idx(i + w[0], j + w[1]); _ter[k] = float(_ter.get(k, 0.0)) + q * w[2]
	var r := Rect2(x - 2.0, z - 2.0, 4.0, 4.0); _tbox = r if _tbox.size == Vector2.ZERO else _tbox.merge(r)
## Накопленное — в карту высот; тело столкновений рельефа перестраивается целиком, поэтому не чаще раза в 1,5 с
func ground_apply(now := false) -> void:
	if _ter.is_empty(): return
	var T: Terrain = G.world.terrain; for k in _ter: T.h[k] += _ter[k]
	_ter.clear(); var x0 := int((_tbox.position.x + 1000.0) / C) >> 5; var x1 := int((_tbox.end.x + 1000.0) / C) >> 5; var z0 := int((_tbox.position.y + 1000.0) / C) >> 5; var z1 := int((_tbox.end.y + 1000.0) / C) >> 5
	for tz in range(z0, z1 + 1): for tx in range(x0, x1 + 1):
		var t: Tile = tiles.get(Vector2i(tx, tz)); if t == null: continue
		for j in N: for i in N: var k := j * N + i; t.b[k] = T.height_at((t.ix + i + 0.5) * C - 1000.0, (t.iz + j + 0.5) * C - 1000.0) + t.l[k]
		_touch(tx, tz)
	if _tt <= 0.0 or now: T._mark_dirty(_tbox.position.x, _tbox.position.y, _tbox.end.x, _tbox.end.y); _tbox = Rect2(); _tt = 1.5
## Рельеф изменён не слоем (взорван блок уступа): основание плиток — заново по карте высот
func rebase(r: Rect2) -> void:
	for key: Vector2i in tiles:
		var t: Tile = tiles[key]
		if not r.grow(8.0).intersects(Rect2(t.ix * C - 1000.0, t.iz * C - 1000.0, N * C, N * C)):
			continue
		for j: int in N:
			for i: int in N:
				t.b[j * N + i] = G.world.terrain.height_at((t.ix + i + 0.5) * C - 1000.0, (t.iz + j + 0.5) * C - 1000.0) + t.l[j * N + i]
		_touch(key.x, key.y)
## Слежавшийся слой отвала становится рельефом (бровка продвигается): вся плитка, кроме покрытия
func bake(p: Vector3, r: float) -> float:
	var m := 0.0
	for tz in range(int((p.z - r + 1000.0) / C) >> 5, (int((p.z + r + 1000.0) / C) >> 5) + 1): for tx in range(int((p.x - r + 1000.0) / C) >> 5, (int((p.x + r + 1000.0) / C) >> 5) + 1):
		var t: Tile = tiles.get(Vector2i(tx, tz)); if t == null: continue
		for k in N * N: if t.v[k] > 0.0 and t.pv[k] == 0: ground_add((t.ix + k % N + 0.5) * C - 1000.0, (t.iz + int(k / float(N)) + 0.5) * C - 1000.0, t.v[k]); m += t.v[k] * A * RHO_B; t.v[k] = 0.0
		_touch(tx, tz)
	ground_apply(true); return m

# ================= наезд =================
func cbr(x: float, z: float) -> float:
	var road: bool = G.world.roads.lift_at(x, z) > 0.0; var e = G.world.env_ctrl; return (60.0 if road else 18.0) * lerpf(1.0, 0.45, clampf(e.ground_wet if e != null else 0.0, 0.0, 1.0))      # щебёночное покрытие / отсыпка — ОЦЕНКА
## Сопротивление грунта вдавливанию камня поперечника d на глубину z, Н
static func f_ground(z: float, d: float, cb: float) -> float:
	if z <= 0.0: return 0.0
	var r := 0.85 * sqrt(maxf(z * (d - minf(z, d * 0.5)), 1e-6)); return 17.9e6 * cb / 100.0 * pow(4.0 * minf(1.0, z / (2.0 * r)), 0.6) * PI * r * r
## Предел прочности куска: точечное нагружение с размерным эффектом, Н. De — по сечению куска (≈ 0,82 размера)
func p_fail(i: int) -> float: var de := 0.82 * size[i]; return is50[i] * pow(0.05 / de, 0.45) * de * de
## Сила шины на камень: давление на площади с учётом протектора + обжатие каркаса вокруг выступа; не больше нагрузки колеса. Возвращает [сила, на сколько приподнято колесо]
static func f_tyre(hp: float, d: float, F: float, pt: float) -> Array:
	var a := PI / 4.0 * pow(0.7 * d + 2.0 * T_TREAD, 2.0); var f := (pt + K_WRAP * maxf(0.0, hp)) * a; return [minf(f, F), maxf(0.0, hp - maxf(0.0, F / a - pt) / K_WRAP)]
## Камень под колесом (гусеницей): раздавлен, вдавлен или цел. hard_ — стальная гусеница
func press(i: int, F: float, pt: float, hard_: bool, who: String) -> String:
	var d := size[i]; var o := xf[i].origin; var cb := cbr(o.x, o.z); var pf := p_fail(i) * (1.0 if hard_ else K_SOFT); var a := 0.0; var b := minf(d * 0.9, hh[i] + 0.0); var ft := func(z: float) -> float: return F if hard_ else f_tyre(hh[i] - z, d, F, pt)[0]
	if hh[i] <= 0.012: return ""
	for n in 14:
		var m := (a + b) * 0.5
		if f_ground(emb[i] + m, d, cb) < ft.call(m): a = m
		else: b = m
	var f: float = ft.call(a); var r := {"i": i, "d": d, "кг": kg[i], "F": f, "Pf": pf, "z": a, "who": who}
	if f >= pf: r["исход"] = "раздавлен"; _event(r); crush(i); return "crush"
	if a > 0.002:
		if st[i] == 2: _still(i)
		emb[i] += a; hh[i] -= a; xf[i].origin.y -= a; _redraw(i); r["исход"] = "вдавлен"; _event(r); return "press"
	return "ok"
func _still(i: int) -> void: act.erase(i); PhysicsServer3D.free_rid(rid[i]); rid[i] = RID(); st[i] = 1; vel[i] = Vector3.ZERO; _put(i)
func _event(r: Dictionary) -> void:
	events.append(r); if events.size() > 4000: events = events.slice(2000)
	if log_on: print("  НАЕЗД %s: камень %.2f м %.1f кг — %s | сила %.0f кН, предел %.0f кН, вдавливание %.0f мм" % [r.who, r.d, r["кг"], r["исход"], r.F / 1000.0, r.Pf / 1000.0, r.get("z", 0.0) * 1000.0])
## Раздавить: 4…7 обломков и мелочь, сумма масс равна массе камня; обломки лежат на месте камня
func crush(i: int) -> void:
	var o := xf[i].origin; var g := hard(o.x, o.z, o.y); var d := size[i]; var m := kg[i]; drop_rec(i); var fine := m * FINES; var n := _rng.randi_range(4, 7); var w := []; var tot := 0.0
	for q in n: var x := pow(_rng.randf_range(0.25, 1.0), 2.0); w.append(x); tot += x
	for q in n:
		var mm: float = (m - m * FINES) * w[q] / tot; var k := _rng.randi() % RockLoad.VARIANTS; var s := pow(mm / (RockLoad._vol[k] * RockLoad.DENSITY), 1.0 / 3.0)
		if s < DMIN: fine += mm; continue
		var an := TAU * (q + _rng.randf()) / n; var rr := d * (0.15 + 0.40 * _rng.randf()); var bs := Basis(Vector3.UP, _rng.randf() * TAU) * Basis(Vector3.RIGHT, _rng.randf_range(-0.3, 0.3)); var low := 1e9; for u: Vector3 in RockLoad._hull[k]: low = minf(low, (bs * u).y)
		var p := Vector3(o.x + cos(an) * rr, 0.0, o.z + sin(an) * rr); p.y = hard(p.x, p.z, g + 0.2) - low * s; take(k, s, mm, Transform3D(bs, p))
	pour(Vector3(o.x, g, o.z), fine, maxf(0.3, d * 0.8), false); var dc := DustClouds.get_me(); if dc != null: dc.puff(o, DustClouds.drop_g(m, 2.0, dc.wet()) * 3.0, 0.4 + d, Vector3(0, 0.5, 0))

func _trucks() -> Array:
	var a := []; for v in (G.world.vehicles as Array) + extra: if is_instance_valid(v) and v is VehicleBody3D and not a.has(v): a.append(v)
	return a
func _any(p: Vector3, r: float) -> bool:
	for cx in range(floori((p.x - r) / CELL), floori((p.x + r) / CELL) + 1): for cz in range(floori((p.z - r) / CELL), floori((p.z + r) / CELL) + 1):
		var c: Cell = cells.get(Vector2i(cx, cz)); if c != null and not c.ids.is_empty(): return true
		if tiles.has(Vector2i(int((cx * CELL + 1000.0) / C) >> 5, int((cz * CELL + 1000.0) / C) >> 5)): return true
	return false
func _vehicles(dt: float) -> void:
	_mask_t -= dt
	if _mask_t <= 0.0: _mask_t = 1.0; for v in _trucks(): v.collision_mask |= L_LOOSE | L_CAP
	if cells.is_empty() and tiles.is_empty(): return
	for v in _trucks():
		var p: Vector3 = v.global_position; if v.freeze or not _any(p, 7.0): continue
		var f: Vector3 = v.global_transform.basis.z; f.y = 0.0; f = f.normalized(); var sp: float = v.linear_velocity.dot(f); if absf(sp) < 0.05: continue
		var hd: HaulDrive = v.hd if v is HaulTruck else null; var n: int = v.wheels.size()
		for k in n:
			var w: VehicleWheel3D = v.wheels[k]; var q := w.global_position; var F: float = hd.tyre[k] * HaulDrive.K_TIRE if hd != null else v.mass * 9.81 / n
			_wheel(v, w, k, q, f, sp, W_TYRE if hd != null else 0.4, F, P_TYRE if hd != null else 4.0e5, w.wheel_radius, L_PATCH, false, dt)
	for v in (G.world.vehicles as Array) + extra:
		if not (v is AuxVehicle) or not is_instance_valid(v) or absf(v.v_cur) < 0.05 or not _any(v.global_position, 6.0): continue
		var f: Vector3 = v.fwd(); f.y = 0.0; f = f.normalized()
		if v.kind == "dozer":                                                       # гусеница 0,56 × 3,15 м, 0,105 МПа (каталог Shantui SD32: 37,2 т); на камень приходится нагрузка 2–3 катков из 7 — ОЦЕНКА
			for sx in [-1.07, 1.07]: _wheel(v, null, 10 + int(sx > 0.0), v.global_transform * Vector3(sx, 0.4, 0.3), f, v.v_cur, 0.56, 37200.0 * 9.81 / 6.0, 1.05e5, 0.4, 3.15, true, dt)
		elif AUX.has(v.kind):
			var a: Array = AUX[v.kind]; var k := 0
			for w in v.wheel_nodes: _wheel(v, null, k, (w[0] as Node3D).global_position, f, v.v_cur, a[2], a[0] * 9.81 / a[1], a[3], float(w[1]), 0.35, false, dt); k += 1

func _wheel(veh, w: VehicleWheel3D, k: int, p: Vector3, f: Vector3, sp: float, W: float, F: float, pt: float, R: float, L: float, steel: bool, dt: float) -> void:
	if not tiles.is_empty(): _compact(veh, p, f, W, L, pt, absf(sp) * dt)
	var r := Vector3(-f.z, 0, f.x); var ids := near(p, maxf(1.9, L * 0.5 + 0.6)); for i in act: if absf(xf[i].origin.x - p.x) < 1.9 and absf(xf[i].origin.z - p.z) < 1.9: ids.append(i)
	for i in ids:
		var o := xf[i].origin; var al := (o - p).dot(f); var lt := (o - p).dot(r); var d := size[i]; var key := Vector3i(veh.get_instance_id() & 0x7fffffff, k, i); if st[i] == 2: _measure(i)
		if o.y - p.y > 0.2 or p.y - R - o.y > 1.0 or absf(lt) > W * 0.5 + 0.35 * d: _under.erase(key); continue
		var c: Cap = caps.get(i); var on: bool = c != null and w != null and w.is_in_contact() and w.get_contact_body() == c.body; if on: _climb(i, c, veh, w, f, r, lt, sp, W, F, dt)      # с первого касания: там огибающая круче всего
		if absf(al) > L * 0.5 + 0.12 * d:
			_under.erase(key)
			if w != null and al * signf(sp) > 0.0 and al * signf(sp) < 1.9: _cap(i, veh, f * signf(sp), W, F, pt, R)
			continue
		if _under.has(key):                                                         # уже под колесом: проверяется только рост нагрузки
			if F > float(_under[key]) * 1.15: _under[key] = F; press(i, F, pt, steel, veh.number)
			continue
		if c != null and not on: continue                                           # колесо ещё не встало на крупный камень
		_under[key] = F; var off := (absf(lt) - (W * 0.5 - 0.15 * d)) / d
		if off > 0.0 and hh[i] > 0.35 * d and not steel:                            # камень под плечом шины: обжатый каркас выталкивает его вбок; в разлёт уходит 3 % упругой энергии — ОЦЕНКА
			var a := PI / 4.0 * pow(0.7 * d + 2.0 * T_TREAD, 2.0); var cx := minf(minf(hh[i] * 0.5, 0.12), F / (K_WRAP * a)); var e := 0.5 * K_WRAP * a * cx * cx; var ve := minf(8.0, sqrt(2.0 * 0.03 * e / maxf(0.2, kg[i])))
			if ve < 0.4: press(i, F, pt, steel, veh.number); continue               # тяжёлый камень упругостью шины не сдвинуть
			var u := (r * signf(lt) + Vector3.UP * 0.25 + f * 0.2 * signf(sp)) * ve; if st[i] == 1: wake(i, u)
			else: PhysicsServer3D.body_set_state(rid[i], PhysicsServer3D.BODY_STATE_LINEAR_VELOCITY, u)
			_event({"i": i, "d": d, "кг": kg[i], "F": F, "Pf": p_fail(i) * K_SOFT, "who": veh.number, "исход": "вытолкнут вбок, %.1f м/с" % ve}); continue
		press(i, F, pt, steel, veh.number)

## Огибающая: ось колеса радиуса R идёт над выступом высоты h по дуге y = h − R + √(R² − s²). Луч колеса (VehicleWheel3D) встречает эту дугу, как настоящая шина — камень:
## высота и нормаль те же, поэтому и подъём, и толчок назад — от подвески и массы, без отдельной анимации
func _cap(i: int, veh, f: Vector3, W: float, F: float, pt: float, R: float) -> void:
	var c: Cap = caps.get(i); if c != null: c.t = clock; return
	var h: float = f_tyre(hh[i] - thick(xf[i].origin.x, xf[i].origin.z) * 0.8, size[i], F, pt)[1]; if h < 0.04: return
	h = minf(h, R * 0.92); c = Cap.new(); c.i = i; c.f = f; c.lift = h; c.t = clock; c.y = xf[i].origin.y; var o := xf[i].origin; var g := hard(o.x, o.z, o.y); var sb := StaticBody3D.new(); sb.collision_layer = L_CAP; sb.collision_mask = 0; var hw := W * 0.5 + 0.35 * size[i]; var pts: PackedVector3Array = []
	var s1 := sqrt(maxf(0.0, 2.0 * R * h - h * h)); for n in range(-8, 9): var s := s1 * n / 8.0; var y := h - R + sqrt(maxf(0.0, R * R - s * s)); for x in [-hw, hw]: pts.append(Vector3(x, y, s))
	for x in [-hw, hw]: for s in [-s1, s1]: pts.append(Vector3(x, -0.3, s))
	var cs := CollisionShape3D.new(); var sh := ConvexPolygonShape3D.new(); sh.points = pts; sh.margin = 0.0; cs.shape = sh; sb.add_child(cs); add_child(sb); sb.global_transform = Transform3D(Basis(Vector3.UP.cross(f), Vector3.UP, f), Vector3(o.x, g, o.z)); c.body = sb; caps[i] = c
func _uncap(i: int) -> void: if caps.has(i): (caps[i] as Cap).body.queue_free(); caps.erase(i)
## Колесо стоит на огибающей: толкающая сила больше трения и упора в грунт — камень едет перед колесом, меньше — зажат, и машина через него переваливается
func _climb(i: int, c: Cap, veh, w: VehicleWheel3D, f: Vector3, r: Vector3, lt: float, sp: float, W: float, F: float, _dt: float) -> void:
	c.t = clock; var n := w.get_contact_normal(); var tn := Vector2(n.x, n.z).length() / maxf(0.15, n.y); var fwd_ := -Vector3(n.x, 0, n.z).dot(f * signf(sp)) > 0.0
	var hold := MU_G * (F + kg[i] * 9.81) + f_ground(emb[i], size[i], cbr(xf[i].origin.x, xf[i].origin.z)) * 0.5
	if fwd_ and F * tn > hold:
		var u := f * sp * 1.02 + r * signf(lt) * absf(sp) * 0.5 * clampf(absf(lt) / (W * 0.5) - 0.3, 0.0, 1.0)
		if st[i] == 1: wake(i, u); _event({"i": i, "d": size[i], "кг": kg[i], "F": F * tn, "Pf": p_fail(i) * K_SOFT, "who": veh.number, "исход": "сдвинут колесом"})
		else: var cur: Vector3 = vel[i]; PhysicsServer3D.body_set_state(rid[i], PhysicsServer3D.BODY_STATE_LINEAR_VELOCITY, Vector3(u.x, minf(cur.y, 0.5), u.z))
		qt[i] = 0.0; veh.apply_force(f * signf(sp) * (F * tn - hold), w.get_contact_point() - veh.global_position)      # камень поехал: он упирается не сильнее трения и упора в грунт, лишний отпор огибающей снимается
	elif st[i] == 2: PhysicsServer3D.body_set_state(rid[i], PhysicsServer3D.BODY_STATE_LINEAR_VELOCITY, Vector3(0, minf(0.0, vel[i].y), 0)); PhysicsServer3D.body_set_state(rid[i], PhysicsServer3D.BODY_STATE_ANGULAR_VELOCITY, Vector3.ZERO)      # зажат между шиной и дорогой

## Уплотнение прокаткой: за один проход выбирается 1 − e^(−1,2·√(p/0,7 МПа)) остатка разрыхления (шина ≈ 70 %, гусеница ≈ 37 %) — ОЦЕНКА. Работа уплотнения тормозит машину
func _compact(veh, p: Vector3, f: Vector3, W: float, L: float, pt: float, ds: float) -> void:
	var k := 1.0 - exp(-1.2 * sqrt(pt / 7.0e5) * ds / L); var ex := absf(f.x) * L * 0.5 + absf(f.z) * W * 0.5; var ez := absf(f.z) * L * 0.5 + absf(f.x) * W * 0.5; var work := 0.0
	for iz in range(int((p.z - ez + 1000.0) / C), int((p.z + ez + 1000.0) / C) + 1): for ix in range(int((p.x - ex + 1000.0) / C), int((p.x + ex + 1000.0) / C) + 1):
		var t: Tile = tiles.get(Vector2i(ix >> 5, iz >> 5)); if t == null: continue
		var c := (iz - t.iz) * N + ix - t.ix; if t.v[c] < 1e-4: continue
		var x := (ix + 0.5) * C - 1000.0 - p.x; var z := (iz + 0.5) * C - 1000.0 - p.z; if absf(x * f.x + z * f.z) > L * 0.5 + 0.12 or absf(-x * f.z + z * f.x) > W * 0.5 + 0.12: continue
		var ns := t.s[c] - (t.s[c] - KR_MIN) * k; work += t.v[c] * (t.s[c] - ns) * A * pt; t.s[c] = ns; t.dirty = true
	if work > 0.0 and ds > 0.0 and veh is RigidBody3D: veh.apply_central_force(-veh.linear_velocity.normalized() * minf(work / ds, 60000.0))

# ================= шаг =================
## Опора камня в рыхлом слое: пока он погружён глубже 0,4 поперечника, слой выталкивает (несущая способность растёт с глубиной), движение вязкое — ОЦЕНКА
func _buoy(i: int, v: Vector3) -> void:
	var o := xf[i].origin; var t := _tile_at(o.x, o.z); if t == null: return
	var k := (int((o.z + 1000.0) / C) - t.iz) * N + int((o.x + 1000.0) / C) - t.ix; var h := t.v[k] * t.s[k]; if h < 0.02: return
	var d := t.b[k] + h - (o.y - size[i] * 0.38); if d <= 0.0: return
	var m := kg[i]; var z := d / size[i]; PhysicsServer3D.body_apply_central_force(rid[i], Vector3(-v.x, -v.y, -v.z) * m * 6.0 * minf(1.0, z) + Vector3.UP * m * 9.81 * clampf(z / 0.4, 0.0, 1.6))
func _physics_process(dt: float) -> void:
	var t0 := Time.get_ticks_usec(); clock += dt; _tt -= dt; var quiet := []
	for i in act:
		var x: Transform3D = PhysicsServer3D.body_get_state(rid[i], PhysicsServer3D.BODY_STATE_TRANSFORM); var v: Vector3 = PhysicsServer3D.body_get_state(rid[i], PhysicsServer3D.BODY_STATE_LINEAR_VELOCITY); xf[i] = x; vel[i] = v
		if v.length_squared() > 0.0036: qt[i] = 0.0; _buoy(i, v)
		else:
			qt[i] += dt; if qt[i] > 0.8: quiet.append(i)
	for i in act.duplicate(): if vel[i].length_squared() > 0.16: for j in near(xf[i].origin, size[i] * 0.5 + 0.45): wake(j)       # летящий камень будит лежащих на пути
	if not hot.is_empty(): hot = hot.filter(func(h): return h[2] > clock)
	for i in quiet:
		var keep := false; for h in hot: if (h[0] as Vector3).distance_to(xf[i].origin) < h[1]: keep = true; break
		if not keep and not caps.has(i): act.erase(i); _rest(i)
	_vehicles(dt); _do_slump(); ground_apply()
	for i in caps.keys():
		var c: Cap = caps[i]; if clock - c.t > 1.5: _uncap(i); continue
		var o := xf[i].origin; c.body.global_position = Vector3(o.x, c.body.global_position.y, o.z)
	var ot: Tile = null; for t: Tile in tiles.values(): if t.dirty and clock - t.t_up > 0.2 and (ot == null or t.t_up < ot.t_up): ot = t
	if ot != null: _tile_up(ot)                                                 # не больше одной плитки за шаг: самая давняя
	var q := (Time.get_ticks_usec() - t0) / 1000.0; ms = lerpf(ms, q, 0.05); ms_max = maxf(ms_max, q)
func _process(_dt: float) -> void:
	if not _views.is_empty(): _view_step()
	var n := PackedInt32Array(); n.resize(_amm.size())
	for i in act: n[kind[i]] += 1
	for k in _amm.size():
		var m: MultiMesh = _amm[k]; if m.instance_count < n[k]: m.instance_count = n[k] + 16
		m.visible_instance_count = n[k]; n[k] = 0
	for i in act: var k := kind[i]; _amm[k].set_instance_transform(n[k], _vis(i)); _amm[k].set_instance_color(n[k], _tint(i)); _amm[k].set_instance_custom_data(n[k], Color(0, 0, 0, 0)); n[k] += 1

## Сетка, тело и щебёнка плитки. Щебёнка (до 8 камешков на клетку) — видимая часть того же объёма: нет слоя — нет и камешков
func _tile_up(t: Tile) -> void:
	t.dirty = false; t.t_up = clock; var M := N + 3; var W := load_win(t.ix - 1, t.iz - 1, M, M, false); var B: PackedFloat32Array = W[0]; var V: PackedFloat32Array = W[1]; var S: PackedFloat32Array = W[2]; var H := PackedFloat32Array(); H.resize(M * M); var mx := 0.0
	for k in M * M:
		var h := V[k] * S[k]; if is_nan(B[k]): B[k] = t.b[clampi(int(k / float(M)) - 1, 0, N - 1) * N + clampi(k % M - 1, 0, N - 1)]
		if h > mx: mx = h
		H[k] = B[k] + (h if h > 0.012 else -0.04 + h)                                # для тела столкновений: тоньше 12 мм — колесо едет по полотну
	if mx <= 0.012 and not t.full: if t.sb != null: t.sb.collision_layer = 0
	if mx > 0.012:
		if t.sb == null: t.sb = StaticBody3D.new(); t.sb.collision_mask = 0; var cs := CollisionShape3D.new(); t.hs = HeightMapShape3D.new(); t.hs.map_width = N + 1; t.hs.map_depth = N + 1; cs.shape = t.hs; cs.scale = Vector3(C, 1, C); t.sb.add_child(cs); add_child(t.sb); t.sb.global_position = Vector3((t.ix + 16.5) * C - 1000.0, 0, (t.iz + 16.5) * C - 1000.0)
		var D := PackedFloat32Array(); D.resize((N + 1) * (N + 1)); for j in N + 1: for i in N + 1: D[j * (N + 1) + i] = H[(j + 1) * M + i + 1]
		t.hs.map_data = D; t.sb.collision_layer = L_LOOSE
	t.full = mx > 0.0
	if not _head: t.want = [t.ix, t.iz, B, V, S, t.l.duplicate(), mx]; _views[t] = true      # вид — в рабочем потоке: 15…27 мс счёта не задерживают кадр

## Вид плиток: готовое — на экран, ожидающее — в работу (у плитки не больше одной работы сразу)
var _views := {}
func _view_step(wait := false) -> void:
	for t: Tile in _views.keys():
		if t.job >= 0:
			if not wait and not WorkerThreadPool.is_task_completed(t.job): continue
			WorkerThreadPool.wait_for_task_completion(t.job); t.job = -1; if not wait: _view_show(t, t.out[0])
		if t.want.is_empty() or wait: _views.erase(t); continue
		t.out = [null]; t.job = WorkerThreadPool.add_task(_view_make.bind(t.want, t.out)); t.want = []
static func _fr(q: float) -> float: return fposmod(sin(q) * 43758.5453, 1.0)
## Сетка слоя и куски. Куски (до 12 на клетку) — видимая часть того же объёма: нет слоя — нет и кусков. Только свои копии массивов: работает вне главного потока
static func _view_make(w: Array, out: Array) -> void:
	var B: PackedFloat32Array = w[2]; var V: PackedFloat32Array = w[3]; var S: PackedFloat32Array = w[4]; var L: PackedFloat32Array = w[5]; var tx: int = w[0]; var tz: int = w[1]; var M := N + 3; var n1 := N + 1; var ox := tx * C - 1000.0; var oz := tz * C - 1000.0; var ar := []; var F := PackedFloat32Array()
	if float(w[6]) > 0.0008:
		var H := PackedFloat32Array(); H.resize(M * M); for k in M * M: H[k] = B[k] + V[k] * S[k] + 0.006      # слой на 6 мм над полотном, край и куски — по толщине (шейдер)
		var P := PackedVector3Array(); var Q := PackedVector3Array(); var K := PackedColorArray(); var U := PackedVector2Array(); var I := PackedInt32Array()
		for j in n1: for i in n1:
			var c := (j + 1) * M + i + 1; var h := V[c] * S[c]; var rg := (_fr(float((tx + i) * 127 + (tz + j) * 311)) - 0.5) * minf(0.05, h * 0.5)      # неровность поверхности — только вид
			P.append(Vector3(ox + (i + 0.5) * C, H[c] + rg, oz + (j + 0.5) * C)); Q.append(Vector3(H[c - 1] - H[c + 1], 2.0 * C, H[c - M] - H[c + M]).normalized())
			K.append(Color(clampf((KR - S[c]) / (KR - KR_MIN), 0.0, 1.0), 0, 0)); U.append(Vector2(h, float(L[mini(j, N - 1) * N + mini(i, N - 1)] > 0.03)))      # уплотнение, толщина, полотно дороги
		for j in N: for i in N: var a := j * n1 + i; var b := (j + 1) * M + i + 1; if maxf(maxf(V[b], V[b + 1]), maxf(V[b + M], V[b + M + 1])) > 0.0004: I.append_array([a, a + 1, a + n1, a + 1, a + n1 + 1, a + n1])
		if not I.is_empty(): ar.resize(Mesh.ARRAY_MAX); ar[Mesh.ARRAY_VERTEX] = P; ar[Mesh.ARRAY_NORMAL] = Q; ar[Mesh.ARRAY_COLOR] = K; ar[Mesh.ARRAY_TEX_UV] = U; ar[Mesh.ARRAY_INDEX] = I
	for j in N: for i in N:
		var c := (j + 1) * M + i + 1; var h := V[c] * S[c]; if h < 0.0004: continue
		var sd := float((tx + i) * 7 + (tz + j) * 1931); var n := clampf(h / 0.005, 0.0, 12.0); var pv := float(L[j * N + i] <= 0.03)
		for q in int(n) + int(_fr(sd) < fposmod(n, 1.0)):                             # куски до 7 см (крупнее — отдельные камни журнала); в толстом слое крупнее, утоплены наполовину
			var a := _fr(sd + q * 3.1); var b := _fr(sd + q * 5.7); var e := _fr(sd + q * 9.3); var s := 0.018 + (0.018 + 0.034 * minf(1.0, h / 0.05)) * e * e; var y := maxf(h + s * 0.04, s * 0.32); var g := 0.80 + 0.34 * b
			var X := Basis(Vector3(a - 0.5, b - 0.5, _fr(sd + q * 2.3) - 0.5).normalized(), TAU * e) * Basis.from_scale(Vector3(s, s * (0.7 + 0.3 * b), s * (0.75 + 0.3 * a)))
			F.append_array(PackedFloat32Array([X.x.x, X.y.x, X.z.x, ox + (i + a) * C, X.x.y, X.y.y, X.z.y, B[c] + y, X.x.z, X.y.z, X.z.z, oz + (j + b) * C, g, g, g, 1.0, (y - h) / s, pv, 1.0, 0.0]))
	out[0] = [ar, F, w[6], ox, oz]
func _view_show(t: Tile, r: Array) -> void:
	if t.mi == null:
		if _lmat.get_shader_parameter("noise_tex") == null: _lmat.set_shader_parameter("noise_tex", G.world.roads.road_mats["haul"].get_shader_parameter("noise_tex"))      # тот же шум, что у полотна
		t.mi = MeshInstance3D.new(); t.mi.material_override = _lmat; add_child(t.mi); var mm := MultiMesh.new(); mm.transform_format = MultiMesh.TRANSFORM_3D; mm.use_colors = true; mm.use_custom_data = true; mm.mesh = RockShapes.small(t.ix * 7 + t.iz); t.pm = MultiMeshInstance3D.new(); t.pm.multimesh = mm; t.pm.material_override = _mat; t.pm.visibility_range_end = 160.0; add_child(t.pm)
	var am: ArrayMesh = null; if not r[0].is_empty(): am = ArrayMesh.new(); am.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, r[0])
	t.mi.mesh = am; t.mi.visible = am != null; t.mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON
	var F: PackedFloat32Array = r[1]; var mp := t.pm.multimesh; mp.instance_count = int(F.size() / 20.0); t.pm.visible = not F.is_empty(); if not F.is_empty(): mp.buffer = F
	t.pm.custom_aabb = AABB(Vector3(float(r[3]), -200, float(r[4])), Vector3(8.5, 400, 8.5))

# ================= сохранение =================
static func _z(b: PackedByteArray) -> Array: return [b.size(), Marshalls.raw_to_base64(b.compress(FileAccess.COMPRESSION_ZSTD))] if not b.is_empty() else [0, ""]
static func _u(a) -> PackedByteArray: return Marshalls.base64_to_raw(str(a[1])).decompress(int(a[0]), FileAccess.COMPRESSION_ZSTD) if a is Array and int(a[0]) > 0 else PackedByteArray()
func to_dict() -> Dictionary:
	ground_apply(true); var I := PackedInt32Array(); var F := PackedFloat32Array()
	for i in kind.size():
		if st[i] == 0: continue
		var q := xf[i].basis.get_rotation_quaternion(); var o := xf[i].origin; var v := vel[i]; I.append_array([kind[i], st[i]]); F.append_array([size[i], is50[i], emb[i], hh[i], o.x, o.y, o.z, q.x, q.y, q.z, q.w, v.x, v.y, v.z])
	var KG := PackedFloat64Array(); for i in kind.size(): if st[i] > 0: KG.append(kg[i])
	var tl := []; for t: Tile in tiles.values(): tl.append([t.ix, t.iz, _z(t.v.to_byte_array()), _z(t.s.to_byte_array()), _z(t.l.to_byte_array()), _z(t.pv)])
	var T: Terrain = G.world.terrain; var hi := PackedInt32Array(); var hv := PackedFloat32Array(); for k in T.h.size(): if T.h[k] != T.original[k]: hi.append(k); hv.append(T.h[k])      # отсыпка, срезка, взрывы: рельеф тоже помнит
	return {"ver": 1, "i": _z(I.to_byte_array()), "f": _z(F.to_byte_array()), "kg": _z(KG.to_byte_array()), "tiles": tl, "hi": _z(hi.to_byte_array()), "hv": _z(hv.to_byte_array()), "ground_kg": ground_kg, "in_kg": in_kg}
func from_dict(d: Dictionary) -> void:
	if d.is_empty(): return
	var T: Terrain = G.world.terrain; var hi := _u(d.hi).to_int32_array(); var hv := _u(d.hv).to_float32_array(); for n in hi.size(): T.h[hi[n]] = hv[n]
	if not hi.is_empty(): T._mark_dirty(Layout.WORLD_MIN, Layout.WORLD_MIN, Layout.WORLD_MAX, Layout.WORLD_MAX)
	for a in d.tiles:
		var t := Tile.new(); t.ix = int(a[0]); t.iz = int(a[1]); t.v = _u(a[2]).to_float32_array(); t.s = _u(a[3]).to_float32_array(); t.l = _u(a[4]).to_float32_array(); t.pv = _u(a[5]); t.b.resize(N * N)
		for j in N: for i in N: t.b[j * N + i] = T.height_at((t.ix + i + 0.5) * C - 1000.0, (t.iz + j + 0.5) * C - 1000.0) + t.l[j * N + i]
		tiles[Vector2i(t.ix >> 5, t.iz >> 5)] = t
	var I := _u(d.i).to_int32_array(); var F := _u(d.f).to_float32_array(); var K := _u(d.kg).to_float64_array()
	for n in K.size():
		var o := n * 14; var x := Transform3D(Basis(Quaternion(F[o + 7], F[o + 8], F[o + 9], F[o + 10]).normalized()), Vector3(F[o + 4], F[o + 5], F[o + 6])); var i := take(I[n * 2], F[o], K[n], x, Vector3(F[o + 11], F[o + 12], F[o + 13]) if I[n * 2 + 1] == 2 else Vector3.INF, F[o + 1]); emb[i] = F[o + 2]; if I[n * 2 + 1] == 1: hh[i] = F[o + 3]
	ground_kg = float(d.ground_kg); in_kg = float(d.in_kg)
