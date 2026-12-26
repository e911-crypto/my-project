class_name ShotCull
extends RefCounted
## Съёмка: в кадр и в карту теней солнца идёт только то, что на снимке действительно видно. Глухая геометрия мира один раз
## складывается в тела для лучей, из камеры (или из центра зонда отражений) бросается сетка лучей, и по её глубинам отбираются предметы:
## рамка предмета целиком позади препятствий или мельче доли точки — предмет не рисуется. Тень бросают только предметы, стоящие
## между солнцем и видимыми точками. Отбор осторожный: сомнительное остаётся в кадре.
const CAM := 1 << 25; const CAST := 1 << 26; const PRB := 1 << 27; const PCAST := 1 << 28; const LC := 1 << 29      # свои биты слоёв
const NEAR := 0.35          # запас глубины, м: рельеф и смещение вершин в шейдере
static var body: RID; static var space: RID; static var shapes: Array = []
static var L: Array = []    # [узел, рамка, исходные слои, размер отдельного предмета, треугольников]
static var stat := ""
static var N: Array = []    # лампы, зонды отражений, наклейки-проекции: [узел, исходные слои]

## Один раз на запуск мира
static func build(m) -> void:
	if not L.is_empty(): return
	var t0 := Time.get_ticks_msec(); space = PhysicsServer3D.space_create(); PhysicsServer3D.space_set_active(space, true)
	body = PhysicsServer3D.body_create(); PhysicsServer3D.body_set_mode(body, PhysicsServer3D.BODY_MODE_STATIC); PhysicsServer3D.body_set_space(body, space); PhysicsServer3D.body_set_collision_layer(body, 1)
	var job: Array = []; var cut: Array = []
	for g: GeometryInstance3D in m.find_children("*", "GeometryInstance3D", true, false):
		var me: Mesh = null; var k := 1; var one := 0.0
		if g is MeshInstance3D: me = g.mesh
		elif g is MultiMeshInstance3D and g.multimesh != null: me = g.multimesh.mesh; k = g.multimesh.visible_instance_count if g.multimesh.visible_instance_count >= 0 else g.multimesh.instance_count
		var bb: AABB = g.global_transform * _local(g); one = bb.size.length()
		if me != null and g is MultiMeshInstance3D and k > 0:
			var sc := 0.0
			for i in range(0, k, maxi(1, k / 40)): sc = maxf(sc, g.multimesh.get_instance_transform(i).basis.get_scale().abs()[g.multimesh.get_instance_transform(i).basis.get_scale().abs().max_axis_index()])
			one = minf(one, me.get_aabb().size.length() * sc * 1.3)
		var t := 0
		if me is ArrayMesh:
			for i in me.get_surface_count(): t += (me.surface_get_array_index_len(i) if me.surface_get_array_index_len(i) > 0 else me.surface_get_array_len(i)) / 3
		L.append([g, bb, g.layers, one, t * k, [], g.global_transform]); _known[g.get_instance_id()] = true
		if me is ArrayMesh and bb.size.length() > 6.0 and t * k > 30000 and not _moves(g) and g.custom_aabb.size == Vector3.ZERO:      # своя рамка — места считает шейдер, части по буферу были бы неверны      # крупное и тяжёлое — по частям: рамка целого накрывает и камеру
			if g is MultiMeshInstance3D: cut.append([L[-1], null, null, g.multimesh.buffer if g.multimesh.instance_count * _stride(g.multimesh) == g.multimesh.buffer.size() else PackedFloat32Array(), k, _stride(g.multimesh), me.get_aabb(), g.global_transform])
			else:
				for i in me.get_surface_count():
					if (me as ArrayMesh).surface_get_primitive_type(i) == Mesh.PRIMITIVE_TRIANGLES: var Q := me.surface_get_arrays(i); cut.append([L[-1], Q[0], Q[12], null, 0, 0, null, g.global_transform])
		if not g is MeshInstance3D or not me is ArrayMesh or bb.size.length() < 1.2 or g.visibility_range_begin > 0.0 or g.cast_shadow == GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY or (g as MeshInstance3D).skin != null: continue
		if not g.is_visible_in_tree() or _moves(g): continue
		for s in me.get_surface_count():
			var mt: Material = g.get_active_material(s); var sd := WorldOccluders.solid(mt); if sd == 0 or (me as ArrayMesh).surface_get_primitive_type(s) != Mesh.PRIMITIVE_TRIANGLES: continue
			var A := me.surface_get_arrays(s); job.append([A[0], A[12], g.global_transform, sd == 2]); 
	var out: Array = []; out.resize(job.size()); var id := WorkerThreadPool.add_group_task(func(i: int) -> void: out[i] = WorldOccluders.faces(job[i], 0.01), job.size(), -1, true, "заслонки"); WorkerThreadPool.wait_for_group_task_completion(id)
	var sub: Array = []; sub.resize(cut.size())
	if not cut.is_empty(): var i2 := WorkerThreadPool.add_group_task(func(i: int) -> void: sub[i] = _split(cut[i]), cut.size(), -1, true, "части"); WorkerThreadPool.wait_for_group_task_completion(i2)
	for i in cut.size(): cut[i][0][5].append_array(sub[i])
	var n := 0; var acc := PackedVector3Array()
	for i in out.size():
		acc.append_array(out[i]); out[i] = null
		if acc.size() > 600000 or i == out.size() - 1:
			if acc.is_empty(): continue
			var sh := PhysicsServer3D.concave_polygon_shape_create(); PhysicsServer3D.shape_set_data(sh, {"faces": acc, "backface_collision": false}); PhysicsServer3D.body_add_shape(body, sh); shapes.append(sh); n += acc.size() / 3; acc = PackedVector3Array()
	print("ОТСЕВ: предметов ", L.size(), ", заслонок ", job.size(), ", граней ", n, " за ", Time.get_ticks_msec() - t0, " мс")
