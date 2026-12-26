class_name RayScene
extends Node
## Геометрия мира для трассировки лучей (shaders/ray_trace.gdshaderinc). Готовых отражений лучами в Godot 4.8 нет, поэтому лучи считает обычный шейдер по дереву коробок (BVH):
## у каждой сетки своё дерево, экземпляры собраны в общее дерево сцены, подвижная техника — отдельным списком с новым положением каждый кадр.
## Дерево строится в фоновых потоках: треугольники сортируются по кривой Мортона, диапазон делится по старшему различному биту.
const W := 4096; const LEAF := 3; const TEX := 512; const LAYERS := 144
const SKIP := ["litter", "litter_film", "leaf_carpet", "steppe_grass", "scrub", "dust_move", "dust_puff", "fling", "lamp_glow", "wet_overlay", "chainlink", "stone_scatter", "spill_stone", "spill_loose", "loose_bank", "road", "terrain", "near_relief", "sky", "camera_look", "scan_rock", "rock_stone", "hair", "veg_map"]
static var me: RayScene = null
static var SPR := PackedInt64Array()
static var open_q := 0.25          # качество рассеянного света лучами: 1 — восемь лучей на точку (съёмка), 0,25 — два (игра), 0 — без лучей
var on := false; var busy := false
var _mesh := {}          # ключ сетки → {arr…, root}
var _job: Array = []     # очередь построения
var _ins: Array = []     # [Transform3D, ключ сетки, материалы, AABB]
var _vm := {}; var _mk := {}            # набор материалов → номер первого
var _mt := PackedFloat32Array(); var _layer := {}; var _img: Array[Image] = []; var _um := {}
var _dyn: Array = []     # [узел, ключ сетки, материалы, AABB]
var _dt: ImageTexture = null; var _lt: ImageTexture = null; var _hold: Array = []; var _root := 0; var _acc := 0.0

static func ensure() -> void:
	if me != null and is_instance_valid(me): return
	me = RayScene.new(); me.name = "RayScene"; G.world.add_child(me)
## Включить или выключить отражения лучами (настройки игры). Первое включение строит деревья в фоне
static var _want := true
static func want(v: bool) -> void:
	_want = v; if me != null and is_instance_valid(me): me._use()
func _use() -> void:
	if _want and not _hold.is_empty(): on = true
	elif _want and not busy and not G.world.args.has("shot") and DisplayServer.get_name() != "headless": build(false); return
	else: on = false
	G.world.env_ctrl.env.ssr_enabled = not on; RenderingServer.global_shader_parameter_set("rt_a", Vector4(1.0 if on else 0.0, _root, 0, 0))
func _ready() -> void:
	if SPR.is_empty():
		SPR.resize(1024)
		for i in 1024:
			var r := 0
			for b in 10: r |= ((i >> b) & 1) << (3 * b)
			SPR[i] = r
	process_priority = 90

## --- Сбор сцены ---
func gather() -> void:
	var t0 := Time.get_ticks_msec(); _ins.clear(); _dyn.clear()
	for v in G.world.vehicles: if is_instance_valid(v) and v is Node3D: _vehicle(v)
	_walk(G.world); print("лучи: экземпляров ", _ins.size(), ", техники ", _dyn.size(), ", сеток ", _mesh.size(), ", сбор ", Time.get_ticks_msec() - t0, " мс")
func _walk(n: Node) -> void:
	if n in G.world.vehicles or n is CanvasItem or n is GPUParticles3D or n is Viewport: return
	if n is Node3D and not (n as Node3D).visible: return
	if n.has_meta("rt") and not n.get_meta("rt"): return
	if n is MeshInstance3D and n.mesh != null: _add(n, n.mesh, n.global_transform)
	elif n is MultiMeshInstance3D and n.multimesh != null and n.multimesh.mesh != null:
		var mm: MultiMesh = n.multimesh; var bb := mm.mesh.get_aabb()
		if not _ok(n, mm.mesh): pass
		elif bb.get_longest_axis_size() > 0.35 and mm.instance_count < 3000:
			var g: Transform3D = n.global_transform; var c := mm.instance_count if mm.visible_instance_count < 0 else mm.visible_instance_count
			for i in c: _add(n, mm.mesh, g * mm.get_instance_transform(i))
	for c in n.get_children(): _walk(c)
func _ok(n: GeometryInstance3D, m: Mesh) -> bool:
	if n.has_meta("rt"): return n.get_meta("rt")
	if n.visibility_range_begin > 0.0 or n.cast_shadow == GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY or not (m is ArrayMesh or m is PrimitiveMesh) or n.has_meta("indoor") and false: return false
	return true
