extends Node3D
## Мусор по всей территории и дорогам (заказчик 25.12.2026: «больше мусора для естественности: листья, ветки,
## бумажки — объёмные и взаимодействуют с ветром»). Места — по тому, откуда он берётся: кромки дорог и обочины,
## под кронами деревьев, дворы и площадки, городок. Движение и ветер — общие с Litter (предметы добавляются в него),
## меши веток, соломы и картона строятся здесь. Участки 48 м со своей дальностью видимости.

const CHUNK := 48.0
## Дальность видимости по размеру: дальше предмет меньше двух пикселей и в 4K
const FAR := {"straw": 40.0, "butt": 40.0, "wrap": 60.0, "leaf": 60.0, "twig": 60.0, "branch": 90.0, "sheet": 90.0, "card": 90.0, "paper": 90.0, "cup": 90.0, "bag": 90.0}

var T: Terrain
var tg: TownGround
var lt: Litter
var rng := RandomNumberGenerator.new()
var meshes: Dictionary = {}
var items: Array = []
var indoor: Dictionary = {}     # клетки 1 м под крышей: в помещения мусор не кладётся
var mms: Array = []

func setup(t: Terrain, g: TownGround, l: Litter) -> void:
	T = t; tg = g; lt = l; rng.seed = 5150; name = "LitterField"
	var t0 := Time.get_ticks_msec()
	meshes = TownGreen.lib("litter.glb").duplicate()
	for i in 4: meshes["twig_%d" % i] = _twig()
	for i in 3: meshes["straw_%d" % i] = _straw()
	for i in 2: meshes["card_%d" % i] = _card()
	for i in 4: meshes["sheet_%d" % i] = _sheet(i)
	for i in 3: meshes["branch_%d" % i] = _branch()
	add_to_group("litter_field")
	_indoor_cells()
	_roads()
	_trees()
	_yards()
	_town()
	_build()
	lt.adopt(items)
	print("мусор по территории: ", items.size(), " предметов за ", Time.get_ticks_msec() - t0, " мс")
	if OS.get_cmdline_user_args().has("--litter"):      # отладка: где лежит гуще всего
		var count: Dictionary = {}
		for it: Dictionary in items:
			var cell := Vector2i(floori(it.p.x / 3.0), floori(it.p.z / 3.0))
			count[cell] = int(count.get(cell, 0)) + 1
		var top: Array = count.keys()
		top.sort_custom(func(u, v): return count[u] > count[v])
		print("СОР ", top.slice(0, 14).map(func(cell): return [Vector2(cell) * 3.0 + Vector2(1.5, 1.5), count[cell]]))

# ---------- где лежит ----------
func _put(k: String, p: Vector2) -> void:
	if TownGround.kind_at(p.x, p.y) == TownGround.HOUSE or indoor.has(Vector2i(floori(p.x), floori(p.y))):
		return
	var it: Dictionary = lt._item(k, p)
	it.p.y = tg.road_y(p.x, p.y)
	it["home"] = it.p
	items.append(it)

func _indoor_cells() -> void:
	for r: RoomSet in RoomSet.all:
		if not is_instance_valid(r) or not r.is_inside_tree():
			continue
		for z: Dictionary in r.zones:
			var b: Array = z.box
			var box: AABB = r.global_transform * AABB(Vector3(b[0], b[1], b[2]), Vector3(b[3] - b[0], b[4] - b[1], b[5] - b[2]))
			for x in range(floori(box.position.x), ceili(box.end.x)):
				for zz in range(floori(box.position.z), ceili(box.end.z)):
					indoor[Vector2i(x, zz)] = true

## Видимая доля по качеству графики: порядок предметов в участке перемешан, доля ложится равномерно
func quality(lvl: int) -> void:
	var share: float = [0.35, 0.7, 1.0][clampi(lvl, 0, 2)]
	for mm: MultiMesh in mms:
		mm.visible_instance_count = int(ceilf(mm.instance_count * share))

