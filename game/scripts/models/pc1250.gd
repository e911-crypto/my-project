class_name ModelPC1250
## Гидравлический экскаватор Komatsu PC1250SP-7 (обратная лопата, ковш 6,7 м³) — по фотографиям заказчика.
## Узлы: ходовая → поворотная платформа → стрела → рукоять → ковш (+ рычажный механизм ковша).

static func undercarriage() -> MeshInstance3D:
	var M := Kit.mats(); var k := Kit.new()
	for sx in [-2.2, 2.2]:
		# рама гусеничной тележки
		k.profile(M.black_paint, PackedVector2Array([Vector2(-3.0, 0.4), Vector2(3.0, 0.4), Vector2(3.3, 0.85), Vector2(3.0, 1.3), Vector2(-3.0, 1.3), Vector2(-3.3, 0.85)]), 0.95, sx, 0.05)
		k.cyl(M.dark_grey, 0.66, 0.66, 0.9, Vector3(sx, 0.86, 2.95), Vector3(0, 0, PI / 2), 18)   # направляющее колесо (ленивец)
		k.cyl(M.dark_grey, 0.7, 0.7, 0.75, Vector3(sx, 0.86, -2.95), Vector3(0, 0, PI / 2), 18)  # ведущая звёздочка
		for i in 12: k.box(M.steel, Vector3(0.78, 0.18, 0.2), Vector3(sx, 0.86 + cos(TAU * i / 12) * 0.75, -2.95 + sin(TAU * i / 12) * 0.75), Vector3(TAU * i / 12, 0, 0))
		for i in 7: k.cyl(M.dark_grey, 0.3, 0.3, 0.95, Vector3(sx, 0.42, -2.1 + i * 0.7), Vector3(0, 0, PI / 2), 12)  # опорные катки
		for i in 2: k.cyl(M.dark_grey, 0.2, 0.2, 0.5, Vector3(sx, 1.42, -1.0 + i * 2.0), Vector3(0, 0, PI / 2), 10)  # поддерживающие
	k.box(M.black_paint, Vector3(3.4, 0.85, 2.8), Vector3(0, 1.15, 0))
	k.cyl(M.black_paint, 1.55, 1.65, 0.45, Vector3(0, 1.75, 0), Vector3.ZERO, 28)
	return k.build()

## Гусеничная лента — отдельный объект (траки движутся при перемещении)
static func track(sx: float) -> MeshInstance3D:
	var M := Kit.mats(); var k := Kit.new()
	var N := 52
	for i in N:
		var t := float(i) / N; var z := 0.0; var y := 0.0; var a := 0.0
		if t < 0.4: z = -2.95 + t / 0.4 * 5.9; y = 0.11; a = 0.0
		elif t < 0.5: var q := (t - 0.4) / 0.1 * PI; z = 2.95 + sin(q) * 0.76; y = 0.86 - cos(q) * 0.76; a = q
		elif t < 0.9: z = 2.95 - (t - 0.5) / 0.4 * 5.9; y = 1.62; a = PI
		else: var q := (t - 0.9) / 0.1 * PI; z = -2.95 - sin(q) * 0.76; y = 0.86 + cos(q) * 0.76; a = PI + q
		k.box(M.dark_grey, Vector3(1.15, 0.14, 0.36), Vector3(sx, y, z), Vector3(-a, 0, 0))
		k.box(M.steel, Vector3(1.12, 0.08, 0.06), Vector3(sx, y - cos(a) * 0.1, z + sin(a) * 0.1), Vector3(-a, 0, 0))  # грунтозацеп
	return k.build()

