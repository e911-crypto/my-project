class_name ModelHD785
## Карьерный самосвал Komatsu HD785-7 — по фотографиям и паспортным размерам.
## Система координат модели: y = 0 — поверхность грунта, +Z — вперёд, +X — левый борт (сторона кабины).
## Паспорт: длина 10,29 м; ширина по кузову 6,89 м; база 4,95 м; шины 27.00R49 (Ø ≈ 2,68 м).

const R := 1.345           # радиус шины
const TW := 0.749          # ширина шины 27.00R49 (Bridgestone VRLS, 29,5")
const FRONT_Z := 2.85      # передняя ось
const REAR_Z := -2.10      # задняя ось (база 4,95 м)
const FRONT_X := 2.1625     # колея передних колёс 4,85 м
const REAR_X := [1.304, 2.196]   # сдвоенные задние колёса: колея 3500 мм, между центрами пары 892 мм (чертёж Komatsu)
const DECK_Y := 3.20       # верх палубы
const CAB := {"x0": 1.14, "x1": 2.71, "z0": 2.165, "z1": 4.36, "y1": 4.689}   # кабина оператора
const BODY_PIVOT := Vector3(0, 2.709, -3.235)   # ось опрокидывания кузова
const BODY_FLOOR := 0.2   # дно кузова над осью (≥ 3,1 м над грунтом)
const BODY_TAIL := -2.054   # корма (отн. оси)
const BODY_FRONT := 5.71   # передний борт (отн. оси)
const BODY_W := 5.48
const SIDE_H := 2.25
const SUSP_REST := 0.5
const SUSP_TRAVEL := 0.3

static func wheel(inner_face := false) -> MeshInstance3D:
	var M := Kit.mats(); var k := Kit.new(); k.tag = "wheel"
	var prof := PackedVector2Array([Vector2(R * 0.6, -TW * 0.44), Vector2(R * 0.86, -TW * 0.5), Vector2(R * 0.96, -TW * 0.47), Vector2(R * 0.995, -TW * 0.38), Vector2(R * 0.995, TW * 0.38), Vector2(R * 0.96, TW * 0.47), Vector2(R * 0.86, TW * 0.5), Vector2(R * 0.6, TW * 0.44)])
	k.lathe(M.rubber, prof, Vector3.ZERO, 32)
	var nl := 30
	for i in nl:
		var a := TAU * i / nl
		for sd in [-1.0, 1.0]:
			k.box(M.rubber, Vector3(TW * 0.38, 0.05, 0.16), Vector3(sd * TW * 0.23, cos(a) * R * 0.99, sin(a) * R * 0.99), Vector3(a, sd * 0.38, 0))
	var face := -1.0 if inner_face else 1.0
	k.lathe(M.yellow, PackedVector2Array([Vector2(R * 0.6, -TW * 0.42), Vector2(R * 0.61, -TW * 0.3), Vector2(R * 0.6, TW * 0.3), Vector2(R * 0.6, TW * 0.42)]), Vector3.ZERO, 32)
	k.cyl(M.yellow, R * 0.58, R * 0.58, 0.05, Vector3(face * TW * 0.36, 0, 0), Vector3(0, 0, PI / 2), 28)
	k.cyl(M.yellow, R * 0.3, R * 0.34, 0.2, Vector3(face * TW * 0.4, 0, 0), Vector3(0, 0, PI / 2), 20)
	k.cyl(M.steel, R * 0.12, R * 0.12, 0.1, Vector3(face * TW * 0.46, 0, 0), Vector3(0, 0, PI / 2), 10)
	for i in 12:
		var a := TAU * i / 12
		k.cyl(M.steel, 0.035, 0.035, 0.08, Vector3(face * TW * 0.46, cos(a) * R * 0.24, sin(a) * R * 0.24), Vector3(0, 0, PI / 2), 6)
	return k.build()