func _add(n: GeometryInstance3D, m: Mesh, xf: Transform3D) -> void:
	if not _ok(n, m) or m.get_surface_count() == 0: return
	var bb := xf * m.get_aabb(); if bb.get_longest_axis_size() < 0.22 or bb.get_longest_axis_size() > 700.0: return
	var ms := _mats(n, m); if ms.is_empty(): return
	var k := _key(m, ms, str(n.get_path())); _ins.append([xf, k, _mset(ms), bb])
## Материалы поверхностей; невидимые для луча — null
func _mats(n: GeometryInstance3D, m: Mesh) -> Array:
	var o := []; var any := false
	for s in m.get_surface_count():
		var a: Material = n.material_override; if a == null and n is MeshInstance3D: a = (n as MeshInstance3D).get_active_material(s)
		if a == null: a = m.surface_get_material(s)
		if a is ShaderMaterial and (a.shader == null or a.shader.resource_path.get_file().get_basename() in SKIP): a = null; o.append(null); continue
		if a is BaseMaterial3D and a.transparency == BaseMaterial3D.TRANSPARENCY_ALPHA and a.albedo_color.a < 0.12: o.append(null); continue
		any = true; o.append(a if a != null else 0)
	return o if any else []
func _key(m: Mesh, ms: Array, who := "") -> String:
	var fl := 0
	for i in ms.size(): fl = fl * 4 + (3 if ms[i] == null else (2 if _glass(ms[i]) else (1 if _holes(ms[i]) else 0)))
	var k := "%d_%d" % [m.get_rid().get_id(), fl]; if _mesh.has(k): return k
	var P: Array = []; var sz := m.get_aabb().get_longest_axis_size(); var bud := 5000 if sz < 12.0 else 30000
	for s in mini(m.get_surface_count(), 63):
		if ms[s] == null or (m is ArrayMesh and (m as ArrayMesh).surface_get_primitive_type(s) != Mesh.PRIMITIVE_TRIANGLES): continue
		var A := m.surface_get_arrays(s); var v: PackedVector3Array = A[Mesh.ARRAY_VERTEX]; if v.is_empty(): continue
		var ix: PackedInt32Array = A[Mesh.ARRAY_INDEX] if A[Mesh.ARRAY_INDEX] != null else PackedInt32Array(); var tn := ix.size() / 3 if not ix.is_empty() else v.size() / 3
		var top := 24000 if _foliage(ms[s]) else bud      # листья — отдельные карточки: упрощение превращало крону в горсть прямоугольников (кадр 152)
		if tn > top: ix = _lod(m, s, v.size(), ix, top)
		var f := 0; if _glass(ms[s]): f = 2
		elif _holes(ms[s]): f = 1
		P.append([v, A[Mesh.ARRAY_NORMAL], A[Mesh.ARRAY_TEX_UV], A[Mesh.ARRAY_COLOR], ix, s | f << 6, null, top])
	_mesh[k] = {"src": P, "who": who}; _job.append(k); return k
## Готовый упрощённый уровень из импорта, ближайший к пределу
static func _lod(m: Mesh, s: int, nv: int, ix: PackedInt32Array, bud: int) -> PackedInt32Array:
	if not (m is ArrayMesh): return ix
	for q: Variant in RenderingServer.mesh_get_surface(m.get_rid(), s).get("lods", []):
		var ib: PackedByteArray = q[1] if q is Array else q.index_data; var j := PackedInt32Array()
		if nv <= 65536:
			j.resize(ib.size() / 2)
			for i in j.size(): j[i] = ib.decode_u16(i * 2)
		else: j = ib.to_int32_array()
		ix = j; if j.size() / 3 <= bud: break
	return ix
## Упрощение сетки без готовых уровней (выполняется в потоке)
static func _thin(s: Array) -> void:
	var bud: int = s[7]; var n: int = s[4].size() / 3 if not s[4].is_empty() else s[0].size() / 3
	if n <= bud * 1.5: return
	var A := []; A.resize(Mesh.ARRAY_MAX); A[Mesh.ARRAY_VERTEX] = s[0]; if not s[4].is_empty(): A[Mesh.ARRAY_INDEX] = s[4]
	var st := SurfaceTool.new(); st.create_from_arrays(A); if s[4].is_empty(): st.index()
	if s[4].is_empty():      # после склейки вершин номера не совпадают со старыми — берём первую вершину с тем же местом
		var B := st.commit_to_arrays(); var at := {}; var v: PackedVector3Array = s[0]
		for i in v.size(): if not at.has(v[i]): at[v[i]] = i
		var w: PackedVector3Array = B[Mesh.ARRAY_VERTEX]; var ix := st.generate_lod(1.0, bud * 3)
		for i in ix.size(): ix[i] = at.get(w[ix[i]], 0)
		if ix.size() > 0: s[4] = ix
	else:
		var ix := st.generate_lod(1.0, bud * 3); if ix.size() > 0: s[4] = ix
	if s[4].size() / 3 > bud * 3: _weld(s)