## Что попадается: [вид, вес]
func _pick(table: Array) -> String:
	var sum := 0.0
	for e: Array in table:
		sum += float(e[1])
	var r := rng.randf() * sum
	for e: Array in table:
		r -= float(e[1])
		if r <= 0.0:
			return e[0]
	return table[0][0]

## Дороги с покрытием: у кромки и на обочине гуще (ветер и колёса сгоняют), на полотне — редко
func _roads() -> void:
	var table := [["leaf", 40.0], ["straw", 24.0], ["twig", 16.0], ["sheet", 6.0], ["paper", 4.0], ["wrap", 6.0], ["butt", 4.0], ["cup", 0.8], ["card", 0.8], ["branch", 0.6], ["bag", 0.4]]
	for e: Dictionary in tg.R.edges:
		if not e.type in ["main", "yard", "service"]:
			continue
		var pts: Array = e.pts
		var hw: float = float(e.w) / 2.0
		for i in range(1, pts.size()):
			var a := Vector2(pts[i - 1].x, pts[i - 1].z)
			var b := Vector2(pts[i].x, pts[i].z)
			var d := (b - a).normalized()
			var n := Vector2(-d.y, d.x)
			var steps := int(a.distance_to(b) / 0.45 + rng.randf())
			for s in steps:
				var c := a.lerp(b, rng.randf())
				# пятнами: где-то кучно, где-то чисто
				var spot := TownGround.lf((c / 6.0).floor())
				if rng.randf() > 0.25 + 1.1 * smoothstep(0.35, 0.85, spot):
					continue
				var side := 1.0 if rng.randf() < 0.5 else -1.0
				var off := hw + rng.randfn(0.25, 0.55)
				if rng.randf() < 0.12:
					off = rng.randf_range(0.0, hw)
				var p := c + n * side * off
				for k in (1 + int(rng.randf() * 4.0 * spot)):
					_put(_pick(table), p + Vector2(rng.randfn(0.0, 0.22), rng.randfn(0.0, 0.22)))

## Под кронами: сухие листья (россыпью и наносами), веточки и пара крупных обломанных веток
func _trees() -> void:
	var table := [["leaf", 60.0], ["twig", 24.0], ["straw", 16.0]]
	for q: Array in TownGreen.me.trees:
		var c := Vector2(q[0], q[1])
		var rad := 2.6 * float(q[3])
		for i in rng.randi_range(70, 110):
			var a := rng.randf() * TAU
			var r := 0.25 + rad * sqrt(rng.randf())
			_put(_pick(table), c + Vector2(cos(a), sin(a)) * r)
		for d in rng.randi_range(2, 4):
			var a := rng.randf() * TAU
			var heart := c + Vector2(cos(a), sin(a)) * rng.randf_range(0.4, rad)
			for i in rng.randi_range(14, 28):
				_put("leaf" if rng.randf() < 0.85 else "twig", heart + Vector2(rng.randfn(0.0, 0.18), rng.randfn(0.0, 0.18)))
		for i in rng.randi_range(1, 4):
			var a := rng.randf() * TAU
			_put("branch", c + Vector2(cos(a), sin(a)) * rng.randf_range(0.5, rad))

## Дворы и площадки с покрытием: картон, бумага, стаканчики — около людей
func _yards() -> void:
	var table := [["straw", 20.0], ["leaf", 26.0], ["twig", 10.0], ["sheet", 12.0], ["paper", 8.0], ["wrap", 10.0], ["butt", 10.0], ["cup", 2.0], ["card", 2.0], ["branch", 0.5], ["bag", 0.8]]
	for pd: Array in Layout.PAVED:
		if pd[4] == "haul":
			continue
		var area: float = (float(pd[2]) - float(pd[0])) * (float(pd[3]) - float(pd[1]))
		for i in int(area * 0.045):
			var p := Vector2(rng.randf_range(pd[0], pd[2]), rng.randf_range(pd[1], pd[3]))
			for k in rng.randi_range(1, 4):
				_put(_pick(table), p + Vector2(rng.randfn(0.0, 0.3), rng.randfn(0.0, 0.3)))

