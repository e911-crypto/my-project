class_name CampDecor
extends SiteProps
## Благоустройство вахтового городка: деревья (берёзы — ели заменены; вязы без листвы), живые изгороди,
## клумбы и грядки (зимой под снегом), дорожки, поддоны для мойки и чистки обуви у каждого выхода,
## курилки с навесом, беседка, спортивная площадка, лавочки, урны, фонари, стенды, сушилка для белья.

var m_pine := _mat(Color(0.12, 0.26, 0.16), 0.9); var m_snow := _mat(Color(0.95, 0.96, 0.98), 0.8)
var m_twig := _mat(Color(0.36, 0.2, 0.2), 0.9)   # тонкие ветви берёзы зимой — красновато-бурые
var m_bark := _mat(Color(0.32, 0.24, 0.18), 0.95); var m_birch := _mat(Color(0.88, 0.87, 0.84), 0.8)
var m_soil := _mat(Color(0.22, 0.17, 0.13), 1.0); var m_pave := _mat(Color(0.55, 0.55, 0.57), 0.9)
var m_stone := _mat(Color(0.6, 0.58, 0.55), 0.95); var m_shrub := _mat(Color(0.16, 0.3, 0.17), 0.9)
var rng := RandomNumberGenerator.new()

func decorate(o: Vector3, wing_x: Array, cz1: float, wl: float, half_bar: float, south_z: float) -> void:
	M = Kit.mats(); k = Kit.new(); rng.seed = 1977
	var half_w: float = 7.28                       # полуширина крыла
	var z_tip: float = cz1 + wl
	# ---- дворики между крыльями: дорожка, клумбы, лавочки, урны, молодые деревья, фонари ----
	for i in 2:
		var x0: float = wing_x[i] + half_w; var x1: float = wing_x[i + 1] - half_w; var xc := (x0 + x1) * 0.5
		k.box(m_pave, Vector3(1.8, 0.08, wl - 2.0), Vector3(xc, _y(xc, cz1 + wl * 0.5) + 0.05, cz1 + wl * 0.5))
		var z := cz1 + 5.0
		var n := 0
		while z < z_tip - 4.0:
			if n % 3 == 0:
				flowerbed(xc - 3.6, z); flowerbed(xc + 3.6, z)
			elif n % 3 == 1:
				bench(xc - 1.5, z, PI / 2.0); bench(xc + 1.5, z, -PI / 2.0); bin(xc - 1.5, z + 1.3); bin(xc + 1.5, z + 1.3)
			else:
				pine(xc - 4.2, z, 0.55); birch(xc + 4.2, z, 0.8)
			z += 6.0; n += 1
		lamp(xc - 1.2, cz1 + wl * 0.33, PI / 2.0); lamp(xc + 1.2, cz1 + wl * 0.7, -PI / 2.0)
		if i == 1: garden(xc, z_tip - 8.0)      # грядки во втором дворике
	# ---- у каждого выхода: поддон для мойки и чистки обуви, урна, лавочка ----
	for wi in 3:
		var ex: float = wing_x[wi]
		boot_tray(ex + 1.9, z_tip + 3.6, 0.0); bin(ex - 2.3, z_tip + 3.3); bench(ex + 4.5, z_tip + 3.0, PI)
	for sx in [-1.0, 1.0]:
		var bx: float = o.x + sx * (half_bar + 4.0)
		boot_tray(bx, o.z + 3.2, PI / 2.0); bin(bx, o.z + 5.2)
	# ---- север: курилки (вдали от входов), беседка, спортплощадка, сушилка, стенд ----
	var zn := z_tip + 13.0
	smoking(o.x - 40.0, zn); smoking(o.x + 40.0, zn)
	gazebo(o.x - 13.0, zn + 2.0)
	sports(o.x + 13.0, zn + 1.0)
	dryer(o.x - 26.8, zn + 6.0)
	board(o.x, z_tip + 7.0, PI, 3.0, 1.2, m_blue, "Распорядок дня вахтового городка\nПодъём 06:30 · Завтрак 06:45–07:15 · Ужин 19:45–20:30 · Отбой 22:00", 0.1)
	# ---- ели в кадках у торцевых выходов перекладины ----
	for sx in [-1.0, 1.0]:
		spruce_tub(o.x + sx * (half_bar + 3.0), south_z + 0.6); spruce_tub(o.x + sx * (half_bar + 3.0), o.z + 8.5)
	# ---- периметр у ограждения: деревья и живая изгородь ----
	var x := 240.0
	while x < 334.0:
		if rng.randf() < 0.55: pine(x, 243.0, rng.randf_range(0.8, 1.3))
		else: birch(x, 243.0, rng.randf_range(0.9, 1.3))
		x += rng.randf_range(5.0, 8.0)
	var zz := 170.0
	while zz < 240.0:
		hedge(239.5, zz, 4.0); hedge(334.5, zz, 4.0)
		if rng.randf() < 0.5: pine(240.5, zz + 2.0, rng.randf_range(0.7, 1.1))
		if rng.randf() < 0.5: birch(333.5, zz + 2.0, rng.randf_range(0.8, 1.2))
		zz += 6.0
	k.build(self)