static func _stride(mm: MultiMesh) -> int: return (12 if mm.transform_format == MultiMesh.TRANSFORM_3D else 8) + (4 if mm.use_colors else 0) + (4 if mm.use_custom_data else 0)
## Рамки частей: клетки 1/7 наибольшей стороны рамки целого
static func _split(q: Array) -> Array:
	var W: AABB = q[0][1]; var c := maxf(W.get_longest_axis_size() / 7.0, 2.5); var by := {}; var x: Transform3D = q[7]
	if q[1] == null:
		var B: PackedFloat32Array = q[3]; var st: int = q[5]; var mb: AABB = q[6]; if B.is_empty() or st < 12: return [W]
		for i in mini(q[4], B.size() / st):
			var o: int = i * st; var t := Transform3D(Vector3(B[o], B[o + 4], B[o + 8]), Vector3(B[o + 1], B[o + 5], B[o + 9]), Vector3(B[o + 2], B[o + 6], B[o + 10]), Vector3(B[o + 3], B[o + 7], B[o + 11])); var b := x * (t * mb); var k := Vector3i(((b.get_center() - W.position) / c).floor())
			by[k] = by[k].merge(b) if by.has(k) else b
	else:
		var w: PackedVector3Array = x * (q[1] as PackedVector3Array); var ix := PackedInt32Array(); if q[2] != null: ix = q[2]
		var id := not ix.is_empty(); var n := ix.size() if id else w.size(); var nv := w.size()
		for t in range(0, n - 2, 3):
			if id and maxi(ix[t], maxi(ix[t + 1], ix[t + 2])) >= nv: continue      # сетку меняют на ходу (рельеф, следы): номер за концом списка вершин ронял съёмку
			var a := w[ix[t]] if id else w[t]; var b := w[ix[t + 1]] if id else w[t + 1]; var d := w[ix[t + 2]] if id else w[t + 2]; var lo := a.min(b).min(d); var hi := a.max(b).max(d); var k := Vector3i(((a + b + d) / 3.0 - W.position) / c)
			if by.has(k): var u: Array = by[k]; u[0] = (u[0] as Vector3).min(lo); u[1] = (u[1] as Vector3).max(hi)
			else: by[k] = [lo, hi]
		for k in by: var u: Array = by[k]; by[k] = AABB(u[0], u[1] - u[0])
	return by.values()
