class_name Kit
extends RefCounted
## Конструктор моделей: примитивы, профили, тела вращения → одна ArrayMesh с поверхностью на материал.
## Ось X — вправо, Y — вверх, Z — вперёд (нос машины).

var _surf := {}   # Material -> {v, n, uv, i}
## Габариты каждой детали (для автоматической проверки пересечений на стенде)
var tag := ""
var screens: Array = []      # экраны: [место, ширина, высота, страница] — их рисует LiveScreen
var dials: Array = []        # стрелки приборов: [место, радиус, показание, материал] — отдельные детали, их двигает LiveDash
var part_boxes: Array = []   # [{aabb: AABB, tag: String}]

static var MAT := {}
static var _ready := false

## Общие PBR-материалы (создаются один раз)
static func mats() -> Dictionary:
	if _ready: return MAT
	_ready = true
	var grime := NoiseTexture2D.new(); grime.seamless = true; grime.width = 256; grime.height = 256
	var gn := FastNoiseLite.new(); gn.frequency = 0.012; gn.fractal_octaves = 3; grime.noise = gn
	grime.color_ramp = Gradient.new(); grime.color_ramp.set_color(0, Color(0.82, 0.79, 0.74)); grime.color_ramp.set_color(1, Color(1, 1, 1))
	var mk := func(c: Color, rough: float, metal: float, dirty := 0.0) -> StandardMaterial3D:
		var m := StandardMaterial3D.new(); m.albedo_color = c; m.roughness = rough; m.metallic = metal
		if dirty > 0.0:
			m.albedo_texture = grime; m.uv1_triplanar = true; m.uv1_world_triplanar = true; m.uv1_scale = Vector3(0.35, 0.35, 0.35) / dirty
		return m
	MAT = {
		"yellow": mk.call(Color(0.93, 0.70, 0.05), 0.42, 0.15, 1.0),
		"yellow_dirty": mk.call(Color(0.78, 0.6, 0.18), 0.7, 0.1, 1.6),
		"black_paint": mk.call(Color(0.08, 0.085, 0.09), 0.5, 0.2, 1.0),
		"steel": mk.call(Color(0.24, 0.25, 0.27), 0.55, 0.65, 1.0),
		"steel_light": mk.call(Color(0.6, 0.62, 0.65), 0.35, 0.85),
		"chrome": mk.call(Color(0.85, 0.86, 0.88), 0.15, 1.0),
		"rubber": mk.call(Color(0.06, 0.06, 0.065), 0.92, 0.0, 2.0),
		"glass": mk.call(Color(0.030, 0.038, 0.040), 0.015, 0.0),
		"grille": mk.call(Color(0.05, 0.05, 0.055), 0.6, 0.5),
		"white": mk.call(Color(0.88, 0.89, 0.9), 0.45, 0.1, 1.0),
		"silver": mk.call(Color(0.66, 0.69, 0.7), 0.4, 0.45, 1.0),
		"blue": mk.call(Color(0.1, 0.38, 0.78), 0.4, 0.2, 1.0),
		"blue_light": mk.call(Color(0.15, 0.55, 0.85), 0.4, 0.2, 1.0),
		"orange": mk.call(Color(0.92, 0.38, 0.06), 0.45, 0.15, 1.0),
		"red": mk.call(Color(0.72, 0.1, 0.08), 0.45, 0.1),
		"tarp": mk.call(Color(0.1, 0.1, 0.11), 0.75, 0.0, 1.0),
		"grey": mk.call(Color(0.55, 0.57, 0.6), 0.6, 0.2, 1.0),
		"dark_grey": mk.call(Color(0.2, 0.21, 0.23), 0.6, 0.4, 1.0),
		"rock": mk.call(Color(0.48, 0.42, 0.36), 0.95, 0.0, 3.0),
		"ore": mk.call(Color(0.36, 0.3, 0.27), 0.95, 0.0, 3.0),
		"hose": mk.call(Color(0.05, 0.05, 0.05), 0.7, 0.0),
		"light": _emissive(Color(1.0, 0.95, 0.8)),
		"tail": _emissive(Color(1.0, 0.1, 0.05)),
		"beacon": _emissive(Color(1.0, 0.55, 0.0)),
	}
	var logo := StandardMaterial3D.new(); logo.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA_SCISSOR; logo.roughness = 0.5
	var img := Image.load_from_file(ProjectSettings.globalize_path("res://assets/logo.jpg")) if FileAccess.file_exists("res://assets/logo.jpg") else null
	if img == null:
		var tex = load("res://assets/logo.jpg")
		if tex: logo.albedo_texture = tex
	else: logo.albedo_texture = ImageTexture.create_from_image(img)
	MAT["logo"] = logo
	return MAT

