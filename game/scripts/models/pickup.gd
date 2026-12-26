class_name Pickup
extends MachineKit
## Общая часть подробных пикапов (УАЗ Пикап, Hilux): сетки кузова, салона и ходовой из своих файлов, двери и руль на осях, шкалы с живыми стрелками,
## экраны, значки клавиш. Файлы — body.glb, salon.glb, ch.glb в папке машины; их делают сценарии tools/town/pickup. Оси: x — влево, y — вверх, z — вперёд.
const FAR := 45.0                    # дальше салон за стёклами не различить
var art: String = ""
var pre: String = ""                 # начало имён деталей: по нему дворники и загрязнение узнают модель
var v: AuxVehicle
var B: Node3D
static var _src: Dictionary = {}     # папка → имя детали → сетка

## Сетки модели с материалами игры
func _mesh(nm: String, far := 0.0) -> MeshInstance3D:
	if not _src.has(art):
		var d: Dictionary = {}
		for f: String in ["body.glb", "salon.glb", "ch.glb"]:
			var r: Node = (load(art + f) as PackedScene).instantiate()
			for q: MeshInstance3D in r.find_children("*", "MeshInstance3D", true, false):
				d[str(q.name)] = q.mesh
			r.free()
		_src[art] = d
	if not M.has("body_in"):      # отгибы кромок в стыках дверей и капота: та же краска, но свет туда почти не попадает
		var c: Color = (M["body"] as StandardMaterial3D).albedo_color if M["body"] is StandardMaterial3D else Color(0.2, 0.2, 0.2)
		M["body_in"] = plain(Color(c.r * 0.22, c.g * 0.22, c.b * 0.22), 0.8)
	if not M.has("silver_in"):      # металл салона: крыша закрывает небо, поэтому без зеркального отражения неба — иначе накладки белеют
		M["silver_in"] = metal_in(Vector3(0.40, 0.41, 0.43), 0.36, 1.0)
		M["chrome_in"] = metal_in(Vector3(0.58, 0.585, 0.60), 0.12, 0.0)
	var me: Mesh = _src[art][nm]
	var mi: MeshInstance3D = MeshInstance3D.new()
	mi.name = pre + "_" + nm
	mi.mesh = me
	mi.visibility_range_end = far
	for i: int in me.get_surface_count():
		var k0: String = me.surface_get_material(i).resource_name if me.surface_get_material(i) != null else "black"
		var m: Material = M.get(k0, M["black"])
		if m.resource_name == "":
			m.resource_name = k0
		me.surface_set_material(i, m)
	return mi

func _node(nm: String, par: Node3D, x: Transform3D) -> Node3D:
	var n: Node3D = Node3D.new()
	n.name = nm
	n.transform = x
	par.add_child(n)
	v.parts[nm] = n
	return n

func _fixed(L: Array) -> void:
	for nm: String in L:
		B.add_child(_mesh(nm))

## Изнанка кузова под обшивкой: тёмный грунт вместо просвета. Подкрылки (black) и свой внутренний лист (body_in) уже двусторонние: второй слой
## на том же месте спорил бы с ними — в арках рябили треугольники (кадр 172 от 26.12.2026)
static func _one_side(m: Mesh) -> ArrayMesh:
	var r: ArrayMesh = ArrayMesh.new()
	for i: int in m.get_surface_count():
		if not (m.surface_get_material(i).resource_name in ["black", "body_in"]):
			r.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, m.surface_get_arrays(i))
	return r

func _inner(L: Array) -> void:
	var back: StandardMaterial3D = plain(Color(0.020, 0.020, 0.022), 0.85)
	back.cull_mode = BaseMaterial3D.CULL_FRONT
	back.resource_name = "изнанка"
	for nm: String in L:
		var li: MeshInstance3D = _mesh(nm, 60.0)
		li.name = "%s_back_%s" % [pre, nm]
		li.mesh = _one_side(li.mesh)
		if li.mesh.get_surface_count() == 0:
			li.free()
			continue
		li.material_override = back
		li.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		B.add_child(li)

## Краска легковой машины: слой цвета под толстым гладким лаком. С общей краской техники (блеск 0,42) кузов был глухим чёрным — небо
## в капоте почти не отражалось (кадр 163)
static func coat(c: Color, met: float) -> StandardMaterial3D:
	var m: StandardMaterial3D = StandardMaterial3D.new()
	m.albedo_color = c
	GlbModel._pbr(m, "paint_body")
	m.metallic = met
	m.detail_enabled = false
	return m