# ---------- элементы ----------
## Ели в городке заменены берёзами: прежние точки посадки хвойных — тоже берёзы
func pine(x: float, z: float, s := 1.0) -> void:
	birch(x, z, s * 1.05)

## Молодая берёзка в деревянной кадке (у торцевых выходов)
func spruce_tub(x: float, z: float) -> void:
	var y := _y(x, z)
	k.box(m_wood, Vector3(0.9, 0.6, 0.9), Vector3(x, y + 0.3, z)); k.box(m_snow, Vector3(0.8, 0.05, 0.8), Vector3(x, y + 0.62, z))
	birch(x, z, 0.42, y + 0.6)

## Берёза зимой — каждая своя: одиночная стройная, изогнутая, с раздвоенным стволом, куртина из 2–3 стволов, молодая тонкая.
## Высота, толщина, наклон, изгибы ствола, число и угол ветвей, «плакучесть» веточек — случайные для каждого дерева.
func birch(x: float, z: float, s := 1.0, base_y := -1000.0) -> void:
	var y := _y(x, z) if base_y < -999.0 else base_y
	var base := Vector3(x, y, z)
	var kind := rng.randi() % 5 if s > 0.5 else 4
	match kind:
		0:   # стройная высокая
			_birch_stem(base, rng.randf_range(6.5, 8.5) * s, rng.randf_range(0.15, 0.2) * s, Vector3.ZERO, 0.12, s, rng.randi_range(9, 13), rng.randf_range(0.5, 0.8))
		1:   # изогнутая, с наклоном
			var a := rng.randf() * TAU
			_birch_stem(base, rng.randf_range(5.0, 7.0) * s, rng.randf_range(0.14, 0.19) * s, Vector3(cos(a), 0, sin(a)) * rng.randf_range(0.8, 1.6) * s, 0.45, s, rng.randi_range(8, 11), rng.randf_range(0.3, 0.6))
		2:   # раздвоенный ствол: общий комель, две вершины
			var H := rng.randf_range(5.5, 7.5) * s; var r := rng.randf_range(0.18, 0.23) * s
			var fh := H * rng.randf_range(0.18, 0.32); var a := rng.randf() * TAU
			k.chain(m_birch, [base, base + Vector3(0, fh, 0)], [r, r * 0.85], 8)
			_bark_marks(base, fh, r, 5, s); k.cyl(m_bark, r * 0.95, r * 1.12, 0.45 * s, base + Vector3(0, 0.22 * s, 0), Vector3.ZERO, 8)
			for sgn in [-1.0, 1.0]:
				var out: Vector3 = Vector3(cos(a), 0, sin(a)) * float(sgn) * rng.randf_range(0.7, 1.3) * s
				_birch_stem(base + Vector3(0, fh, 0), (H - fh) * rng.randf_range(0.85, 1.0), r * 0.7, out, 0.25, s, rng.randi_range(5, 8), rng.randf_range(0.4, 0.8), false)
		3:   # куртина: 2–3 ствола от одного корня, расходятся веером
			var n := rng.randi_range(2, 3); var a0 := rng.randf() * TAU
			for i in n:
				var a := a0 + i * TAU / n + rng.randf_range(-0.4, 0.4)
				var off := Vector3(cos(a), 0, sin(a))
				_birch_stem(base + off * 0.18 * s, rng.randf_range(4.5, 7.0) * s, rng.randf_range(0.09, 0.14) * s, off * rng.randf_range(0.6, 1.4) * s, 0.3, s, rng.randi_range(5, 8), rng.randf_range(0.4, 0.8))
		_:   # молодая тонкая
			_birch_stem(base, rng.randf_range(3.2, 4.8) * (1.0 if s > 0.5 else 0.5), rng.randf_range(0.06, 0.09) * maxf(s, 0.6), Vector3(rng.randf_range(-0.4, 0.4), 0, rng.randf_range(-0.4, 0.4)) * s, 0.2, s, rng.randi_range(6, 9), rng.randf_range(0.2, 0.5))