## Городок: дорожки и газоны (не только у борта)
func _town() -> void:
	var table := [["leaf", 44.0], ["twig", 20.0], ["straw", 16.0], ["sheet", 6.0], ["paper", 4.0], ["wrap", 5.0], ["butt", 4.0], ["branch", 1.0]]
	var n := 0
	while n < 5000:
		var p := Vector2(rng.randf_range(98.0, 340.0), rng.randf_range(130.0, 247.0))
		if not TownGround.zone(p.x, p.y):
			continue
		n += 1
		if TownGround.lf((p / 4.0).floor()) < 0.35:
			continue
		for k in rng.randi_range(1, 3):
			_put(_pick(table), p + Vector2(rng.randfn(0.0, 0.25), rng.randfn(0.0, 0.25)))

# ---------- отрисовка ----------
func _build() -> void:
	var by: Dictionary = {}
	for it: Dictionary in items:
		var key := [floori(it.p.x / CHUNK), floori(it.p.z / CHUNK), it.k, int(it.v)]
		if not by.has(key):
			by[key] = []
		it.i = by[key].size()
		by[key].append(it)
	for key: Array in by:       # перемешать: при сниженном качестве скрывается конец списка
		var L: Array = by[key]
		for i in range(L.size() - 1, 0, -1):
			var j := rng.randi() % (i + 1)
			var t: Dictionary = L[i]
			L[i] = L[j]
			L[j] = t
		for i in L.size():
			L[i].i = i
	var mats: Dictionary = {}
	var leaf_tex: Texture2D = load("res://assets/textures/plants/leaf_a_d.png")
	for key: Array in by:
		var L: Array = by[key]
		var k: String = key[2]
		if not mats.has(k):
			mats[k] = lt._mat(k)
		var o := Vector3((float(key[0]) + 0.5) * CHUNK, 0.0, (float(key[1]) + 0.5) * CHUNK)
		o.y = T.height_at(o.x, o.z)
		var mm := MultiMesh.new()
		mm.transform_format = MultiMesh.TRANSFORM_3D
		mm.use_custom_data = true
		mm.mesh = meshes["%s_%d" % [k, key[3]]]
		mm.instance_count = L.size()
		var mi := MultiMeshInstance3D.new()
		mi.multimesh = mm
		mi.position = o
		mi.material_override = mats[k]
		mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF      # тень — проекцией (ParticleShadows)
		mi.visibility_range_end = FAR.get(k, 60.0)
		mi.custom_aabb = AABB(Vector3(-CHUNK, -20.0, -CHUNK), Vector3(CHUNK * 2.0, 45.0, CHUNK * 2.0))
		mi.set_meta("rt", false)
		add_child(mi)
		mms.append(mm)
		for it: Dictionary in L:
			it["mm"] = mm
			it["o"] = o
			it["r2"] = rng.randf()
			lt._place(it)
		ParticleShadows.add(mi, 0.25 if k == "bag" else 0.6, leaf_tex if k == "leaf" else null)

# ---------- меши ----------
## Трубка вдоль ломаной: радиус убывает от r0 к r1; цвет — в вершинах
func _tube(st: SurfaceTool, pts: PackedVector3Array, r0: float, r1: float, sides: int, col: Color) -> void:
	var rings: Array = []
	for i in pts.size():
		var d := (pts[mini(i + 1, pts.size() - 1)] - pts[maxi(i - 1, 0)]).normalized()
		var u := d.cross(Vector3.UP).normalized()
		var v := u.cross(d).normalized()
		var r := lerpf(r0, r1, float(i) / float(pts.size() - 1))
		var ring: Array = []
		for s in sides:
			var a := TAU * float(s) / float(sides)
			var nr := u * cos(a) + v * sin(a)
			ring.append([pts[i] + nr * r * rng.randf_range(0.85, 1.15), nr])
		rings.append(ring)
	for i in range(1, rings.size()):
		for s in sides:
			var q := [rings[i - 1][s], rings[i][s], rings[i][(s + 1) % sides], rings[i - 1][(s + 1) % sides]]
			for idx in [0, 2, 1, 0, 3, 2]:
				st.set_color(col)
				st.set_normal(q[idx][1])
				st.set_uv(Vector2(float(s) / float(sides), float(i)))
				st.add_vertex(q[idx][0])
	for end in [0, rings.size() - 1]:       # торцы
		var c := pts[end]
		var out := (pts[end] - pts[1 if end == 0 else end - 1]).normalized()
		for s in sides:
			var i0: int = s if end != 0 else (s + 1) % sides
			var i1: int = (s + 1) % sides if end != 0 else s
			for v: Vector3 in [c, rings[end][i0][0], rings[end][i1][0]]:
				st.set_color(col * 1.7)
				st.set_normal(out)
				st.set_uv(Vector2.ZERO)
				st.add_vertex(v)