static func _emissive(c: Color) -> StandardMaterial3D:
	var m := StandardMaterial3D.new(); m.albedo_color = c; m.emission_enabled = true; m.emission = c; m.emission_energy_multiplier = 0.0
	return m

func _s(mat: Material) -> Dictionary:
	if not _surf.has(mat): _surf[mat] = {"v": PackedVector3Array(), "n": PackedVector3Array(), "uv": PackedVector2Array(), "i": PackedInt32Array()}
	return _surf[mat]

func _append(mat: Material, arr: Array, xf: Transform3D) -> void:
	var S := _s(mat); var base: int = S.v.size()
	var v: PackedVector3Array = arr[Mesh.ARRAY_VERTEX]; var nn: PackedVector3Array = arr[Mesh.ARRAY_NORMAL]
	var uv = arr[Mesh.ARRAY_TEX_UV]; var ind = arr[Mesh.ARRAY_INDEX]
	var nb := xf.basis.inverse().transposed()
	var sv: PackedVector3Array = S.v; var sn: PackedVector3Array = S.n; var suv: PackedVector2Array = S.uv; var si: PackedInt32Array = S.i
	var bmin := Vector3(INF, INF, INF); var bmax := -bmin
	var lmin := bmin; var lmax := -lmin
	for k in v.size():
		var p := xf * v[k]
		bmin = bmin.min(p); bmax = bmax.max(p); lmin = lmin.min(v[k]); lmax = lmax.max(v[k])
		sv.append(p); sn.append((nb * nn[k]).normalized())
		suv.append(uv[k] if uv != null and k < uv.size() else Vector2.ZERO)
	if ind == null or ind.size() == 0:
		for k in v.size(): si.append(base + k)
	else:
		for k in ind.size(): si.append(base + ind[k])
	S.v = sv; S.n = sn; S.uv = suv; S.i = si
	if mat != mats().get("logo") and v.size() > 0: part_boxes.append({"aabb": AABB(bmin, bmax - bmin), "tag": tag, "local": AABB(lmin, lmax - lmin), "xf": xf})

static func xform(pos: Vector3, rot := Vector3.ZERO, scl := Vector3.ONE) -> Transform3D:
	return Transform3D(Basis.from_euler(rot).scaled(scl), pos)

## Узкие горизонтальные кромки предметов под открытым небом — для снега (ThinSnow); копятся, только когда включено
static var log_thin: bool = false
static var thin: Array = []

func box(mat: Material, size: Vector3, pos: Vector3, rot := Vector3.ZERO) -> Kit:
	if log_thin and rot.x == 0.0 and rot.z == 0.0 and minf(size.x, size.z) >= 0.018 and minf(size.x, size.z) < 0.17 and maxf(size.x, size.z) > 0.25:
		thin.append([xform(pos, rot), size])
	var m := BoxMesh.new(); m.size = size
	_append(mat, m.get_mesh_arrays(), xform(pos, rot)); return self

func cyl(mat: Material, r_top: float, r_bot: float, h: float, pos: Vector3, rot := Vector3.ZERO, seg := 16) -> Kit:
	var m := CylinderMesh.new(); m.top_radius = r_top; m.bottom_radius = r_bot; m.height = h; m.radial_segments = seg; m.rings = 1
	_append(mat, m.get_mesh_arrays(), xform(pos, rot)); return self

func sphere(mat: Material, r: float, pos: Vector3, scl := Vector3.ONE, seg := 12) -> Kit:
	var m := SphereMesh.new(); m.radius = r; m.height = r * 2; m.radial_segments = seg; m.rings = seg / 2
	_append(mat, m.get_mesh_arrays(), xform(pos, Vector3.ZERO, scl)); return self

## Профиль в плоскости (z, y), выдавленный по X на толщину depth с центром x.
## bevel — фаска по контуру (визуально скругляет кромки).
func profile(mat: Material, pts: PackedVector2Array, depth: float, x := 0.0, bevel := 0.04, base := Transform3D.IDENTITY) -> Kit:
	var arr := Kit.prism(pts, depth, bevel)
	_append(mat, arr, base * Transform3D(Basis.IDENTITY, Vector3(x, 0, 0))); return self