## Мелочь, которую упрощение не берёт (тысячи отдельных деталей): вершины стягиваются в ячейки, вырожденные треугольники выпадают
static func _weld(s: Array) -> void:
	var v: PackedVector3Array = s[0]; var ix: PackedInt32Array = s[4]; var a := v[0]; var b := v[0]
	for p in v: a = a.min(p); b = b.max(p)
	var e := b - a; var c := clampf(maxf(e.x, maxf(e.y, e.z)) / 110.0, 0.03, 0.12); var k := Vector3.ONE / c; var cell := {}; var to := PackedInt32Array(); to.resize(v.size())
	for i in v.size():
		var q := Vector3i((v[i] - a) * k); var h := q.x | q.y << 14 | q.z << 28; var r: int = cell.get(h, -1)
		if r < 0: cell[h] = i; r = i
		to[i] = r
	var out := PackedInt32Array(); var seen := {}
	for t in ix.size() / 3:
		var x := to[ix[t * 3]]; var y := to[ix[t * 3 + 1]]; var z := to[ix[t * 3 + 2]]; if x == y or y == z or x == z: continue
		var h := mini(x, mini(y, z)) << 40 ^ (x + y + z) << 8 ^ (maxi(x, maxi(y, z)) & 0xFF); if seen.has(h): continue
		seen[h] = true; out.append(x); out.append(y); out.append(z)
	s[4] = out
static func _foliage(m: Variant) -> bool: return m is ShaderMaterial and m.shader != null and m.shader.resource_path.get_file() == "plant.gdshader"
## Материал с прорезями: луч проходит там, где картинка прозрачна
static func _holes(m: Variant) -> bool: return _foliage(m) or m is BaseMaterial3D and m.transparency in [BaseMaterial3D.TRANSPARENCY_ALPHA_SCISSOR, BaseMaterial3D.TRANSPARENCY_ALPHA_HASH]
static func _glass(m: Variant) -> bool: return m is ShaderMaterial and m.shader != null and m.shader.resource_path.get_file() in ["car_glass.gdshader", "window_glass.gdshader", "soiled_glass.gdshader"]
## Техника: все детали одной жёсткой группы — одна сетка в осях группы
func _vehicle(v: Node3D) -> void:
	var gr := {}; _parts(v, v, gr)
	for g: Node3D in gr:
		var L: Array = gr[g]; var S := []; var ms := []; var bb := AABB(); var inv := g.global_transform.affine_inverse(); var tot := 0
		for q: Array in L: tot += 1
		var k := "v|%s|%s|%s" % [v.get_script().resource_path if v.get_script() != null else "", v.get("kind"), g.name if g != v else "."]
		if _vm.has(k): var e: Array = _vm[k]; _dyn.append([g, k, e[0], e[1]]); continue
		for q: Array in L:
			var mi: MeshInstance3D = q[0]; var xf := inv * mi.global_transform; var b := xf * mi.mesh.get_aabb(); if b.get_longest_axis_size() < 0.45: continue
			bb = b if bb.size == Vector3.ZERO else bb.merge(b); var mm := _mats(mi, mi.mesh)
			for s in mi.mesh.get_surface_count():
				if mm.is_empty() or mm[s] == null: continue
				var id := ms.find(mm[s])
				if id < 0 and ms.size() >= 60: id = 0
				if id < 0: id = ms.size(); ms.append(mm[s])
				var A := mi.mesh.surface_get_arrays(s); var ix: PackedInt32Array = A[Mesh.ARRAY_INDEX] if A[Mesh.ARRAY_INDEX] != null else PackedInt32Array(); var vv: PackedVector3Array = A[Mesh.ARRAY_VERTEX]; var bud := clampi(int((b.size.x * b.size.y + b.size.y * b.size.z + b.size.z * b.size.x) * 28.0), 40, 2500)
				if ix.size() / 3 > bud: ix = _lod(mi.mesh, s, vv.size(), ix, bud)
				S.append([xf * vv, A[Mesh.ARRAY_NORMAL], A[Mesh.ARRAY_TEX_UV], A[Mesh.ARRAY_COLOR], ix, id | (2 if _glass(mm[s]) else 0) << 6, xf.basis, bud])
		if S.is_empty(): continue
		_mesh[k] = {"src": S, "who": str(g.get_path())}; _job.append(k); var st := _mset(ms); _vm[k] = [st, bb]; _dyn.append([g, k, st, bb])