## Чёрные чечевички на белой коре
func _bark_marks(base: Vector3, h_max: float, r: float, n: int, s: float) -> void:
	for i in n:
		var h := rng.randf_range(0.5 * s, maxf(0.6 * s, h_max)); var a := rng.randf() * TAU
		k.box(m_bark, Vector3(rng.randf_range(0.05, 0.16) * s, rng.randf_range(0.015, 0.04) * s, 0.02 * s), base + Vector3(cos(a) * r * 0.97, h, sin(a) * r * 0.97), Vector3(0, -a + PI / 2, 0))

## Один ствол с кроной: lean — смещение вершины, bend — извилистость, weep — насколько поникают тонкие веточки
func _birch_stem(base: Vector3, H: float, r0: float, lean: Vector3, bend: float, s: float, branches: int, weep: float, collar := true) -> void:
	var pts := []; var rad := []
	var n := 6
	var wob := Vector3(rng.randf_range(-1, 1), 0, rng.randf_range(-1, 1)) * bend * s
	for i in n + 1:
		var t := float(i) / n
		var p := base + Vector3(0, H * t, 0) + lean * t * t + wob * sin(t * PI * rng.randf_range(0.9, 1.6)) * 0.6
		pts.append(p); rad.append(lerpf(r0, 0.025 * s, pow(t, 0.8)))
	k.chain(m_birch, pts, rad, 8)
	if collar: k.cyl(m_bark, r0 * 0.95, r0 * 1.15, rng.randf_range(0.3, 0.7) * s, base + Vector3(0, 0.25 * s, 0), Vector3.ZERO, 8)   # тёмный комель
	for i in int(H * 2.2):   # чечевички вдоль нижней половины
		var t := rng.randf_range(0.08, 0.6); var a := rng.randf() * TAU
		var c: Vector3 = base + Vector3(0, H * t, 0) + lean * t * t; var r := lerpf(r0, 0.025 * s, pow(t, 0.8))
		k.box(m_bark, Vector3(rng.randf_range(0.04, 0.14) * s, rng.randf_range(0.015, 0.035) * s, 0.02 * s), c + Vector3(cos(a) * r, 0, sin(a) * r), Vector3(0, -a + PI / 2, 0))
	var t0 := rng.randf_range(0.28, 0.45)
	var a := rng.randf() * TAU
	for i in branches:
		a += rng.randf_range(1.6, 2.9)                                      # ветви по спирали, не друг над другом
		var t := t0 + (1.0 - t0) * float(i) / branches * 0.95
		var idx := mini(int(t * n), n - 1); var f := t * n - idx
		var p0: Vector3 = (pts[idx] as Vector3).lerp(pts[idx + 1], f)
		var L := (H * rng.randf_range(0.2, 0.34)) * (1.0 - t * 0.6)
		var up := rng.randf_range(0.35, 0.9)
		var dir := Vector3(cos(a), 0, sin(a))
		var p1 := p0 + dir * L * 0.5 + Vector3(0, L * 0.5 * up, 0)
		var p2 := p1 + dir.rotated(Vector3.UP, rng.randf_range(-0.5, 0.5)) * L * 0.5 + Vector3(0, L * 0.25 * up - L * 0.1 * weep, 0)
		var br := lerpf(r0, 0.025 * s, pow(t, 0.8)) * rng.randf_range(0.3, 0.45)
		k.chain(m_bark, [p0, p1, p2], [br, br * 0.6, br * 0.25], 5)
		if rng.randf() < 0.6: k.sphere(m_snow, br * 2.2, p0 + dir * br + Vector3(0, br, 0), Vector3(1.3, 0.55, 1.3), 6)   # снег в развилке
		for j in rng.randi_range(6, 10):   # тонкие веточки — густая поникающая крона
			var q: Vector3 = p0.lerp(p1, rng.randf_range(0.5, 1.0)) if j % 3 == 0 else p1.lerp(p2, rng.randf_range(0.0, 1.0))
			var side := dir.rotated(Vector3.UP, rng.randf_range(-1.5, 1.5)) * L * rng.randf_range(0.2, 0.45)
			var q1 := q + side + Vector3(0, L * 0.06, 0); var q2 := q + side * 1.6 + Vector3(0, -L * weep * rng.randf_range(0.35, 0.8), 0)
			k.tube(m_twig, [q, q1, q2], maxf(0.011 * s, br * 0.2), 3)
			if j % 2 == 0: k.tube(m_twig, [q1, q1 + side.rotated(Vector3.UP, 0.9) * 0.5 + Vector3(0, -L * weep * 0.3, 0)], maxf(0.008 * s, br * 0.14), 3)