## Видна ли хоть одна часть предмета
static func _any(e: Array, bb: AABB, I: Transform3D, eye: Vector3, tx: float, ty: float, W: int, H: int, M: Array, dn: float) -> bool:
	if e[5].size() < 2: return _seen(bb, I, tx, ty, W, H, M, dn)
	if not _seen(bb, I, tx, ty, W, H, M, dn): return false
	for b: AABB in e[5]: if _seen(b, I, tx, ty, W, H, M, (eye - eye.clamp(b.position, b.end)).length()): return true
	return false
static func _moves(g: Node) -> bool:
	return g.has_meta("dyn")
## Рамка узла в своих осях. Своя рамка (custom_aabb) главнее рамки сетки: подробный рельеф вокруг камеры — плоская сетка, высоту ей даёт шейдер;
## по рамке сетки он считался лежащим на нуле и на дне карьера не рисовался (под ним показывалась вода зумпфа)
static func _local(g: GeometryInstance3D) -> AABB: return g.custom_aabb if g.custom_aabb.has_volume() else ((g as GPUParticles3D).visibility_aabb if g is GPUParticles3D else g.get_aabb())      # у частиц get_aabb() пустой: пыль и искры пропадали из снимков
## Перед каждым отбором: предмет сдвинулся с места, где его рамку записали (участки камней и травы и подробный рельеф ходят за камерой, техника ездит) —
## рамка берётся заново, части по старому месту отбрасываются; новые предметы мира добавляются в список.
## 25.12.2026: без этого второй и следующие кадры сервера отбирались по рамкам первого — подробный рельеф не рисовался, а тень от него была («чёрная полоса»)
static var _known := {}
static func _refresh(m) -> void:
	var mv := 0; var add := 0
	for e: Array in L:
		if not is_instance_valid(e[0]): continue
		var g: GeometryInstance3D = e[0]; var x := g.global_transform
		if x != e[6]: e[6] = x; e[1] = x * _local(g); (e[5] as Array).clear(); mv += 1
	for g: GeometryInstance3D in m.find_children("*", "GeometryInstance3D", true, false):
		if _known.has(g.get_instance_id()) or g.has_meta("lite"): continue
		_known[g.get_instance_id()] = true; L.append([g, g.global_transform * _local(g), g.layers, (g.global_transform * _local(g)).size.length(), 0, [], g.global_transform]); add += 1
	if mv + add > 0: print("ОТСЕВ: сдвинулось ", mv, ", новых ", add)
## Сетка глубин из точки: угол 2·atan(tx) × 2·atan(ty). Возвращает [глубины, точки попаданий]
static func _depth(X: Transform3D, tx: float, ty: float, W: int, H: int, far: float) -> Array:
	var ds := PhysicsServer3D.space_get_direct_state(space); var D := PackedFloat32Array(); D.resize(W * H); var P := PackedVector3Array(); var f := -X.basis.z
	var q := PhysicsRayQueryParameters3D.new(); q.collision_mask = 1; q.hit_back_faces = false; q.from = X.origin
	for y in H:
		for x in W:
			q.to = X.origin + X.basis * Vector3(((x + 0.5) / W * 2.0 - 1.0) * tx, (1.0 - (y + 0.5) / H * 2.0) * ty, -1.0) * far; var r := ds.intersect_ray(q)
			if r.is_empty(): D[y * W + x] = far
			else: var p: Vector3 = r.position; D[y * W + x] = (p - X.origin).dot(f); P.append(p)
	return [D, P]