func _parts(n: Node, g: Node3D, gr: Dictionary) -> void:
	if n is Node3D and (not n.visible or n.has_meta("rt") and not n.get_meta("rt")): return
	if n is Node3D and n != g and n.name.to_lower() in ["body", "body_pivot", "dump_body", "boom", "arm", "bucket", "upper", "house", "blade"] and gr.size() < 6: g = n
	if n is MeshInstance3D and n.mesh != null and _ok(n, n.mesh): if not gr.has(g): gr[g] = []
	if n is MeshInstance3D and n.mesh != null and _ok(n, n.mesh): gr[g].append([n])
	for c in n.get_children(): _parts(c, g, gr)

## --- Материалы ---
func _mset(ms: Array) -> int:
	var k := ""
	for m in ms: k += ("%d," % m.get_instance_id()) if m is Material else "-,"
	if _mk.has(k): return _mk[k]
	var b := _mt.size() / 12; _mk[k] = b
	for m in ms: _mt.append_array(_row(m) if m is Material else PackedFloat32Array([0.3, 0.3, 0.3, -1, 0, 0, 0, 0, 1, 1, 0.5, 0.04]))
	return b
## Строка материала: цвет, слой картинки | свечение, признаки (1 — цвет вершин, 2 — рисунок по осям мира, 4 — блеск, 8 — картинка светится) | масштаб развёртки, повторов на метр, отражение при прямом взгляде
func _row(m: Material) -> PackedFloat32Array:
	var c := Color(0.35, 0.34, 0.32); var tx: Texture2D = null; var em := Color(0, 0, 0); var fl := 0; var sc := Vector2.ONE; var f0 := 0.04; var dens := 1.0; var lin := false
	if m is BaseMaterial3D:
		c = m.albedo_color; tx = m.albedo_texture; sc = Vector2(m.uv1_scale.x, m.uv1_scale.y); if m.vertex_color_use_as_albedo: fl |= 1
		if m.uv1_triplanar: fl |= 2; dens = sc.x
		if m.emission_enabled: em = m.emission.srgb_to_linear() * m.emission_energy_multiplier; if m.emission_texture != null: tx = m.emission_texture; fl |= 8
		if m.roughness < 0.22: fl |= 4; f0 = 0.05
		if m.metallic > 0.5: f0 = lerpf(0.05, 0.75, m.metallic); fl |= 4 if m.roughness < 0.35 else 0
	elif m is ShaderMaterial and m.shader != null:
		var n: String = m.shader.resource_path.get_file().get_basename(); var P := func(k: String, d: Variant) -> Variant: var v: Variant = m.get_shader_parameter(k); return d if v == null else v
		match n:
			"facade": c = P.call("col", c); if float(P.call("use_vc", 0.0)) > 0.5: fl |= 1; c = Color.WHITE
			"prop":
				var md: int = P.call("mode", 0); c = P.call("col", c) if md == 0 or md == 1 else Color.WHITE; if md > 0: tx = P.call("tx_d", null); if md == 1: fl |= 2; sc = Vector2.ONE * float(P.call("scl", 1.0)); dens = sc.x
			"car_paint": fl |= 4; f0 = 0.055; c = P.call("paint", c); if float(P.call("use_tex", 0.0)) > 0.5: tx = P.call("tx_d", null); c = Color.WHITE
			"car_glass", "window_glass", "soiled_glass": c = Color(0.10, 0.11, 0.115); fl |= 4; f0 = 0.09
			"plant", "plant_wood":
				tx = P.call("tx_d", null)
				var t: Vector3 = P.call("tone", Vector3.ONE)
				lin = true
				var kp: int = P.call("kind", 0)
				var dk: Vector3 = Vector3(0.272, 0.264, 0.152) if kp == 0 else Vector3.ONE * 0.68      # те же множители, что в plant.gdshaderinc: цвет листа и средняя глубина кроны (без них куст в зеркале вчетверо ярче настоящего, кадр 173)
				c = Color(t.x * dk.x, t.y * dk.y, t.z * dk.z)
			"town_leaf": c = Color(0.10, 0.16, 0.05); lin = true
			"interior", "interior_2s":      # отделка и мебель помещений (RoomSet)
				c = P.call("tint", c); tx = P.call("t_d", null); var mt: float = P.call("metal", 0.0); var rg: float = P.call("rough", 0.5); if rg < 0.22 or (mt > 0.5 and rg < 0.4): fl |= 4
				if mt > 0.5: f0 = lerpf(0.05, 0.75, mt)
				if int(P.call("uv_mode", 0)) == 0: fl |= 2; sc = Vector2.ONE / maxf(float(P.call("scale", 1.0)), 0.01); dens = sc.x
				else: sc = Vector2.ONE / maxf(float(P.call("scale", 1.0)), 0.01)
				if float(P.call("glow_k", 0.0)) > 0.0: var gl := c.srgb_to_linear() * minf(float(P.call("glow_k", 0.0)) * float(P.call("k_lamp", 10.0)), 6.0); em = gl
			"flag", "cloth", "cloth_item": tx = P.call("tx_d", P.call("tex", null)); c = Color.WHITE
			_:
				if n.begins_with("town"):
					var kd: int = P.call("kind", 0); var t: Vector3 = P.call("pav_tone", Vector3.ONE); lin = true
					if kd == 2: c = Color(0.074, 0.090, 0.045)      # как gr в town_common
					elif kd == 0: c = Color(0.128, 0.122, 0.114)
					else: tx = P.call("tx_d", null); c = Color(t.x, t.y, t.z); fl |= 2; sc = Vector2.ONE / float(P.call("pav_scl", 2.4)); dens = sc.x
				else:
					for k in ["paint", "col", "color", "tint", "base", "albedo"]: var v: Variant = m.get_shader_parameter(k); if v is Color: c = v; break
					for k in ["tx_d", "albedo_tex", "tex", "s_d", "tex_d"]: var v: Variant = m.get_shader_parameter(k); if v is Texture2D: tx = v; if not (m.get_shader_parameter("tint") is Color): c = Color.WHITE; break
	var ly := _slot(tx, _holes(m)) if tx != null else -1; if tx != null and ly < 0: c = c * _avg(tx)
	var q := c if lin else c.srgb_to_linear(); return PackedFloat32Array([q.r, q.g, q.b, ly, em.r, em.g, em.b, fl, sc.x, sc.y, dens, f0])