## Контур, сдвинутый внутрь на d, — вершина в вершину (фаска соединяет их попарно); если сдвиг выворачивает кромку — без фаски
static func _inset(pts: PackedVector2Array, d: float) -> PackedVector2Array:
	var n := pts.size(); var o := PackedVector2Array()
	for i in n:
		var e := (pts[i] - pts[(i + n - 1) % n]).normalized(); var f := (pts[(i + 1) % n] - pts[i]).normalized(); var a := Vector2(-e.y, e.x); var b := Vector2(-f.y, f.x); o.append(pts[i] + (a + b) * (d / maxf(1.0 + a.dot(b), 0.25)))
	for i in n: if (o[(i + 1) % n] - o[i]).dot(pts[(i + 1) % n] - pts[i]) <= 0.0: return pts
	return o
static func prism(pts: PackedVector2Array, depth: float, bevel := 0.0) -> Array:
	var v := PackedVector3Array(); var n := PackedVector3Array(); var uv := PackedVector2Array(); var ind := PackedInt32Array()
	var cnt := pts.size()
	# обход против часовой стрелки
	var area := 0.0
	for i in cnt: area += pts[i].x * pts[(i + 1) % cnt].y - pts[(i + 1) % cnt].x * pts[i].y
	if area < 0.0: pts.reverse()
	var tri := Geometry2D.triangulate_polygon(pts)
	var hx := depth / 2.0
	var inner := pts if bevel <= 0.0 else _inset(pts, bevel)
	var tri_in := Geometry2D.triangulate_polygon(inner) if inner != pts else tri
	var hb := hx + (bevel if inner != pts else 0.0)
	var cap_pts := inner if inner != pts else pts
	var cap_tri := tri_in if inner != pts else tri
	# торцы (x = ±hb), внутренний контур
	for side in [-1.0, 1.0]:
		var b := v.size()
		for p in cap_pts: v.append(Vector3(side * hb, p.y, p.x)); n.append(Vector3(side, 0, 0)); uv.append(Vector2(p.x, p.y) * 0.5)
		for k in range(0, cap_tri.size(), 3):
			if side > 0: ind.append_array([b + cap_tri[k], b + cap_tri[k + 1], b + cap_tri[k + 2]])
			else: ind.append_array([b + cap_tri[k], b + cap_tri[k + 2], b + cap_tri[k + 1]])
	# боковая поверхность по внешнему контуру (x = ±hx)
	for i in cnt:
		var a := pts[i]; var c := pts[(i + 1) % cnt]
		var d := (c - a).normalized(); var nrm := Vector3(0, -d.x, d.y)
		var b := v.size(); var L := a.distance_to(c)
		v.append_array([Vector3(-hx, a.y, a.x), Vector3(hx, a.y, a.x), Vector3(hx, c.y, c.x), Vector3(-hx, c.y, c.x)])
		for _k in 4: n.append(nrm)
		uv.append_array([Vector2(0, 0), Vector2(depth, 0), Vector2(depth, L), Vector2(0, L)] as PackedVector2Array)
		ind.append_array([b, b + 2, b + 1, b, b + 3, b + 2])
	# фаска: соединяем внешний контур (x = ±hx) с внутренним (x = ±hb)
	if inner != pts and inner.size() == cnt:
		for side in [-1.0, 1.0]:
			for i in cnt:
				var a := pts[i]; var c := pts[(i + 1) % cnt]; var ai := inner[i]; var ci := inner[(i + 1) % cnt]
				var b := v.size()
				var p0 := Vector3(side * hx, a.y, a.x); var p1 := Vector3(side * hx, c.y, c.x); var p2 := Vector3(side * hb, ci.y, ci.x); var p3 := Vector3(side * hb, ai.y, ai.x)
				var nrm := (p1 - p0).cross(p2 - p0).normalized() * (-1.0 if side > 0 else 1.0)      # наружу: по ходу контура векторное произведение у x > 0 смотрит внутрь
				v.append_array([p0, p1, p2, p3])
				for _k in 4: n.append(nrm)
				uv.append_array([Vector2.ZERO, Vector2(1, 0), Vector2(1, 1), Vector2(0, 1)] as PackedVector2Array)
				if side > 0: ind.append_array([b, b + 1, b + 2, b, b + 2, b + 3])
				else: ind.append_array([b, b + 2, b + 1, b, b + 3, b + 2])
	var arr := []; arr.resize(Mesh.ARRAY_MAX)
	arr[Mesh.ARRAY_VERTEX] = v; arr[Mesh.ARRAY_NORMAL] = n; arr[Mesh.ARRAY_TEX_UV] = uv; arr[Mesh.ARRAY_INDEX] = ind
	return arr