static var _far0 := 0.0; static var _fit := 0.0
## Лампы, зонды, наклейки: слой bit получают видимые исходной маске; лампа — только если освещает хоть одну видимую точку
static func _others(m, mask: int, bit: int, cells: Dictionary) -> Array:
	var n := 0; var all := 0; var ks := cells.keys()
	for v: VisualInstance3D in m.find_children("*", "VisualInstance3D", true, false):
		if v is GeometryInstance3D: continue
		var ok := (v.layers & 0xFFFFF) & mask != 0
		if v is OmniLight3D or v is SpotLight3D:
			if not v.is_visible_in_tree() or v.light_energy <= 0.0: continue
			all += 1; var rr: float = v.omni_range if v is OmniLight3D else v.spot_range; var p := v.global_position; var hit := false
			if ok: for k: Vector3i in ks: if (Vector3(k) * 2.0 + Vector3.ONE - p).length() < rr + 1.74: hit = true; break
			ok = ok and hit; n += int(ok)
		v.layers = v.layers | bit if ok else v.layers & ~bit
	return [n, all]
static func _box(e: Array) -> AABB:
	var g: GeometryInstance3D = e[0]; return g.global_transform * _local(g) if _moves(g) or g is GPUParticles3D or g is Label3D else e[1]
## Предмет слишком подробен для снимка отражений: граней в разы больше, чем точек, которые он там займёт
static func _fat(e: Array, dn: float, foc: float) -> bool:
	if e[0] is MultiMeshInstance3D and e[3] < 0.8: return true      # листья, мусор, трава: на снимке 128 точек их не видно, а граней — миллионы
	var s: float = e[3] / maxf(dn, 0.1) * foc
	return dn > 3.0 and e[4] > 3000 + s * s * (30.0 if e[2] & (RoomSet.LAYER | RoomSet.SMALL) != 0 else 3.0)
static func _far(g: GeometryInstance3D, bb: AABB, dn: float) -> bool: return g.visibility_range_end > 0.0 and dn > g.visibility_range_end + bb.size.length() + g.visibility_range_end_margin