## need — картинка с прорезями: без неё лист станет прямоугольником, для таких оставлен запас слоёв
func _slot(t: Texture2D, need := false) -> int:
	if _layer.has(t): return _layer[t]
	if _img.size() >= (LAYERS if need else LAYERS - 12): return -1
	var im := t.get_image(); if im == null: _layer[t] = -1; return -1
	im = im.duplicate(); if im.is_compressed(): im.decompress()
	im.clear_mipmaps(); im.convert(Image.FORMAT_RGBA8); im.resize(TEX, TEX, Image.INTERPOLATE_BILINEAR if im.get_width() <= TEX * 2 else Image.INTERPOLATE_TRILINEAR); im.generate_mipmaps(); _layer[t] = _img.size(); _img.append(im); return _layer[t]
func _avg(t: Texture2D) -> Color:
	if _um.has(t): return _um[t]
	var im := t.get_image(); var c := Color(0.5, 0.5, 0.5)
	if im != null: im = im.duplicate(); if im.is_compressed(): im.decompress()
	if im != null: im.resize(1, 1, Image.INTERPOLATE_TRILINEAR); c = im.get_pixel(0, 0)
	_um[t] = c; return c

## --- Деревья ---
## Коробки → порядок и узлы (4 точки на узел). at — номер первого узла и первого листа в общих картах
static func tree(lo: PackedVector3Array, hi: PackedVector3Array, leaf: int) -> Array:
	var n := lo.size(); var a := Vector3.INF; var b := -Vector3.INF
	for i in n: var c := lo[i] + hi[i]; a = a.min(c); b = b.max(c)
	var e := b - a; var k := Vector3(1023.0 / maxf(e.x, 1e-6), 1023.0 / maxf(e.y, 1e-6), 1023.0 / maxf(e.z, 1e-6)); var key := PackedInt64Array(); key.resize(n)
	for i in n: var q := (lo[i] + hi[i] - a) * k; key[i] = (SPR[int(q.x)] | SPR[int(q.y)] << 1 | SPR[int(q.z)] << 2) << 24 | i
	key.sort(); var N := PackedFloat32Array(); var ord := PackedInt32Array(); ord.resize(n)
	for i in n: ord[i] = key[i] & 0xFFFFFF
	N.resize(16); _node(key, ord, lo, hi, 0, n, leaf, N, 0, 0); return [ord, N]