func _bent(from: Vector3, dir: Vector3, length: float, n: int, bend: float) -> PackedVector3Array:
	var pts := PackedVector3Array([from])
	var d := dir.normalized()
	var p := from
	for i in n:
		d = (d + Vector3(rng.randfn(0.0, bend), rng.randfn(0.0, bend * 0.25), rng.randfn(0.0, bend))).normalized()
		p += d * (length / float(n))
		p.y = maxf(p.y, from.y * 0.6)
		pts.append(p)
	return pts

## Обломанная веточка: кривой ствол и 2–3 отростка
func _twig() -> ArrayMesh:
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var length := rng.randf_range(0.15, 0.42)
	var r := rng.randf_range(0.0038, 0.0065)
	var col := Color(0.11, 0.08, 0.055).lerp(Color(0.23, 0.19, 0.14), rng.randf())
	var main := _bent(Vector3(-length * 0.5, r, 0.0), Vector3.RIGHT, length, 5, 0.22)
	_tube(st, main, r, r * 0.45, 5, col)
	for i in rng.randi_range(2, 3):
		var at := rng.randi_range(1, main.size() - 2)
		var side := 1.0 if rng.randf() < 0.5 else -1.0
		var sh := _bent(main[at], Vector3(rng.randf_range(0.5, 1.2), rng.randf_range(0.0, 0.25), side), length * rng.randf_range(0.2, 0.45), 3, 0.2)
		_tube(st, sh, r * 0.55, r * 0.2, 4, col * rng.randf_range(0.9, 1.2))
	return st.commit()

## Пучок сухих соломинок
func _straw() -> ArrayMesh:
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var base := rng.randf() * TAU
	for i in rng.randi_range(3, 7):
		var length := rng.randf_range(0.07, 0.20)
		var a := base + rng.randfn(0.0, 0.3)
		var from := Vector3(rng.randfn(0.0, 0.018), 0.0012 + 0.001 * float(i), rng.randfn(0.0, 0.018))
		var col := Color(0.42, 0.32, 0.13).lerp(Color(0.52, 0.45, 0.28), rng.randf()) * rng.randf_range(0.7, 1.05)
		_tube(st, _bent(from - Vector3(cos(a), 0, sin(a)) * length * 0.5, Vector3(cos(a), 0, sin(a)), length, 3, 0.14), 0.0022, 0.0011, 3, col)
	return st.commit()

## Крупная обломанная ветка: 0,5–0,9 м, с отростками второго порядка
func _branch() -> ArrayMesh:
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var length := rng.randf_range(0.5, 0.9)
	var r := rng.randf_range(0.009, 0.015)
	var col := Color(0.075, 0.055, 0.038).lerp(Color(0.16, 0.13, 0.095), rng.randf())
	var main := _bent(Vector3(-length * 0.5, r, 0.0), Vector3.RIGHT, length, 8, 0.17)
	_tube(st, main, r, r * 0.35, 6, col)
	for i in rng.randi_range(4, 6):
		var at := rng.randi_range(1, main.size() - 2)
		var side := 1.0 if i % 2 == 0 else -1.0
		var sh := _bent(main[at], Vector3(rng.randf_range(0.4, 1.1), rng.randf_range(0.0, 0.35), side), length * rng.randf_range(0.18, 0.4), 4, 0.2)
		_tube(st, sh, r * 0.45, r * 0.16, 4, col * rng.randf_range(0.9, 1.25))
		var sub_from: Vector3 = sh[2]
		_tube(st, _bent(sub_from, Vector3(rng.randf_range(0.6, 1.2), rng.randf_range(0.0, 0.3), -side * rng.randf_range(0.2, 0.8)), length * 0.12, 3, 0.2), r * 0.18, r * 0.09, 3, col)
	return st.commit()