static func chassis() -> MeshInstance3D:
	var M := Kit.mats(); var k := Kit.new(); var Y: Material = M.yellow
	# --- рама: лонжероны и поперечины ---
	k.tag = "frame"
	for sx in [-0.72, 0.72]:
		k.profile(M.steel, PackedVector2Array([Vector2(-3.3, 1.35), Vector2(1.2, 1.25), Vector2(4.5, 1.2), Vector2(4.5, 1.95), Vector2(1.2, 2.05), Vector2(-3.3, 2.45)]), 0.38, sx, 0.03)
	for z in [-3.1, -1.0, 0.9, 3.9]: k.box(M.steel, Vector3(1.82, 0.4, 0.38), Vector3(0, 1.75, z))
	for sx in [-0.72, 0.72]: k.box(M.steel, Vector3(0.3, 0.6, 0.5), Vector3(sx, 2.35, BODY_PIVOT.z))   # проушины оси кузова на лонжеронах
	# --- задний мост: картер, кожухи полуосей, бортовые редукторы ---
	k.tag = "axle"
	k.cyl(M.steel, 0.5, 0.5, 2.0, Vector3(0, R, REAR_Z), Vector3(0, 0, PI / 2), 16)
	k.sphere(M.steel, 0.78, Vector3(0, R, REAR_Z), Vector3(1.0, 0.92, 0.92))
	# --- передняя подвеска (цилиндры), передняя балка ---
	k.tag = "front_susp"
	for sx in [-1.0, 1.0]:
		k.cyl(M.chrome, 0.15, 0.15, 0.7, Vector3(sx * 1.45, 1.85, FRONT_Z), Vector3.ZERO, 12)
		k.cyl(Y, 0.27, 0.27, 0.75, Vector3(sx * 1.45, 2.55, FRONT_Z), Vector3.ZERO, 14)
	k.box(M.steel, Vector3(2.4, 0.4, 0.5), Vector3(0, 1.5, FRONT_Z))
	# --- капот двигателя (узкий, между передними колёсами) ---
	k.tag = "hood"
	k.profile(Y, PackedVector2Array([Vector2(1.85, 1.95), Vector2(4.4, 1.95), Vector2(4.5, 3.55), Vector2(1.85, 3.6)]), 2.0, 0.0, 0.05)
	# --- радиатор: большая чёрная решётка с сеткой ---
	k.tag = "grille"
	k.box(M.grille, Vector3(2.6, 2.2, 0.16), Vector3(0, 2.55, 4.58))
	for i in 12: k.box(M.steel, Vector3(2.55, 0.035, 0.05), Vector3(0, 1.57 + i * 0.18, 4.68))
	for i in 14: k.box(M.steel, Vector3(0.035, 2.15, 0.05), Vector3(-1.24 + i * 0.19, 2.55, 4.69))
	k.box(Y, Vector3(2.8, 0.18, 0.24), Vector3(0, 3.7, 4.6)); k.box(Y, Vector3(0.14, 2.3, 0.24), Vector3(-1.37, 2.55, 4.6)); k.box(Y, Vector3(0.14, 2.3, 0.24), Vector3(1.37, 2.55, 4.6))
	k.box(M.steel, Vector3(3.0, 0.35, 0.42), Vector3(0, 1.25, 4.62))   # бампер
	# --- верхняя палуба во всю ширину, крылья передних колёс ---
	k.tag = "deck"
	k.box(Y, Vector3(6.7, 0.2, 2.75), Vector3(0, DECK_Y - 0.1, 3.25))
	k.box(M.steel, Vector3(6.6, 0.05, 2.7), Vector3(0, DECK_Y + 0.02, 3.25))
	for sx in [-1.0, 1.0]:
		# крыло: снаружи и сверху колеса, нижняя кромка выше хода подвески
		k.profile(Y, PackedVector2Array([Vector2(1.85, DECK_Y - 0.2), Vector2(4.6, DECK_Y - 0.2), Vector2(4.6, 3.35), Vector2(4.2, 3.15), Vector2(2.1, 3.15), Vector2(1.85, 3.35)]), 1.35, sx * FRONT_X, 0.04)
	# --- поручни ---
	k.tag = "rails"
	for sx in [-1.0, 1.0]:
		for z in [1.95, 3.25, 4.55]: k.box(Y, Vector3(0.06, 1.0, 0.06), Vector3(sx * 3.32, DECK_Y + 0.5, z))
		k.box(Y, Vector3(0.06, 0.06, 2.65), Vector3(sx * 3.32, DECK_Y + 1.0, 3.25)); k.box(Y, Vector3(0.06, 0.06, 2.65), Vector3(sx * 3.32, DECK_Y + 0.5, 3.25))
	for x in [-3.32, -2.2, -1.0]: k.box(Y, Vector3(0.06, 1.0, 0.06), Vector3(x, DECK_Y + 0.5, 4.6))
	k.box(Y, Vector3(2.4, 0.06, 0.06), Vector3(-2.15, DECK_Y + 1.0, 4.6)); k.box(Y, Vector3(2.4, 0.06, 0.06), Vector3(-2.15, DECK_Y + 0.5, 4.6))
	# --- диагональная лестница перед решёткой (с правого борта на палубу) ---
	k.tag = "stairs"
	var s0 := Vector3(-2.95, 0.5, 5.05); var s1 := Vector3(-0.15, DECK_Y, 4.85)
	var d := s1 - s0; var L := d.length(); var ang := atan2(d.y, d.x)
	for sd in [-0.36, 0.36]:
		k.box(Y, Vector3(L, 0.16, 0.06), (s0 + s1) / 2.0 + Vector3(0, 0, sd), Vector3(0, 0, ang))
		k.box(Y, Vector3(L, 0.05, 0.05), (s0 + s1) / 2.0 + Vector3(0, 0.95, sd), Vector3(0, 0, ang))
	for i in 10: k.box(M.steel, Vector3(0.26, 0.04, 0.68), s0.lerp(s1, (i + 0.5) / 10.0))
	# --- кабина оператора (левая сторона палубы) ---
	k.tag = "cab"
	var cx: float = (CAB.x0 + CAB.x1) / 2.0; var cw: float = CAB.x1 - CAB.x0
	k.profile(Y, PackedVector2Array([Vector2(CAB.z0, DECK_Y), Vector2(CAB.z1 - 0.1, DECK_Y), Vector2(CAB.z1, DECK_Y + 1.1), Vector2(CAB.z1 - 0.15, CAB.y1 - 0.1), Vector2(CAB.z0, CAB.y1 - 0.1)]), cw, cx, 0.06)
	k.box(M.glass, Vector3(cw + 0.04, 1.05, 1.6), Vector3(cx, DECK_Y + 1.45, 3.05))
	k.box(M.glass, Vector3(cw - 0.25, 0.95, 0.06), Vector3(cx, DECK_Y + 1.5, CAB.z1 - 0.06), Vector3(-0.12, 0, 0))
	k.box(M.black_paint, Vector3(cw + 0.1, 0.1, CAB.z1 - CAB.z0 + 0.1), Vector3(cx, CAB.y1 - 0.05, (CAB.z0 + CAB.z1) / 2.0))
	# --- воздухоочистители, выхлоп (под козырьком, ниже его) ---
	k.tag = "deck_equipment"
	for x in [-2.6, -1.7]: k.cyl(Y, 0.33, 0.33, 1.0, Vector3(x, DECK_Y + 0.4, 4.0), Vector3(PI / 2, 0, 0), 14)
	k.cyl(M.dark_grey, 0.13, 0.13, 1.1, Vector3(-0.4, DECK_Y + 0.55, 2.3), Vector3.ZERO, 10)
	# --- баки: топливный (левый) и гидравлический (правый) между осями ---
	k.tag = "tanks"
	k.profile(Y, PackedVector2Array([Vector2(-0.55, 1.3), Vector2(0.95, 1.3), Vector2(0.95, 2.65), Vector2(-0.3, 2.65), Vector2(-0.55, 2.4)]), 1.0, 1.8, 0.06)
	k.profile(Y, PackedVector2Array([Vector2(-0.55, 1.3), Vector2(0.95, 1.3), Vector2(0.95, 2.55), Vector2(-0.55, 2.55)]), 1.0, -1.8, 0.06)
	# --- зеркала на кронштейнах ---
	k.tag = "mirrors"
	for sx in [-1.0, 1.0]:
		k.box(M.black_paint, Vector3(0.06, 0.06, 0.9), Vector3(sx * 3.5, DECK_Y + 1.1, 4.4))
		k.box(M.black_paint, Vector3(0.12, 0.65, 0.45), Vector3(sx * 3.6, DECK_Y + 1.1, 4.85))
	# --- световые приборы, маяк, огнетушитель ---
	k.tag = "lights"
	for x in [-2.6, -2.0, 2.0, 2.6]: k.box(M.light, Vector3(0.4, 0.28, 0.1), Vector3(x, 3.5, 4.63))
	k.box(M.tail, Vector3(0.3, 0.25, 0.1), Vector3(-0.95, 1.9, -3.36)); k.box(M.tail, Vector3(0.3, 0.25, 0.1), Vector3(0.95, 1.9, -3.36))
	k.cyl(M.beacon, 0.12, 0.12, 0.15, Vector3(cx, CAB.y1 + 0.075, 2.4), Vector3.ZERO, 10)
	k.cyl(M.red, 0.1, 0.1, 0.55, Vector3(3.05, DECK_Y + 0.3, 2.1), Vector3.ZERO, 8)
	return k.build()