static func _split(key: PackedInt64Array, a: int, b: int, dep: int) -> int:
	if dep > 11: return (a + b) >> 1
	var x := (key[a] >> 24) ^ (key[b - 1] >> 24); if x == 0: return (a + b) >> 1
	var bit := 0
	while x > 1: x >>= 1; bit += 1
	var m := 1 << (bit + 24); var l := a; var r := b - 1
	while l + 1 < r:
		var c := (l + r) >> 1
		if key[c] & m: r = c
		else: l = c
	return r
static func _box(ord: PackedInt32Array, lo: PackedVector3Array, hi: PackedVector3Array, a: int, b: int) -> AABB:
	var p := Vector3.INF; var q := -Vector3.INF
	for i in range(a, b): var j := ord[i]; p = p.min(lo[j]); q = q.max(hi[j])
	return AABB(p, q - p)
static func _node(key: PackedInt64Array, ord: PackedInt32Array, lo: PackedVector3Array, hi: PackedVector3Array, a: int, b: int, leaf: int, N: PackedFloat32Array, at: int, dep: int) -> AABB:
	var B := AABB(); var o := at * 16; var m := b if b - a <= leaf else _split(key, a, b, dep)
	for s in 2:
		var u := a if s == 0 else m; var w := m if s == 0 else b; var ref := float(u); var cnt := float(w - u); var bb: AABB
		if w <= u: N[o + 8] = 1e9; N[o + 9] = 1e9; N[o + 10] = 1e9; N[o + 12] = 1e9; N[o + 13] = 1e9; N[o + 14] = 1e9; N[o + 11] = 0.0; N[o + 15] = 1.0; continue
		if w - u <= leaf: bb = _box(ord, lo, hi, u, w)
		else: var id := N.size() / 16; N.resize(N.size() + 16); bb = _node(key, ord, lo, hi, u, w, leaf, N, id, dep + 1); ref = float(id); cnt = 0.0
		var j := o + s * 8; N[j] = bb.position.x; N[j + 1] = bb.position.y; N[j + 2] = bb.position.z; N[j + 3] = ref; N[j + 4] = bb.end.x; N[j + 5] = bb.end.y; N[j + 6] = bb.end.z; N[j + 7] = cnt; B = bb if s == 0 else B.merge(bb)
	return B
static func _oct(n: Vector3) -> float:
	var s := absf(n.x) + absf(n.y) + absf(n.z); if s < 1e-9: return 2048.0 * 4096.0 + 2048.0
	var x := n.x / s; var y := n.y / s
	if n.z < 0.0: var q := (1.0 - absf(y)) * (1.0 if x >= 0.0 else -1.0); y = (1.0 - absf(x)) * (1.0 if y >= 0.0 else -1.0); x = q
	return floorf((x * 0.5 + 0.5) * 4095.0 + 0.5) * 4096.0 + floorf((y * 0.5 + 0.5) * 4095.0 + 0.5)
func _build(i: int) -> void:
	var M: Dictionary = _mesh[_job[i]]; var lo := PackedVector3Array(); var hi := PackedVector3Array(); var ref := PackedInt32Array(); var S: Array = M.src
	for q: Array in S: _thin(q)
	for s in S.size():
		var v: PackedVector3Array = S[s][0]; var ix: PackedInt32Array = S[s][4]; var n := ix.size() / 3 if not ix.is_empty() else v.size() / 3
		for t in n:
			var a := v[ix[t * 3]] if not ix.is_empty() else v[t * 3]; var b := v[ix[t * 3 + 1]] if not ix.is_empty() else v[t * 3 + 1]; var c := v[ix[t * 3 + 2]] if not ix.is_empty() else v[t * 3 + 2]
			if (b - a).cross(c - a).length_squared() < 1e-16: continue
			lo.append(a.min(b).min(c)); hi.append(a.max(b).max(c)); ref.append(s); ref.append(t)
	var cnt := lo.size(); if cnt == 0: M.n = 0; M.src = null; return
	var R := tree(lo, hi, LEAF); var ord: PackedInt32Array = R[0]; var T := PackedFloat32Array(); T.resize(cnt * 12); var A := PackedFloat32Array(); A.resize(cnt * 12)
	for q in cnt:
		var j := ord[q]; var s: Array = S[ref[j * 2]]; var t := ref[j * 2 + 1] * 3; var ix: PackedInt32Array = s[4]; var v: PackedVector3Array = s[0]; var i0 := t; var i1 := t + 1; var i2 := t + 2
		if not ix.is_empty(): i0 = ix[t]; i1 = ix[t + 1]; i2 = ix[t + 2]
		var a := v[i0]; var b := v[i1] - a; var c := v[i2] - a; var o := q * 12; T[o] = a.x; T[o + 1] = a.y; T[o + 2] = a.z; T[o + 3] = float(s[5]); T[o + 4] = b.x; T[o + 5] = b.y; T[o + 6] = b.z; T[o + 8] = c.x; T[o + 9] = c.y; T[o + 10] = c.z
		var hn: bool = s[1] != null and not (s[1] as PackedVector3Array).is_empty(); var hu: bool = s[2] != null and not (s[2] as PackedVector2Array).is_empty(); var hc: bool = s[3] != null and not (s[3] as PackedColorArray).is_empty(); var fn := -b.cross(c).normalized()
		for k in 3:
			var w := i0 if k == 0 else (i1 if k == 1 else i2); var z := o + k * 4; var nn: Vector3 = s[1][w] if hn else fn; if s[6] != null: nn = (s[6] as Basis) * nn if hn else fn
			if hu: var u: Vector2 = s[2][w]; A[z] = u.x; A[z + 1] = u.y
			A[z + 2] = _oct(nn)
			if hc: var cc: Color = s[3][w]; A[z + 3] = float(int(clampf(cc.r, 0, 1) * 255.0) * 65536 + int(clampf(cc.g, 0, 1) * 255.0) * 256 + int(clampf(cc.b, 0, 1) * 255.0))
			else: A[z + 3] = 16777215.0
	M.n = cnt; M.N = R[1]; M.T = T; M.A = A; M.src = null