## Лист или обрывок бумаги (бланк, газета, чек): мятый, с задранным углом, виден с обеих сторон
func _sheet(kind_i: int) -> ArrayMesh:
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var w: float = [0.105, 0.14, 0.058, 0.09][kind_i]
	var h: float = [0.148, 0.10, 0.13, 0.085][kind_i]
	var col: Color = [Color(0.80, 0.80, 0.77), Color(0.56, 0.54, 0.47), Color(0.76, 0.74, 0.68), Color(0.46, 0.33, 0.19)][kind_i]
	var nx := 5
	var nz := 6
	var corner := Vector2(1.0 if rng.randf() < 0.5 else 0.0, 1.0 if rng.randf() < 0.5 else 0.0)
	var P: Array = []
	for j in nz:
		for i in nx:
			var u := float(i) / float(nx - 1)
			var v := float(j) / float(nz - 1)
			var torn := 0.006 if i == 0 or j == 0 or i == nx - 1 or j == nz - 1 else 0.0
			var x := (u - 0.5) * w + rng.randfn(0.0, torn * 0.5)
			var z := (v - 0.5) * h + rng.randfn(0.0, torn * 0.5)
			var curl := maxf(0.0, 1.0 - Vector2(u, v).distance_to(corner) / 0.6)
			P.append(Vector3(x, 0.002 + absf(rng.randfn(0.0, 0.0035)) + curl * curl * 0.035, z))
	for j in nz - 1:
		for i in nx - 1:
			var q := [j * nx + i, j * nx + i + 1, (j + 1) * nx + i + 1, (j + 1) * nx + i]
			for tri: Array in [[0, 1, 2], [0, 2, 3]]:
				var a: Vector3 = P[q[tri[0]]]
				var b: Vector3 = P[q[tri[1]]]
				var c: Vector3 = P[q[tri[2]]]
				var n := (c - a).cross(b - a).normalized()
				for idx: int in tri:
					var p: Vector3 = P[q[idx]]
					st.set_color(col)
					st.set_normal(n)
					st.set_uv(Vector2(p.x / w + 0.5, p.z / h + 0.5))
					st.add_vertex(p)
	return st.commit()

## Обрывок гофрокартона: рваный многоугольник толщиной 4 мм, слегка выгнут
func _card() -> ArrayMesh:
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var n := 11
	var sx := rng.randf_range(0.05, 0.11)
	var sz := rng.randf_range(0.04, 0.08)
	var th := 0.004
	var col := Color(0.34, 0.235, 0.13) * rng.randf_range(0.8, 1.15)
	var top: Array = []
	for i in n:
		var a := TAU * float(i) / float(n)
		var k := rng.randf_range(0.7, 1.15)
		var x := cos(a) * sx * k
		var z := sin(a) * sz * k
		top.append(Vector3(x, th + 0.006 * (x * x) / (sx * sx) + rng.randfn(0.0, 0.0012), z))
	var mid := Vector3(0.0, th, 0.0)
	for i in n:
		var a: Vector3 = top[i]
		var b: Vector3 = top[(i + 1) % n]
		var down := Vector3(0.0, th, 0.0)
		var side := (b - a).cross(Vector3.DOWN).normalized()
		for tri: Array in [[mid, a, b, Vector3.UP, col], [mid - down, b - down, a - down, Vector3.DOWN, col * 0.8], [a, b - down, b, side, col * 1.45], [a, a - down, b - down, side, col * 1.45]]:
			for j in 3:
				st.set_color(tri[4])
				st.set_normal(tri[3])
				st.set_uv(Vector2(tri[j].x * 8.0 + 0.5, tri[j].z * 8.0 + 0.5))
				st.add_vertex(tri[j])
	return st.commit()