## Отбор для вида камеры. px — точек по ширине снимка
static var mask := 0      # слои камеры для отбора: сама камера в это время слепа, иначе за два такта физики движок рисует весь мир без отбора (111 с на кадр городка)
static func aim(m, cam: Camera3D, px := 2560.0) -> void:
	build(m); await m.get_tree().physics_frame; await m.get_tree().physics_frame; _refresh(m)
	var t0 := Time.get_ticks_msec(); var X := cam.global_transform; var ty := tan(deg_to_rad(cam.fov) * 0.5); var tx := ty * 16.0 / 9.0; const W := 512; const H := 288
	var R := _depth(X, tx, ty, W, H, cam.far); var t1 := Time.get_ticks_msec(); var M := _pyr(R[0], W, H); var foc := px * 0.5 / tx; var see := 0; var tri := 0; var all := 0; var I := X.affine_inverse(); var cm := (mask if mask != 0 else cam.cull_mask) & ~(CAM | CAST | PRB | PCAST | LC); var vis := {}
	var cells := {}; var deep := 1.0; var fw := -X.basis.z      # клетки 2 м с видимыми точками: по ним отбираются лампы
	for p: Vector3 in R[1]: cells[Vector3i((p * 0.5).floor())] = true; deep = maxf(deep, (p - X.origin).dot(fw))
	for e: Array in L:
		if not is_instance_valid(e[0]): continue
		var g: GeometryInstance3D = e[0]; if e[2] & cm == 0 or not g.is_visible_in_tree(): g.layers &= ~(CAM | CAST | LC); continue
		g.layers = g.layers & ~(CAM | CAST) | LC      # LC — для теней ламп: всё, что видит камера вообще
		var bb := _box(e); var dn := (X.origin - X.origin.clamp(bb.position, bb.end)).length(); if _far(g, bb, dn): continue
		all += e[4]; if dn > 1.0 and e[3] / dn * foc < 0.6: continue
		if not _any(e, bb, I, X.origin, tx, ty, W, H, M, dn): continue
		g.layers |= CAM; see += 1; tri += e[4]; vis[g] = true
	if m.args.has("weight"): _top(vis)
	for g: GeometryInstance3D in vis:      # видимое, мимо которого прошли лучи (листва, стекло, мелочь)
		var bb: AABB = g.global_transform * _local(g); if bb.size.length() > 40.0: continue
		cells[Vector3i((bb.get_center() * 0.5).floor())] = true
		for i in 8: deep = maxf(deep, (bb.get_endpoint(i) - X.origin).dot(fw))
	var lit := _others(m, cm, CAM, cells); var sun: DirectionalLight3D = m.env_ctrl.sun; _far0 = sun.directional_shadow_max_distance; _fit = minf(_far0, deep * 1.02 + 1.0)
	sun.directional_shadow_max_distance = _fit; var t2 := Time.get_ticks_msec(); var cn := _casters(m, R[1], vis, foc, X.origin, CAST); sun.directional_shadow_max_distance = _far0
	stat = "в кадре %d предметов, %.1f млн граней из %.1f; тень бросают %d, %.1f млн; лучи %d мс, отбор %d, тени %d мс" % [see, tri / 1e6, all / 1e6, cn[0], cn[1] / 1e6, t1 - t0, t2 - t1, Time.get_ticks_msec() - t2]; print("ОТСЕВ: ", stat, "; ламп %d из %d, тень солнца до %.0f м" % [lit[0], lit[1], _fit])

## Отбор для снимка отражений: шесть граней куба из точки съёмки. cull — какие слои зонд видит сам
static func aim_probe(m, rp: ReflectionProbe, cull: int) -> void:
	build(m); await m.get_tree().physics_frame; await m.get_tree().physics_frame; _refresh(m)
	var o := rp.global_transform * rp.origin_offset; var P := PackedVector3Array(); var vis := {}; var foc := 128.0; const W := 112; var t0 := Time.get_ticks_msec(); var tri := 0; cull &= ~(CAM | CAST | PRB | PCAST | LC)
	for e: Array in L: if is_instance_valid(e[0]): e[0].layers = e[0].layers & ~(PRB | PCAST) | (LC if e[2] & cull != 0 else 0)
	for d: Vector3 in [Vector3.RIGHT, Vector3.LEFT, Vector3.UP, Vector3.DOWN, Vector3.FORWARD, Vector3.BACK]:
		var X := Transform3D(Basis.looking_at(d, Vector3.UP if absf(d.y) < 0.5 else Vector3.BACK), o); var R := _depth(X, 1.0, 1.0, W, W, 700.0); var M := _pyr(R[0], W, W); P.append_array(R[1]); var I := X.affine_inverse()
		for e: Array in L:
			if not is_instance_valid(e[0]) or vis.has(e[0]): continue
			var g: GeometryInstance3D = e[0]; if e[2] & cull == 0 or not g.is_visible_in_tree(): continue
			var bb := _box(e); var dn := (o - o.clamp(bb.position, bb.end)).length(); if _far(g, bb, dn) or (dn > 1.0 and e[3] / dn * foc < 0.6) or _fat(e, dn, foc) or not _any(e, bb, I, o, 1.0, 1.0, W, W, M, dn): continue      # тяжёлое вдали в снимке 128 точек не различить
			vis[g] = true; g.layers |= PRB; tri += e[4]
	var cells := {}; for p: Vector3 in P: cells[Vector3i((p * 0.5).floor())] = true
	_others(m, cull, PRB, cells); var cn := _casters(m, P, vis, foc, o, PCAST); var lt := LiteMesh.swap(L, PRB | PCAST, o); print("ОТСЕВ зонда: предметов ", vis.size(), ", ", snappedf(tri / 1e6, 0.1), " млн граней; тень ", cn, "; ", lt, "; всего ", Time.get_ticks_msec() - t0, " мс")