static func _tx(a: PackedFloat32Array) -> ImageTexture:
	var h := maxi(1, ceili(a.size() / 4.0 / W)); a.resize(W * h * 4); return ImageTexture.create_from_image(Image.create_from_data(W, h, false, Image.FORMAT_RGBAF, a.to_byte_array()))

## Построить всё сразу (съёмка) или в фоне (игра)
func build(wait := true) -> void:
	if busy: return
	busy = true; gather(); var t0 := Time.get_ticks_msec()
	if G.world.args.get("rtstat", "") == "list":      # отладка: где треугольники
		var q := []; var sum := 0
		for k: String in _mesh:
			var c := 0
			for a: Array in _mesh[k].src: c += (a[4].size() if not a[4].is_empty() else a[0].size()) / 3
			sum += c; q.append([c, k, _mesh[k].get("who", "")])
		q.sort_custom(func(a, b): return a[0] > b[0]); print("лучи: всего ", sum)
		for a in q.slice(0, 45): print("  ", a)
		return
	if not _job.is_empty():
		var id := WorkerThreadPool.add_group_task(_build, _job.size(), -1, true, "лучи")
		if not wait: while not WorkerThreadPool.is_group_task_completed(id): await get_tree().process_frame
		WorkerThreadPool.wait_for_group_task_completion(id)
	_job.clear(); var t1 := Time.get_ticks_msec(); var N := PackedFloat32Array(); var T := PackedFloat32Array(); var A := PackedFloat32Array(); var top := []
	for k: String in _mesh:
		var M: Dictionary = _mesh[k]; if M.get("n", 0) == 0: continue
		var bn := N.size() / 16; var bt := T.size() / 12; M.root = bn; var q: PackedFloat32Array = M.N
		for i in q.size() / 8: var o := i * 8 + 3; q[o] += float(bt) if q[o + 4] > 0.5 else float(bn)
		N.append_array(q); T.append_array(M.T); A.append_array(M.A); M.N = null; M.T = null; M.A = null
		top.append([M.n, k])
	_ins = _ins.filter(func(e): return _mesh[e[1]].get("n", 0) > 0); var lo := PackedVector3Array(); var hi := PackedVector3Array(); var pr := {}
	for e: Array in _ins: lo.append(e[3].position); hi.append(e[3].end); pr[e[1]] = pr.get(e[1], 0) + 1
	var R := tree(lo, hi, 1); var ord: PackedInt32Array = R[0]; var I := PackedFloat32Array(); _root = N.size() / 16; var tn: PackedFloat32Array = R[1]
	for i in tn.size() / 8: var o := i * 8 + 3; if tn[o + 4] < 0.5: tn[o] += float(_root)
	N.append_array(tn)
	for j in ord: var e: Array = _ins[j]; I.append_array(_xf(e[0])); I.append_array([_mesh[e[1]].root, e[2], 0.0, 0.0])
	var ta := Texture2DArray.new(); if _img.is_empty(): var w := Image.create(4, 4, true, Image.FORMAT_RGBA8); w.fill(Color.WHITE); _img.append(w)
	ta.create_from_images(_img); var tt := T.size() / 12; _hold = [_tx(N), _tx(T), _tx(A), _tx(I), _tx(_mt.duplicate()), ta]
	var nm := ["rt_node", "rt_tri", "rt_att", "rt_ins", "rt_mat", "rt_tex"]; for i in 6: RenderingServer.global_shader_parameter_set(nm[i], _hold[i])
	var g: GroundMaps = G.world.terrain.maps; if g != null: RenderingServer.global_shader_parameter_set("rt_hgt", g.hgt); RenderingServer.global_shader_parameter_set("rt_col", g.col)
	top.sort_custom(func(a, b): return a[0] > b[0]); busy = false; on = _want; G.world.env_ctrl.env.ssr_enabled = not on; if on: push()      # экранные отражения больше не нужны: луч видит и то, чего нет в кадре
	print("лучи: треугольников ", tt, ", узлов ", N.size() / 16, ", картинок ", _img.size(), ", деревья ", t1 - t0, " мс, сборка ", Time.get_ticks_msec() - t1, " мс; крупнейшие ", top.slice(0, 6).map(func(q): return [q[0], pr.get(q[1], 0)]))