static func upper() -> MeshInstance3D:
	var M := Kit.mats(); var k := Kit.new(); var Y: Material = M.yellow
	k.box(M.black_paint, Vector3(3.3, 0.45, 6.5), Vector3(0, 0.22, -0.8))
	# правый (моторный) отсек и левый (насосный)
	k.profile(Y, PackedVector2Array([Vector2(-4.0, 0.4), Vector2(1.1, 0.4), Vector2(1.1, 2.45), Vector2(-3.6, 2.45), Vector2(-4.0, 2.1)]), 2.45, -1.55, 0.06)
	k.profile(Y, PackedVector2Array([Vector2(-4.0, 0.4), Vector2(-1.4, 0.4), Vector2(-1.4, 2.3), Vector2(-3.6, 2.3), Vector2(-4.0, 1.95)]), 2.45, 1.55, 0.06)
	# противовес — скруглённый
	var cw := CylinderMesh.new()
	k.profile(Y, PackedVector2Array([Vector2(-4.0, 0.3), Vector2(-3.3, 0.3), Vector2(-3.3, 2.1), Vector2(-4.0, 2.1)]), 5.6, 0.0, 0.1)
	for i in 6: k.box(Y, Vector3(5.6 - i * 0.2, 1.8, 0.2), Vector3(0, 1.2, -4.05 - i * 0.12))
	# чёрная решётка радиатора справа сзади (как на фото)
	k.box(M.grille, Vector3(0.08, 1.55, 2.1), Vector3(-2.79, 1.4, -2.5))
	for i in 9: k.box(M.steel, Vector3(0.1, 0.04, 2.05), Vector3(-2.81, 0.75 + i * 0.17, -2.5))
	k.box(M.grille, Vector3(0.08, 1.2, 0.9), Vector3(-2.79, 1.45, -0.7))
	# надпись модели на противовесе/борту
	k.box(M.black_paint, Vector3(0.05, 0.08, 1.2), Vector3(-2.8, 2.05, 0.5)); k.box(M.black_paint, Vector3(0.05, 0.08, 1.2), Vector3(-2.8, 1.9, 0.5))
	k.logo(2.0, 1.0, Vector3(2.79, 1.4, -2.0), PI / 2)
	k.logo(1.6, 0.8, Vector3(-2.79, 1.35, 0.6), -PI / 2)
	# поручни на крыше
	for x in [-2.7, 2.7]:
		for z in [-3.6, -2.2, -0.8, 0.4]: k.box(M.yellow, Vector3(0.05, 0.95, 0.05), Vector3(x, 2.95, z))
		k.box(M.yellow, Vector3(0.05, 0.05, 4.1), Vector3(x, 3.42, -1.6))
	k.box(M.yellow, Vector3(5.4, 0.05, 0.05), Vector3(0, 3.42, -3.6))
	# выхлопные трубы
	k.cyl(M.dark_grey, 0.14, 0.14, 0.9, Vector3(-1.2, 2.9, -2.6), Vector3.ZERO, 10); k.cyl(M.dark_grey, 0.14, 0.14, 0.9, Vector3(-1.7, 2.9, -2.6), Vector3.ZERO, 10)
	# кабина слева спереди на опоре, с защитной решёткой
	k.box(M.black_paint, Vector3(1.9, 0.7, 2.2), Vector3(1.85, 0.75, 1.95))
	var cab := Transform3D(Basis.IDENTITY, Vector3(1.85, 0, 0))
	k.profile(Y, PackedVector2Array([Vector2(0.85, 1.05), Vector2(3.05, 1.05), Vector2(3.0, 3.25), Vector2(0.85, 3.3)]), 1.95, 0.0, 0.05, cab)
	k.box(M.glass, Vector3(1.99, 1.3, 1.75), Vector3(1.85, 2.45, 1.95))
	k.box(M.glass, Vector3(1.7, 1.6, 0.06), Vector3(1.85, 2.2, 3.06), Vector3(-0.06, 0, 0))
	for i in 5: k.box(M.black_paint, Vector3(0.05, 1.7, 0.05), Vector3(1.05 + i * 0.4, 2.25, 3.2))  # решётка FOPS
	k.box(M.black_paint, Vector3(2.1, 0.08, 0.08), Vector3(1.85, 3.1, 3.2)); k.box(M.black_paint, Vector3(2.1, 0.08, 0.08), Vector3(1.85, 1.4, 3.2))
	k.box(M.black_paint, Vector3(2.05, 0.1, 2.3), Vector3(1.85, 3.33, 1.95))
	# лестница к кабине
	for i in 4: k.box(M.steel, Vector3(0.7, 0.05, 0.3), Vector3(2.55, 0.5 + i * 0.4, 3.4))
	# фары, маяк
	k.box(M.light, Vector3(0.3, 0.25, 0.1), Vector3(1.4, 3.45, 3.15)); k.box(M.light, Vector3(0.3, 0.25, 0.1), Vector3(-0.6, 2.6, 1.15))
	k.cyl(M.beacon, 0.12, 0.12, 0.2, Vector3(1.85, 3.5, 1.4), Vector3.ZERO, 10)
	return k.build()