## Тело вращения вокруг оси X (шины, диски, баки): pts — (радиус, x)
func lathe(mat: Material, pts: PackedVector2Array, pos: Vector3, seg := 28, rot := Vector3.ZERO) -> Kit:
	var v := PackedVector3Array(); var n := PackedVector3Array(); var uv := PackedVector2Array(); var ind := PackedInt32Array()
	for s in seg + 1:
		var a := TAU * s / seg; var ca := cos(a); var sa := sin(a)
		for i in pts.size():
			var p := pts[i]
			v.append(Vector3(p.y, ca * p.x, sa * p.x))
			var prev := pts[maxi(i - 1, 0)]; var nxt := pts[mini(i + 1, pts.size() - 1)]
			var t := (nxt - prev).normalized()   # касательная в (r, x)
			var nr := Vector2(t.y, -t.x)          # нормаль в (r, x)
			n.append(Vector3(nr.y, ca * nr.x, sa * nr.x).normalized())
			uv.append(Vector2(float(s) / seg, float(i) / pts.size()))
	var m := pts.size()
	for s in seg:
		for i in m - 1:
			var a := s * m + i; var b := (s + 1) * m + i
			ind.append_array([a, a + 1, b, a + 1, b + 1, b])      # лицо — по часовой стрелке, в ту же сторону, что нормаль (dev/lathe_t.gd)
	var arr := []; arr.resize(Mesh.ARRAY_MAX)
	arr[Mesh.ARRAY_VERTEX] = v; arr[Mesh.ARRAY_NORMAL] = n; arr[Mesh.ARRAY_TEX_UV] = uv; arr[Mesh.ARRAY_INDEX] = ind
	_append(mat, arr, xform(pos, rot)); return self

## Плашка с логотипом компании (нормаль по +X при rot_y = 0 — для бортов)
func logo(w: float, h: float, pos: Vector3, rot_y := PI / 2) -> Kit:
	var q := QuadMesh.new(); q.size = Vector2(w, h)
	_append(mats().logo, q.get_mesh_arrays(), xform(pos, Vector3(0, rot_y, 0))); return self

## Труба/шланг по точкам
func tube(mat: Material, pts: Array, r: float, seg := 6) -> Kit:
	for i in range(1, pts.size()):
		var a: Vector3 = pts[i - 1]; var b: Vector3 = pts[i]; var d := b - a; var L := d.length()
		if L < 0.001: continue
		var m := CylinderMesh.new(); m.top_radius = r; m.bottom_radius = r; m.height = L; m.radial_segments = seg; m.rings = 1
		var up := d / L; var basis := Basis(Quaternion(Vector3.UP, up))
		_append(mat, m.get_mesh_arrays(), Transform3D(basis, (a + b) / 2.0))
	return self

## Эллипсоид: масштаб в локальных осях, затем поворот (для ушей, лапок, крыльев)
func ellipsoid(mat: Material, r: float, pos: Vector3, scl: Vector3, rot: Vector3, seg := 12) -> Kit:
	var m := SphereMesh.new(); m.radius = r; m.height = r * 2; m.radial_segments = seg; m.rings = seg / 2
	_append(mat, m.get_mesh_arrays(), Transform3D(Basis.from_euler(rot) * Basis.from_scale(scl), pos)); return self