## Металл накладок салона: отражает окна, а не всё небо (cab_metal.gdshader)
static func metal_in(tone: Vector3, rough: float, brush: float) -> ShaderMaterial:
	var m: ShaderMaterial = ShaderMaterial.new()
	m.shader = load("res://shaders/cab_metal.gdshader")
	m.set_shader_parameter("tone", tone)
	m.set_shader_parameter("rough", rough)
	m.set_shader_parameter("brush", brush)
	return m

## Накладки внутри кабины получают свой металл
func _inside(mi: MeshInstance3D) -> void:
	for i: int in mi.mesh.get_surface_count():
		var k0: String = mi.mesh.surface_get_material(i).resource_name
		if k0 == "silver" or k0 == "chrome":
			M[k0 + "_in"].resource_name = k0 + "_in"
			mi.mesh.surface_set_material(i, M[k0 + "_in"])

func _cab(L: Array) -> void:
	for nm: String in L:
		var mi: MeshInstance3D = _mesh(nm, FAR)
		_inside(mi)
		B.add_child(mi)
		CabinLight.mark(mi)

## Двери, капот и задний борт — на своих петлях, карты дверей едут вместе с дверью
func _hinged(P: Dictionary) -> void:
	for nm: String in P:
		var n: Node3D = _node(nm, B, Transform3D(Basis.IDENTITY, P[nm]))
		for q: String in ([nm, nm.replace("door", "trim")] if nm.begins_with("door") else [nm]):
			var mi: MeshInstance3D = _mesh(q, FAR if q.begins_with("trim") else 0.0)
			mi.position = -(P[nm] as Vector3)
			n.add_child(mi)
			if q.begins_with("trim"):
				_inside(mi)
				CabinLight.mark(mi)

func _steer(hub: Vector3, tilt: float) -> void:
	var st: Node3D = _node("steer_wheel", B, _fr(hub, tilt))
	var sw: MeshInstance3D = _mesh("steer", FAR)
	st.add_child(sw)
	_inside(sw)
	CabinLight.mark(sw)

## Колёса; суппорт и щит тормоза не вращаются с колесом
func _wheels(zf: float, zr: float, tr: float, wr: float) -> void:
	for q: Array in [["f", zf], ["r", zr]]:
		for x: float in [-1.0, 1.0]:
			var n: Node3D = _node("wheel_%s_%s" % [q[0], x], v, Transform3D(Basis(Vector3.UP, 0.0 if x > 0.0 else PI), Vector3(x * tr, wr, q[1])))
			n.add_child(_mesh("wheel"))
			var br: MeshInstance3D = _mesh("brake_" + str(q[0]), 60.0)
			n.add_child(br)
			n.set_meta("still", br)
			v.wheel_nodes.append([n, wr, false, n.rotation.y, 0.0, zf - zr])
	v.wheelbase = zf - zr

func _eye(p: Vector3) -> void:
	var eye: Marker3D = Marker3D.new()
	eye.name = "Eye"
	eye.position = p
	eye.rotation.y = PI
	B.add_child(eye)
	MirrorAim.fit(B, p, M["mirror"])

## Оси узла на колонке или щитке: x — вправо от водителя, y — вверх, z — к водителю (в сценариях сеток — fr)
static func _fr(c: Vector3, tilt: float) -> Transform3D:
	var t: float = deg_to_rad(tilt)
	var z: Vector3 = Vector3(0, sin(t), -cos(t))
	var y: Vector3 = Vector3(0, cos(t), sin(t))
	return Transform3D(Basis(y.cross(z), y, z), c)

## Материал с рельефом: рисунок ложится по трём осям, side — сторона плитки в метрах
func _tex(c: Color, r: float, side: float, nrm: String, alb := "", depth := 1.0) -> StandardMaterial3D:
	var m: StandardMaterial3D = plain(c, r)
	m.uv1_triplanar = true
	m.uv1_triplanar_sharpness = 6.0
	m.uv1_scale = Vector3.ONE / side
	m.normal_enabled = true
	m.normal_texture = load(art + nrm + ".png")
	m.normal_scale = depth
	if alb != "":
		m.albedo_texture = load(art + alb + ".png")
	m.texture_filter = BaseMaterial3D.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS_ANISOTROPIC
	return m

