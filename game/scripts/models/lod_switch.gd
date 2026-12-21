class_name LodSwitch
extends Node3D
## Уровни детализации самосвала HD785-7 (оптимизация 4, решение заказчика 21.12.2026). Модели уровней строит
## tools/hd785_dev/show/make_lod.py: LOD0 — эксплуатационная модель без изменений, LOD1…3 — облегчённые копии, у которых форма
## отличается от LOD0 не больше чем на 5 / 20 / 65 мм, а детали мельче 1 / 4 / 13 см убраны.
##
## Правило выбора (заказчик: «будет ли заметен переход?»): берётся самый лёгкий уровень, у которого отличие от LOD0 меньше половины
## пикселя на экране, а убранные детали меньше одного пикселя. Пиксель на дальности d: s = 2·d·tg(FOV/2) / H.
##  - d — расстояние от камеры до БЛИЖАЙШЕЙ точки рамки самосвала (не до центра: ближний борт виден крупнее всего);
##  - H — число строк кадра, но не меньше 1440 (запас для экранов 900 и 1080 строк);
##  - FOV — текущий угол камеры: при приближении объективом (20–25°) пиксель меньше, уровни переключаются дальше.
## При камере 50° и H = 1440: LOD1 с 15 м, LOD2 с 62 м, LOD3 с 200 м.
##
## Уровень выбирается ОДИН на всю машину. Встроенный visibility_range Godot для этого не годится: он мерит дальность до центра
## каждой детали отдельно, а LOD2 / LOD3 — объединённые по материалам сетки с центром в середине машины; на границе 62 м детали
## дальнего борта LOD1 исчезали бы раньше, чем появится LOD2 (дыра в машине на несколько метров дальности).
## Переключение без растворения: разница уровней меньше половины пикселя, растворение через прозрачность делало бы машину
## на время перехода полупрозрачной. Запас от дребезга на границе — HYST (на сколько дальше / ближе границы переключаться).
## Резкое приближение камеры: уровень пересчитывается каждый кадр после перемещения камеры (process_priority), все уровни уже
## в памяти — в первом же кадре рядом с машиной рисуется LOD0, без подгрузки.

const ERR_M := [0.0, 0.005, 0.020, 0.065]       ## наибольшее отклонение формы уровня от LOD0, м (make_lod.py LEVELS)
const SMALL_M := [0.0, 0.010, 0.040, 0.130]     ## детали мельче этого убраны из уровня, м
const H_MIN := 1440.0                           ## строк кадра не меньше (запас)
const HYST := 0.05                              ## запас от дребезга: ±5 % дальности

var levels: Array[Node3D] = []                  ## узлы уровней LOD0…LOD3 (дети)
var box := AABB()                               ## рамка машины в осях узла (по LOD0)
var level := 0                                  ## текущий уровень
var force := -1                                 ## ≥ 0 — показывать только этот уровень (стенд, сравнение кадров)
var last_d := 0.0                               ## дальность до ближайшей точки рамки, м (для подписи на стенде)
var last_px := 0.0                              ## размер пикселя на этой дальности, м


func _init() -> void:
	process_priority = 1000                     # после перемещения камеры в этом же кадре


func setup(lv: Array) -> void:
	levels.clear()
	for n in lv:
		levels.append(n)
		if n.get_parent() == null:
			add_child(n)
	box = _aabb(levels[0])
	_show(0)


func _process(_dt: float) -> void:
	update_level()


func update_level() -> void:
	var cam: Camera3D = get_viewport().get_camera_3d() if is_inside_tree() else null
	if cam == null or levels.is_empty():
		return
	var p := global_transform.affine_inverse() * cam.global_position
	var q := p.clamp(box.position, box.end)
	last_d = p.distance_to(q)
	var h := maxf(float(get_viewport().get_visible_rect().size.y), H_MIN)
	last_px = 2.0 * last_d * tan(deg_to_rad(cam.fov) * 0.5) / h
	var want := 0
	for i in range(levels.size() - 1, 0, -1):
		# уровень i допустим, если отклонение < ½ пикселя и убранные детали < 1 пикселя; к своему уровню — с запасом HYST
		var k := (1.0 - HYST) if i <= level else (1.0 + HYST)
		if ERR_M[i] <= 0.5 * last_px * k and SMALL_M[i] <= last_px * k:
			want = i
			break
	if force >= 0:
		want = force
	if want != level or not levels[want].visible:
		_show(want)


## Дальность (до ближайшей точки рамки), с которой включается уровень i, при угле камеры fov и высоте кадра h.
func range_for(i: int, fov: float, h: float) -> float:
	if i <= 0:
		return 0.0
	var px_need := maxf(2.0 * ERR_M[i], SMALL_M[i])
	return px_need * maxf(h, H_MIN) / (2.0 * tan(deg_to_rad(fov) * 0.5))


func _show(i: int) -> void:
	level = i
	for j in levels.size():
		levels[j].visible = (j == i)


static func _aabb(n: Node) -> AABB:
	var out := AABB()
	var first := true
	for gi in n.find_children("*", "GeometryInstance3D", true, false):
		var g := gi as GeometryInstance3D
		var a: AABB = _rel(n, g) * g.get_aabb()
		if first:
			out = a; first = false
		else:
			out = out.merge(a)
	return out


static func _rel(root: Node, n: Node3D) -> Transform3D:
	var xf := Transform3D.IDENTITY
	var cur: Node = n
	while cur != null and cur != root:
		if cur is Node3D:
			xf = (cur as Node3D).transform * xf
		cur = cur.get_parent()
	return xf