## Живая изгородь под снегом
func hedge(x: float, z: float, l: float) -> void:
	var y := _y(x, z)
	k.box(m_shrub, Vector3(1.0, 1.0, l), Vector3(x, y + 0.5, z)); k.box(m_snow, Vector3(1.05, 0.12, l + 0.05), Vector3(x, y + 1.04, z))

## Клумба: каменный бордюр, земля, можжевельники, снег
func flowerbed(x: float, z: float) -> void:
	var y := _y(x, z)
	k.cyl(m_stone, 1.3, 1.35, 0.35, Vector3(x, y + 0.17, z), Vector3.ZERO, 16)
	k.cyl(m_soil, 1.15, 1.15, 0.36, Vector3(x, y + 0.2, z), Vector3.ZERO, 16)
	k.cyl(m_snow, 1.1, 1.15, 0.06, Vector3(x, y + 0.4, z), Vector3.ZERO, 16)
	for i in 3:
		var a := i * TAU / 3.0 + 0.4
		k.sphere(m_shrub, 0.35, Vector3(x + cos(a) * 0.55, y + 0.62, z + sin(a) * 0.55), Vector3(1, 0.8, 1), 8)
		k.sphere(m_snow, 0.22, Vector3(x + cos(a) * 0.55, y + 0.84, z + sin(a) * 0.55), Vector3(1, 0.5, 1), 8)

## Грядки: деревянные короба, земля, снег, табличка
func garden(x: float, z: float) -> void:
	for i in 3:
		var gx := x - 3.0 + i * 3.0; var y := _y(gx, z)
		k.box(m_wood, Vector3(1.2, 0.35, 4.0), Vector3(gx, y + 0.17, z)); k.box(m_soil, Vector3(1.05, 0.36, 3.85), Vector3(gx, y + 0.2, z))
		k.box(m_snow, Vector3(1.0, 0.05, 3.8), Vector3(gx, y + 0.4, z))
	board(x, z - 2.6, PI, 1.4, 0.45, m_green, "Огород вахтовиков", 0.1, Color.WHITE, 0.6)

## Поддон для мойки и чистки обуви: решётка, щётки, ручка, шланг
func boot_tray(x: float, z: float, rot: float) -> void:
	var y := _y(x, z); var b := Basis(Vector3.UP, rot); var r := Vector3(0, rot, 0)
	k.box(M.steel, Vector3(1.2, 0.12, 0.7), Vector3(x, y + 0.06, z), r)
	for i in 7: k.box(M.dark_grey, Vector3(0.03, 0.02, 0.66), Vector3(x, y + 0.13, z) + b * Vector3(-0.5 + i * 0.165, 0, 0), r)
	for sx in [-0.62, 0.62]: k.box(_mat(Color(0.1, 0.1, 0.1), 0.95), Vector3(0.08, 0.3, 0.6), Vector3(x, y + 0.27, z) + b * Vector3(sx, 0, 0), r)   # боковые щётки
	k.box(_mat(Color(0.1, 0.1, 0.1), 0.95), Vector3(1.1, 0.08, 0.08), Vector3(x, y + 0.2, z) + b * Vector3(0, 0, 0.3), r)
	for sx in [-0.6, 0.6]: k.box(M.steel_light, Vector3(0.04, 1.0, 0.04), Vector3(x, y + 0.6, z) + b * Vector3(sx, 0, -0.35), r)
	k.box(M.steel_light, Vector3(1.24, 0.04, 0.04), Vector3(x, y + 1.1, z) + b * Vector3(0, 0, -0.35), r)
	k.cyl(_mat(Color(0.1, 0.45, 0.2), 0.6), 0.03, 0.03, 0.9, Vector3(x, y + 0.6, z) + b * Vector3(0.66, 0, -0.35))