## Пирамида наибольших глубин: ступень 0 — с запасом в одну клетку вокруг
static func _pyr(D: PackedFloat32Array, W: int, H: int) -> Array:
	var A := PackedFloat32Array(); A.resize(W * H)
	for y in H:
		for x in W:
			var b := 0.0
			for j in range(maxi(y - 1, 0), mini(y + 2, H)):
				for i in range(maxi(x - 1, 0), mini(x + 2, W)): b = maxf(b, D[j * W + i])
			A[y * W + x] = b
	var M := [[A, W, H]]
	while W > 2 and H > 2:
		var w := (W + 1) / 2; var h := (H + 1) / 2; var B := PackedFloat32Array(); B.resize(w * h); var S: PackedFloat32Array = M[-1][0]
		for y in h:
			for x in w:
				var x1 := mini(x * 2 + 1, W - 1); var y1 := mini(y * 2 + 1, H - 1); B[y * w + x] = maxf(maxf(S[y * 2 * W + x * 2], S[y * 2 * W + x1]), maxf(S[y1 * W + x * 2], S[y1 * W + x1]))
		M.append([B, w, h]); W = w; H = h
	return M
static func _seen(bb: AABB, I: Transform3D, tx: float, ty: float, W: int, H: int, M: Array, dn: float) -> bool:
	if dn < 0.8: return true
	var x0 := INF; var x1 := -INF; var y0 := INF; var y1 := -INF; var zn := INF; var zf := -INF
	for i in 8:
		var p := I * bb.get_endpoint(i); var z := -p.z; zn = minf(zn, z); zf = maxf(zf, z)
		if z < 0.05: x0 = -INF if zn < 0.05 else x0; continue
		var u := p.x / (z * tx); var v := p.y / (z * ty); x0 = minf(x0, u); x1 = maxf(x1, u); y0 = minf(y0, v); y1 = maxf(y1, v)
	if zf < 0.0: return false
	if zn < 0.05:      # рамка пересекает плоскость камеры: проверка по плоскостям пирамиды, без глубины
		for pl: Vector3 in [Vector3(1, 0, -tx), Vector3(-1, 0, -tx), Vector3(0, 1, -ty), Vector3(0, -1, -ty)]:
			var out := true
			for i in 8: var p := I * bb.get_endpoint(i); if p.x * pl.x + p.y * pl.y + p.z * -pl.z * 1.0 <= 0.0: out = false; break
			if out: return false
		return true
	if x0 > 1.0 or x1 < -1.0 or y0 > 1.0 or y1 < -1.0: return false
	var a := clampi(int((x0 * 0.5 + 0.5) * W), 0, W - 1); var b := clampi(int((x1 * 0.5 + 0.5) * W), 0, W - 1); var c := clampi(int((0.5 - y1 * 0.5) * H), 0, H - 1); var d := clampi(int((0.5 - y0 * 0.5) * H), 0, H - 1)
	var l := 0
	while l < M.size() - 1 and ((b >> l) - (a >> l) > 7 or (d >> l) - (c >> l) > 7): l += 1
	var S: PackedFloat32Array = M[l][0]; var w: int = M[l][1]; var h: int = M[l][2]
	for y in range(mini(c >> l, h - 1), mini(d >> l, h - 1) + 1):
		for x in range(mini(a >> l, w - 1), mini(b >> l, w - 1) + 1): if S[y * w + x] + NEAR + zn * 0.004 >= zn: return true
	return false