## Стрела: изогнутая коробчатая балка. Шарнир у основания (0,0,0); вершина — шарнир рукояти BOOM_TIP.
const BOOM_TIP := Vector3(0, 2.05, 7.7)
static func boom() -> MeshInstance3D:
	var M := Kit.mats(); var k := Kit.new()
	k.profile(M.yellow, PackedVector2Array([Vector2(-0.35, -0.55), Vector2(0.5, -0.75), Vector2(3.6, 2.2), Vector2(7.4, 1.55), Vector2(7.95, 1.85), Vector2(7.6, 2.65), Vector2(3.6, 3.35), Vector2(0.1, 0.7), Vector2(-0.5, 0.3)]), 1.25, 0.0, 0.07)
	k.cyl(M.steel, 0.36, 0.36, 1.5, Vector3.ZERO, Vector3(0, 0, PI / 2), 12)
	k.cyl(M.steel, 0.3, 0.3, 1.35, BOOM_TIP, Vector3(0, 0, PI / 2), 12)
	# гидрошланги вдоль стрелы
	for x in [-0.25, 0.25]:
		k.tube(M.hose, [Vector3(x, 0.6, 0.6), Vector3(x, 3.5, 3.7), Vector3(x, 2.9, 7.0)], 0.06)
	return k.build()

## Рукоять: шарнир на стреле (0,0,0), низ — шарнир ковша STICK_TIP
const STICK_TIP := Vector3(0, -3.5, 0.15)
static func stick() -> MeshInstance3D:
	var M := Kit.mats(); var k := Kit.new()
	k.profile(M.yellow, PackedVector2Array([Vector2(-1.15, 0.95), Vector2(-0.1, 1.15), Vector2(0.5, -0.2), Vector2(0.45, -3.45), Vector2(0.05, -3.7), Vector2(-0.35, -3.4), Vector2(-0.55, -0.4), Vector2(-1.2, 0.45)]), 1.0, 0.0, 0.06)
	k.cyl(M.steel, 0.28, 0.28, 1.15, STICK_TIP, Vector3(0, 0, PI / 2), 10)
	k.tube(M.hose, [Vector3(0.3, 0.9, -0.9), Vector3(0.3, -0.3, 0.3), Vector3(0.3, -2.8, 0.55)], 0.055)
	return k.build()

## Ковш 6,7 м³: днище, боковины, режущая кромка, 5 зубьев, защита
static func bucket() -> MeshInstance3D:
	var M := Kit.mats(); var k := Kit.new(); var BW := 2.6
	var prof := PackedVector2Array([Vector2(0.0, 0.25), Vector2(0.55, 0.42), Vector2(1.35, 0.2), Vector2(2.0, -0.45), Vector2(2.15, -1.2), Vector2(1.85, -1.9), Vector2(1.05, -2.15), Vector2(0.6, -2.08), Vector2(0.88, -1.88), Vector2(1.6, -1.7), Vector2(1.8, -1.15), Vector2(1.65, -0.5), Vector2(1.12, -0.04), Vector2(0.3, 0.06)])
	k.profile(M.yellow_dirty, prof, BW, 0.0, 0.02)
	for sx in [-1.0, 1.0]: k.profile(M.yellow_dirty, PackedVector2Array([Vector2(0.0, 0.3), Vector2(1.35, 0.25), Vector2(2.1, -0.5), Vector2(2.2, -1.25), Vector2(1.85, -2.0), Vector2(0.6, -2.15), Vector2(0.0, -0.8)]), 0.12, sx * BW / 2.0, 0.02)
	k.box(M.steel, Vector3(BW + 0.12, 0.13, 0.32), Vector3(0, -2.06, 0.62))
	for i in 5:
		var x := -1.0 + i * 0.5
		k.box(M.steel, Vector3(0.24, 0.17, 0.55), Vector3(x, -2.1, 0.34), Vector3(0.28, 0, 0))
		k.box(M.dark_grey, Vector3(0.18, 0.12, 0.4), Vector3(x, -2.22, -0.08), Vector3(0.35, 0, 0))
	for sx in [-0.5, 0.5]: k.box(M.steel, Vector3(0.12, 0.5, 0.4), Vector3(sx * 1.1, 0.35, 0.4))  # проушины
	return k.build()