## Курилка: навес, лавки, урна-пепельница, табличка
func smoking(x: float, z: float) -> void:
	var y := _y(x, z)
	for p in [Vector3(-1.5, 0, -1.0), Vector3(1.5, 0, -1.0), Vector3(-1.5, 0, 1.0), Vector3(1.5, 0, 1.0)]: k.box(M.steel_light, Vector3(0.08, 2.4, 0.08), Vector3(x, y + 1.2, z) + p)
	k.box(m_blue, Vector3(3.4, 0.1, 2.4), Vector3(x, y + 2.45, z)); k.box(m_snow, Vector3(3.3, 0.06, 2.3), Vector3(x, y + 2.53, z))
	k.box(m_mesh, Vector3(3.0, 1.6, 0.04), Vector3(x, y + 1.2, z + 1.0))
	bench(x, z - 0.4, 0.0); bench(x, z + 0.55, PI)
	k.cyl(M.steel_light, 0.2, 0.2, 0.75, Vector3(x + 1.2, y + 0.38, z - 0.2), Vector3.ZERO, 12)
	board(x, z - 1.3, PI, 1.6, 0.5, m_white, "Место для курения", 0.13, Color.BLACK, 1.9)

## Беседка: шестигранная, со столом и лавками
func gazebo(x: float, z: float) -> void:
	var y := _y(x, z)
	k.cyl(m_conc, 2.6, 2.6, 0.15, Vector3(x, y + 0.08, z), Vector3.ZERO, 6)
	for i in 6:
		var a := i * TAU / 6.0
		k.box(m_wood, Vector3(0.14, 2.3, 0.14), Vector3(x + cos(a) * 2.35, y + 1.3, z + sin(a) * 2.35))
		k.box(m_wood, Vector3(0.06, 0.6, 2.3), Vector3(x + cos(a + PI / 6.0) * 2.05, y + 0.55, z + sin(a + PI / 6.0) * 2.05), Vector3(0, -(a + PI / 6.0), 0))
	k.cyl(_mat(Color(0.45, 0.16, 0.1), 0.7), 0.05, 3.0, 1.3, Vector3(x, y + 3.1, z), Vector3.ZERO, 6)
	k.cyl(m_snow, 0.04, 2.6, 0.4, Vector3(x, y + 3.45, z), Vector3.ZERO, 6)
	k.cyl(m_wood, 0.8, 0.8, 0.06, Vector3(x, y + 0.85, z), Vector3.ZERO, 12); k.cyl(m_wood, 0.08, 0.08, 0.8, Vector3(x, y + 0.45, z))

## Спортплощадка: турник, брусья, волейбольная сетка, покрытие
func sports(x: float, z: float) -> void:
	var y := _y(x, z)
	k.box(_mat(Color(0.25, 0.42, 0.3), 0.95), Vector3(16.0, 0.05, 9.0), Vector3(x, y + 0.03, z))
	for sx in [-1.0, 1.0]: k.cyl(M.steel_light, 0.05, 0.05, 2.4, Vector3(x - 5.5 + sx * 0.8, y + 1.2, z - 3.0))
	k.cyl(M.steel, 0.025, 0.025, 1.7, Vector3(x - 5.5, y + 2.35, z - 3.0), Vector3(0, 0, PI / 2.0))
	for sz in [-0.3, 0.3]:
		for sx in [-0.8, 0.8]: k.cyl(M.steel_light, 0.04, 0.04, 1.4, Vector3(x - 5.5 + sx, y + 0.7, z + sz))
		k.cyl(M.steel, 0.03, 0.03, 1.8, Vector3(x - 5.5, y + 1.4, z + sz), Vector3(0, 0, PI / 2.0))
	for sz in [-4.0, 4.0]: k.cyl(M.steel_light, 0.05, 0.05, 2.5, Vector3(x + 2.0, y + 1.25, z + sz))
	k.box(_mat(Color(0.95, 0.95, 0.95, 0.5), 0.8), Vector3(0.03, 0.9, 8.0), Vector3(x + 2.0, y + 2.0, z))
	board(x - 5.5, z + 3.8, PI, 1.6, 0.45, m_green, "Спортивная площадка", 0.1, Color.WHITE, 0.6)

## Сушилка для белья (летняя), зимой — пустая
func dryer(x: float, z: float) -> void:
	var y := _y(x, z)
	for sx in [-3.0, 3.0]:
		k.cyl(M.steel_light, 0.04, 0.04, 2.0, Vector3(x + sx, y + 1.0, z)); k.box(M.steel_light, Vector3(0.04, 0.04, 1.6), Vector3(x + sx, y + 2.0, z))
	for sz in [-0.6, 0.0, 0.6]: k.box(M.steel, Vector3(6.0, 0.01, 0.01), Vector3(x, y + 1.98, z + sz))
