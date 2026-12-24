class_name TruckV2
extends RefCounted
## Самосвал HD785-7 из полной модели-двойника (сцена show_v23, 24.12.2026). Части выгружает tools/hd785_dev/show/make_game.py:
## только видимые детали, отклонение формы от двойника ≤ 2,5 мм. Оси: x — влево, y — вверх, z — вперёд; начало — на земле
## под серединой машины. Дальние уровни (LOD) строит импорт Godot.

const DIR := "res://assets/models/hd785/v2/hd785_v2_%s.glb"
const DUMP := 1.0382            ## полный подъём кузова 59,5°: 48° пола к земле + наклон пола 11,5° в опущенном положении

const NEAR := 45.0             ## дальше — уровень 1 (отклонение 12 мм ≈ 0,3 пикселя), м
const FAR := 160.0             ## дальше — уровень 2 (отклонение 45 мм), м

static var _meta := {}
static var _done := {}

static func exists() -> bool: return ResourceLoader.exists(DIR % "chassis")

static func meta() -> Dictionary:
	if _meta.is_empty():
		_meta = JSON.parse_string(FileAccess.get_file_as_string("res://assets/models/hd785/v2/hd785_v2_meta.json"))
	return _meta

static func v3(a: Array) -> Vector3: return Vector3(a[0], a[1], a[2])

## Часть модели одной сеткой (MeshInstance3D); нет файла — null.
static func part(nm: String) -> MeshInstance3D:
	if not ResourceLoader.exists(DIR % nm): return null
	var root: Node = (load(DIR % nm) as PackedScene).instantiate()
	var src: MeshInstance3D = root as MeshInstance3D if root is MeshInstance3D else root.find_children("*", "MeshInstance3D", true, false)[0]
	var mi := MeshInstance3D.new(); mi.name = "v2_" + nm; mi.mesh = src.mesh; mi.set_meta("part_boxes", [])
	root.free()
	if not _done.has(nm): _done[nm] = true; _fix(mi.mesh, nm)
	for k in 2:                                      # дальние уровни: L1 — с NEAR м, L2 — с FAR м (make_game.py; автоуровни Godot рвали тонкие листы)
		var f := (DIR % nm).replace(".glb", "_L%d.glb" % (k + 1))
		if not ResourceLoader.exists(f): break
		var r2: Node = (load(f) as PackedScene).instantiate(); var s2: MeshInstance3D = r2 as MeshInstance3D if r2 is MeshInstance3D else r2.find_children("*", "MeshInstance3D", true, false)[0]
		var m2 := MeshInstance3D.new(); m2.name = "far%d" % (k + 1); m2.mesh = s2.mesh; m2.set_meta("part_boxes", []); r2.free()
		if not _done.has(f): _done[f] = true; _fix(m2.mesh, nm)
		m2.visibility_range_begin = [NEAR, FAR][k]; mi.add_child(m2)
		if k == 0:
			mi.visibility_range_end = NEAR
			var sh := MeshInstance3D.new(); sh.name = "shade"; sh.mesh = m2.mesh; sh.set_meta("part_boxes", []); sh.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY      # вблизи тень отбрасывает уровень L1: элемент карты теней ≈ 3 см, болты в ней не видны, а стоили 5 млн треугольников на каскад
			sh.visibility_range_end = NEAR; mi.add_child(sh); mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		else: (mi.get_node("far1") as MeshInstance3D).visibility_range_end = FAR
	if nm == "labels": mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF      # надписи толщиной в долю миллиметра
	return mi

## Часть дальше d метров не рисуется совсем (агрегаты и салон закрыты рамой, облицовкой, кабиной).
static func cut_far(mi: MeshInstance3D, d: float) -> void:
	for c in mi.get_children():
		if str(c.name) == "shade": continue
		if c is MeshInstance3D and (c as MeshInstance3D).visibility_range_begin >= d: c.queue_free()
		elif c is MeshInstance3D: (c as MeshInstance3D).visibility_range_end = d
	if mi.visibility_range_end == 0.0: mi.visibility_range_end = d

## Материалы выгрузки: стёкла — прозрачные, краска — с лаком и едва заметной неравномерностью (как у остальной техники игры).
static func _fix(m: Mesh, part_name: String) -> void:
	for i in m.get_surface_count():
		var b := m.surface_get_material(i) as BaseMaterial3D
		if b == null: continue
		var nm := str(b.resource_name).to_lower(); var c := b.albedo_color
		b.cull_mode = BaseMaterial3D.CULL_DISABLED              # тонкие листы — с двух сторон: погрешность упрощения не даёт сквозной дыры
		if part_name.begins_with("wheel") and c.r < 0.2 and b.roughness > 0.7: b.resource_name = "rubber"      # резина: износ протектора показывает tire.gdshader
		if nm.contains("glass"):
			b.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA; b.albedo_color = Color(0.42, 0.52, 0.55, 0.28); b.metallic = 0.0; b.roughness = 0.03
			b.metallic_specular = 1.0; b.cull_mode = BaseMaterial3D.CULL_DISABLED
		elif c.r > 0.6 and c.g > 0.4 and c.b < 0.35 and b.albedo_texture == null:      # жёлтая эмаль Komatsu
			b.clearcoat_enabled = true; b.clearcoat = 0.5; b.clearcoat_roughness = 0.22; b.roughness = 0.45; b.metallic = 0.0

## Цилиндр подъёма кузова из деталей модели: шток с проушиной — на нижнем пальце рамы, гильза — на пальце кузова,
## ступень 2 — на долю хода 1040 / 2085 (мануал: ходы 1045 + 1040).
class Hoist:
	extends RefCounted
	var parent: Node3D
	var body: Node3D
	var b: Vector3
	var t_local: Vector3
	var a0: Vector3
	var l0 := 0.0
	var rod: MeshInstance3D
	var st2: MeshInstance3D
	var barrel: MeshInstance3D

	func _init(p: Node3D, body_pivot: Node3D, side: String) -> void:
		parent = p; body = body_pivot
		var e: Array = TruckV2.meta().eyes[side]; b = TruckV2.v3(e[0]); var t0 := TruckV2.v3(e[1])
		t_local = t0 - TruckV2.v3(TruckV2.meta().piv); a0 = (t0 - b).normalized(); l0 = (t0 - b).length()
		rod = TruckV2.part("rod_" + side); st2 = TruckV2.part("st2_" + side); barrel = TruckV2.part("barrel_" + side)
		for n in [rod, st2, barrel]: if n != null: parent.add_child(n)

	func update() -> void:
		if not is_instance_valid(body) or not body.is_inside_tree(): return
		var t1 := body.transform * t_local; var d := t1 - b; var l := d.length(); var a1 := d / l      # кузов и цилиндр — дети одного узла
		var q := Basis(Quaternion(a0, a1)); var xf := Transform3D(q, b - q * b); var ext := l - l0
		if rod: rod.transform = xf
		if st2: st2.transform = Transform3D(q, xf.origin + a1 * ext * 1.040 / 2.085)
		if barrel: barrel.transform = Transform3D(q, xf.origin + a1 * ext)