## Шкала с большой стрелкой и малым указателем под ней. c — центр в осях щитка X, w — сторона рисунка; r — длины стрелок; dy — центр малого указателя ниже
func _face(X: Transform3D, c: Vector2, w: float, tx: String, big: String, small: String, r: Vector2, dy: float, needle := "redt") -> void:
	var mi: MeshInstance3D = MeshInstance3D.new()
	var qm: QuadMesh = QuadMesh.new()
	qm.size = Vector2.ONE * w
	mi.mesh = qm
	var m: StandardMaterial3D = StandardMaterial3D.new()
	m.albedo_texture = load(art + tx)
	m.roughness = 0.55
	m.emission_enabled = true      # подсветка шкалы: видна в сумерках
	m.emission_texture = m.albedo_texture
	m.emission_energy_multiplier = 0.05
	m.texture_filter = BaseMaterial3D.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS_ANISOTROPIC
	mi.material_override = m
	mi.transform = X * Transform3D(Basis.IDENTITY, Vector3(c.x, c.y, -0.0117))
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	mi.visibility_range_end = 12.0
	mi.name = "face"
	B.add_child(mi)
	CabinLight.mark(mi)
	for e: Array in [[Vector2.ZERO, r.x, big, 225.0, 270.0, 0.0072], [Vector2(0, -dy), r.y, small, 150.0, 120.0, 0.0034]]:
		if str(e[2]) == "":
			continue
		var p: Vector2 = c + (e[0] as Vector2)
		k.dials.append([X * Transform3D(Basis.IDENTITY, Vector3(p.x, p.y, -0.0086)), e[1], e[2], M[needle], Vector2(e[3], e[4])])
		cyl("black", X * Vector3(p.x, p.y, -0.0117), X * Vector3(p.x, p.y, -0.0064), e[5], 28)

func _dials_done() -> void:
	var n: MeshInstance3D = k.build(B)
	n.name = pre + "_dials"
	n.visibility_range_end = FAR
	CabinLight.mark(n)
	k = Kit.new()

## Значки и подписи клавиш: icons.json — узел → [ячейка листа 8×8, место, вправо, вверх, ширина, высота, цвет]; рисунки — icons.png (tools/town/pickup/icons.py)
func _icons(P: Dictionary) -> void:
	var j: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(art + "icons.json"))
	var m: StandardMaterial3D = StandardMaterial3D.new()
	m.resource_name = "icons"
	m.albedo_texture = load(art + "icons.png")
	m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	m.vertex_color_use_as_albedo = true
	m.roughness = 0.5
	m.emission_enabled = true      # подсветка клавиш в сумерках едва заметна
	m.emission = Color(0.85, 0.90, 1.0) * 0.03
	m.texture_filter = BaseMaterial3D.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS_ANISOTROPIC
	var C: Array[Color] = [Color(0.80, 0.82, 0.82), Color(0.85, 0.10, 0.06), Color(0.10, 0.75, 0.25)]
	for nm: String in j:
		var st: SurfaceTool = SurfaceTool.new()
		st.begin(Mesh.PRIMITIVE_TRIANGLES)
		var i0: int = 0
		for q: Array in j[nm]:
			var o: Vector3 = Vector3(q[1], q[2], q[3])
			var u: Vector3 = Vector3(q[4], q[5], q[6])
			var w: Vector3 = Vector3(q[7], q[8], q[9])
			var uv: Vector2 = Vector2(int(q[0]) % 8, int(q[0]) / 8)
			for e: Vector2 in [Vector2(-0.5, -0.5), Vector2(0.5, -0.5), Vector2(0.5, 0.5), Vector2(-0.5, 0.5)]:
				st.set_normal(u.cross(w))
				st.set_color(C[int(q[12]) if q.size() > 12 else 0])
				st.set_uv((uv + Vector2(e.x + 0.5, 0.5 - e.y)) / 8.0)
				st.add_vertex(o + u * e.x * float(q[10]) + w * e.y * float(q[11]) + u.cross(w) * 0.0003)
			for t: int in [0, 2, 1, 0, 3, 2]:
				st.add_index(i0 + t)
			i0 += 4
		var mi: MeshInstance3D = MeshInstance3D.new()
		mi.name = "icons"
		mi.mesh = st.commit()
		mi.material_override = m
		mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		mi.visibility_range_end = 9.0
		var dr: String = nm.replace("trim", "door")
		if nm == "steer":
			(v.parts["steer_wheel"] as Node3D).add_child(mi)
		elif P.has(dr):
			mi.position = -(P[dr] as Vector3)
			(v.parts[dr] as Node3D).add_child(mi)
		else:
			B.add_child(mi)
		CabinLight.mark(mi)