static func _xf(x: Transform3D) -> PackedFloat32Array:
	var v := x.affine_inverse(); var b := v.basis; return PackedFloat32Array([b.x.x, b.y.x, b.z.x, v.origin.x, b.x.y, b.y.y, b.z.y, v.origin.y, b.x.z, b.y.z, b.z.z, v.origin.z])

## --- Каждый кадр: положение техники, свет, лампы ---
func push() -> void:
	var D := PackedFloat32Array(); var n := 0
	for e: Array in _dyn:
		var g: Node3D = e[0]; if not is_instance_valid(g) or not g.is_visible_in_tree() or _mesh[e[1]].get("n", 0) == 0 or n >= 48: continue
		var x := g.global_transform; var b: AABB = x * (e[3] as AABB); D.append_array([b.position.x, b.position.y, b.position.z, _mesh[e[1]].root, b.end.x, b.end.y, b.end.z, e[2]]); D.append_array(_xf(x)); D.append_array([0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0]); n += 1
	D.resize(8 * 48 * 4); _dt = _put(_dt, "rt_dyn", D, 8, 48)
	var L := PackedFloat32Array(); var ln := 0; var cam := get_viewport().get_camera_3d(); var e = G.world.env_ctrl
	if e.daylight < 0.6 and cam != null:
		var q := []
		for l in (ShadowLights.me.all if ShadowLights.me != null else []):
			if not is_instance_valid(l) or not l.is_visible_in_tree() or l.light_energy < 0.01: continue
			var r: float = l.spot_range if l is SpotLight3D else l.omni_range; q.append([l.global_position.distance_to(cam.global_position) - r, l, r])
		q.sort_custom(func(a, b): return a[0] < b[0])
		for z: Array in q.slice(0, 24):
			var l: Light3D = z[1]; var p := l.global_position; var c := l.light_color.srgb_to_linear() * l.light_energy; var sp := l is SpotLight3D; var d := -l.global_basis.z; L.append_array([p.x, p.y, p.z, z[2], c.r, c.g, c.b, l.spot_attenuation if sp else l.omni_attenuation, d.x, d.y, d.z, cos(deg_to_rad(l.spot_angle)) if sp else -1.0, 0, 0, 0, 0]); ln += 1
	L.resize(4 * 24 * 4); _lt = _put(_lt, "rt_lmp", L, 4, 24)
	var wf := WeatherFront.me; var s: DirectionalLight3D = e.sun; var k := s.global_basis.z; var sc := s.light_color.srgb_to_linear() * (s.light_energy if s.visible else 0.0)
	RenderingServer.global_shader_parameter_set("rt_a", Vector4(1.0 if on else 0.0, _root, n, ln)); RenderingServer.global_shader_parameter_set("rt_sun", Vector4(k.x, k.y, k.z, clampf(SnowField.get_me().hs / 0.03, 0.0, 1.0) if SnowField.get_me() != null else 0.0))
	for q: Array in [["rt_sunc", Vector3(sc.r, sc.g, sc.b)], ["rt_up", wf.amb_u], ["rt_dn", wf.amb_d], ["rt_hz", wf.amb_h]]: RenderingServer.global_shader_parameter_set(q[0], Vector4(q[1].x, q[1].y, q[1].z, open_q if q[0] == "rt_sunc" else 0.0))
func _put(t: ImageTexture, n: String, a: PackedFloat32Array, w: int, h: int) -> ImageTexture:
	var im := Image.create_from_data(w, h, false, Image.FORMAT_RGBAF, a.to_byte_array())
	if t == null: t = ImageTexture.create_from_image(im); RenderingServer.global_shader_parameter_set(n, t)
	else: t.update(im)
	return t
func _process(_d: float) -> void: if on: push()