## Кузов. Начало координат — ось опрокидывания. V-образное дно над задними колёсами,
## борта с рёбрами, приподнятая корма, козырёк над кабиной (выше её крыши).
static func body() -> MeshInstance3D:
	var M := Kit.mats(); var k := Kit.new(); var Y: Material = M.yellow
	var f := BODY_FLOOR; var t := BODY_TAIL; var fr := BODY_FRONT; var W := BODY_W; var H := SIDE_H
	var canopy_y := 6.35 - BODY_PIVOT.y         # нижняя кромка козырька — 6,35 м над грунтом (крыша кабины 6,05 м, маяк до 6,2 м)
	var canopy_end := CAB.z1 + 0.25 - BODY_PIVOT.z
	k.tag = "body_sides"
	var side := PackedVector2Array([Vector2(t, f + 0.75), Vector2(t + 1.6, f), Vector2(fr, f), Vector2(fr, canopy_y), Vector2(fr - 1.0, f + H + 0.5), Vector2(t, f + H)])
	for sx in [-1.0, 1.0]: k.profile(Y, side, 0.16, sx * W / 2.0, 0.03)
	k.tag = "body_floor"
	k.profile(Y, PackedVector2Array([Vector2(t, f + 0.75), Vector2(t + 1.6, f), Vector2(t + 1.6, f - 0.18), Vector2(t - 0.1, f + 0.6)]), W, 0.0, 0.03)
	k.box(Y, Vector3(W, 0.18, fr - t - 1.6), Vector3(0, f - 0.09, (t + 1.6 + fr) / 2.0))
	k.tag = "body_front"
	k.box(Y, Vector3(W, canopy_y - f, 0.22), Vector3(0, (f + canopy_y) / 2.0, fr - 0.11))
	k.tag = "canopy"
	k.profile(Y, PackedVector2Array([Vector2(fr - 0.2, canopy_y), Vector2(canopy_end, canopy_y + 0.15), Vector2(canopy_end, canopy_y + 0.4), Vector2(fr - 0.2, canopy_y + 0.3)]), W + 0.2, 0.0, 0.04)
	k.tag = "body_ribs"
	for i in 5:
		for sx in [-1.0, 1.0]:
			k.box(M.yellow_dirty, Vector3(0.18, H - 0.25, 0.24), Vector3(sx * (W / 2.0 + 0.15), f + 0.12 + (H - 0.25) / 2.0, t + 1.9 + i * 1.3))
	for sx in [-1.0, 1.0]: k.box(M.yellow_dirty, Vector3(0.24, 0.28, fr - t - 0.4), Vector3(sx * (W / 2.0 + 0.14), f + H - 0.05, (t + fr) / 2.0 - 0.2))
	k.tag = "body_under"
	for x in [-1.1, 1.1]: k.box(M.yellow_dirty, Vector3(0.2, 0.3, 2.0), Vector3(x, f - 0.33, fr - 1.2))   # рёбра днища — впереди задних колёс
	k.box(M.steel, Vector3(1.2, 0.35, 1.0), Vector3(0, f - 0.36, 0.0))    # опора на оси
	k.box(M.steel, Vector3(2.6, 0.2, 0.5), Vector3(0, f - 0.28, 3.3))     # опоры на раму
	k.tag = "decals"
	for sx in [-1.0, 1.0]:
		k.box(M.black_paint, Vector3(0.02, 0.1, 1.3), Vector3(sx * (W / 2.0 + 0.09), f + H - 0.35, fr - 1.6))
		k.box(M.black_paint, Vector3(0.02, 0.05, 1.3), Vector3(sx * (W / 2.0 + 0.09), f + H - 0.52, fr - 1.6))
	k.logo(2.2, 1.1, Vector3(W / 2.0 + 0.28, f + 1.1, (t + fr) / 2.0 - 0.3), PI / 2)
	k.logo(2.2, 1.1, Vector3(-W / 2.0 - 0.28, f + 1.1, (t + fr) / 2.0 - 0.3), -PI / 2)
	return k.build()

## Груз — неровная «шапка» породы (масштабируется по объёму)
static func load_mesh(ore := false) -> MeshInstance3D:
	var M := Kit.mats()
	var sm := SphereMesh.new(); sm.radius = 1.0; sm.height = 2.0; sm.radial_segments = 20; sm.rings = 10
	var arr := sm.get_mesh_arrays(); var v: PackedVector3Array = arr[Mesh.ARRAY_VERTEX]
	var nz := FastNoiseLite.new(); nz.frequency = 2.0
	for i in v.size():
		var p := v[i]; v[i] = p * (0.85 + nz.get_noise_3dv(p) * 0.25)
		if v[i].y < 0.0: v[i].y *= 0.15
	arr[Mesh.ARRAY_VERTEX] = v
	var am := ArrayMesh.new(); am.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arr)
	am.surface_set_material(0, M.ore if ore else M.rock)
	var mi := MeshInstance3D.new(); mi.mesh = am
	return mi