## Кто бросает тень на видимые точки: в осях солнца точки ложатся в клетки, предмет нужен, если его рамка накрывает клетку с точкой позади него
static func _casters(m, P: PackedVector3Array, vis: Dictionary, foc: float, eye: Vector3, bit: int) -> Array:
	var s: DirectionalLight3D = m.env_ctrl.sun; var B := s.global_basis.orthonormalized(); var bi := B.inverse(); var far := s.directional_shadow_max_distance; var G := {}; const C := 1.5; const K := 12.0
	var F := {}      # крупные клетки для больших предметов
	var pts := PackedVector3Array(P); for g: GeometryInstance3D in vis: var bb: AABB = g.global_transform * _local(g); if bb.size.length() < 40.0: pts.append(bb.get_center())      # мелкое видимое, мимо которого прошли лучи
	for p in pts:
		if p.distance_to(eye) > far: continue
		var q := bi * p; var k := Vector2i(floori(q.x / C), floori(q.y / C)); if not G.has(k) or G[k] > q.z: G[k] = q.z
		var r := Vector2i(floori(q.x / K), floori(q.y / K)); if not F.has(r) or F[r] > q.z: F[r] = q.z
	var n := 0; var t := 0
	for e: Array in L:
		if not is_instance_valid(e[0]): continue
		var g: GeometryInstance3D = e[0]; if g.cast_shadow == GeometryInstance3D.SHADOW_CASTING_SETTING_OFF or not g.is_visible_in_tree() or g is GPUParticles3D: continue
		var bb := _box(e); var dn := (eye - eye.clamp(bb.position, bb.end)).length(); if dn > far * 1.6 or (g.visibility_range_end > 0.0 and dn > g.visibility_range_end + bb.size.length()): continue
		if not vis.has(g) and ((dn > 4.0 and e[3] / dn * foc < 1.2) or (bit == PCAST and (_fat(e, dn, foc) or e[2] & (RoomSet.LAYER | RoomSet.SMALL) != 0))): continue      # тень тоньше точки
		var ok := false
		for b: AABB in (e[5] if e[5].size() > 1 else [bb]):
			var lo := Vector3.INF; var hi := -Vector3.INF
			for i in 8: var q := bi * b.get_endpoint(i); lo = lo.min(q); hi = hi.max(q)
			var big := maxf(hi.x - lo.x, hi.y - lo.y) > 60.0; var S := K if big else C; var T: Dictionary = F if big else G
			for y in range(floori(lo.y / S) - 1, floori(hi.y / S) + 2):
				for x in range(floori(lo.x / S) - 1, floori(hi.x / S) + 2):
					var z = T.get(Vector2i(x, y)); if z != null and z <= hi.z + 0.2: ok = true; break
				if ok: break
			if ok: break
		if ok: g.layers |= bit; n += 1; t += e[4]
	return [n, t]
## Включить отбор для кадра и вернуть всё как было
static func on(m, cam: Camera3D) -> void:
	cam.set_meta("cm0", cam.cull_mask); cam.cull_mask = CAM; m.env_ctrl.sun.shadow_caster_mask = CAST
	if _fit > 0.0: m.env_ctrl.sun.directional_shadow_max_distance = _fit      # тень солнца — до самой дальней видимой точки: подробнее и легче
static func off(m, cam: Camera3D) -> void:
	if cam.has_meta("cm0"): cam.cull_mask = cam.get_meta("cm0"); cam.remove_meta("cm0")
	m.env_ctrl.sun.shadow_caster_mask = 0xFFFFFFFF; if _far0 > 0.0: m.env_ctrl.sun.directional_shadow_max_distance = _far0
static func _top(vis: Dictionary) -> void:
	var q := L.filter(func(e): return is_instance_valid(e[0]) and vis.has(e[0])); q.sort_custom(func(a, b): return a[4] > b[4])
	for e: Array in q.slice(0, 12): print("  тяжёлое ", e[4], " ", str((e[0] as Node).get_path()).right(70), " рамка ", (e[1] as AABB).size.snappedf(0.1), " частей ", e[5].size())