## Сплошная конечность: конусы между узлами + сферы в суставах (без разрывов, плавное сужение)
func chain(mat: Material, pts: Array, radii: Array, seg := 10) -> Kit:
	for i in pts.size():
		var r: float = radii[i]
		var sm := SphereMesh.new(); sm.radius = r; sm.height = r * 2; sm.radial_segments = seg; sm.rings = maxi(seg / 2, 4)
		_append(mat, sm.get_mesh_arrays(), Transform3D(Basis.IDENTITY, pts[i]))
		if i == 0: continue
		var a: Vector3 = pts[i - 1]; var b: Vector3 = pts[i]; var d := b - a; var L := d.length()
		if L < 0.00001: continue
		var m := CylinderMesh.new(); m.top_radius = r; m.bottom_radius = radii[i - 1]; m.height = L; m.radial_segments = seg; m.rings = 1
		m.cap_top = false; m.cap_bottom = false
		var dir := d / L
		var bs := Basis(Vector3.RIGHT, PI) if dir.dot(Vector3.UP) < -0.9999 else Basis(Quaternion(Vector3.UP, dir))
		_append(mat, m.get_mesh_arrays(), Transform3D(bs, (a + b) / 2.0))
	return self

## Стрелка прибора: клин с противовесом, ось — z местных осей
static func needle(d: Array) -> MeshInstance3D:
	var r: float = d[1]
	var P: PackedVector2Array = PackedVector2Array([Vector2(-0.24, -0.050), Vector2(0.10, -0.040), Vector2(0.80, -0.010), Vector2(0.80, 0.010), Vector2(0.10, 0.040), Vector2(-0.24, 0.050)])
	var v: PackedVector3Array = PackedVector3Array()
	var n: PackedVector3Array = PackedVector3Array()
	for i: int in range(1, P.size() - 1):
		for q: int in [0, i + 1, i]:      # лицом к водителю
			v.append(Vector3(P[q].x * r, P[q].y * r, 0.0006))
			n.append(Vector3(0, 0, 1))
	var a: Array = []
	a.resize(Mesh.ARRAY_MAX)
	a[Mesh.ARRAY_VERTEX] = v
	a[Mesh.ARRAY_NORMAL] = n
	var m: ArrayMesh = ArrayMesh.new()
	m.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, a)
	m.surface_set_material(0, d[3])
	var o: MeshInstance3D = MeshInstance3D.new()
	o.mesh = m
	o.name = "needle"
	o.set_meta("dial", d[2])
	if d.size() > 4:      # своя дуга шкалы: начало и ход, градусы
		o.set_meta("arc", d[4])
	o.transform = d[0]
	o.visibility_range_end = 16.0
	return o

func build(parent: Node3D = null, cast := true) -> MeshInstance3D:
	var am := ArrayMesh.new()
	var mats_list := []
	for mat in _surf:
		var S: Dictionary = _surf[mat]
		var arr := []; arr.resize(Mesh.ARRAY_MAX)
		arr[Mesh.ARRAY_VERTEX] = S.v; arr[Mesh.ARRAY_NORMAL] = S.n; arr[Mesh.ARRAY_TEX_UV] = S.uv; arr[Mesh.ARRAY_INDEX] = S.i
		am.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arr)
		mats_list.append(mat)
	for k in mats_list.size(): am.surface_set_material(k, mats_list[k])
	var mi := MeshInstance3D.new(); mi.mesh = am
	mi.set_meta("part_boxes", part_boxes.duplicate()); mi.set_meta("kit", true)
	part_boxes.clear()
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON if cast else GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	if parent: parent.add_child(mi)
	for d: Array in dials:
		mi.add_child(needle(d))
	dials.clear()
	for q: Array in screens:
		var sc: MeshInstance3D = MeshInstance3D.new()
		var qm: QuadMesh = QuadMesh.new()
		qm.size = Vector2(q[1], q[2])
		sc.mesh = qm
		sc.transform = q[0]
		sc.name = "Screen"
		sc.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		sc.set_meta("screen", q[3])
		sc.set_meta("decal", true)
		sc.material_override = LiveScreen.off()
		mi.add_child(sc)
	screens.clear()
	_surf.clear()
	return mi

## Табличка с текстом (бортовой номер)
static func plate(text: String, w: float, h: float, bg := Color.WHITE, fg := Color.BLACK) -> MeshInstance3D:
	var mi := MeshInstance3D.new()
	var q := QuadMesh.new(); q.size = Vector2(w, h); mi.mesh = q
	var m := StandardMaterial3D.new(); m.albedo_color = bg; m.roughness = 0.6
	mi.material_override = m
	var lbl := Label3D.new(); lbl.text = text; lbl.modulate = fg; lbl.outline_size = 0; lbl.pixel_size = h / 70.0; lbl.font_size = 64
	lbl.position = Vector3(0, 0, 0.01); lbl.double_sided = false
	mi.add_child(lbl)
	return mi
