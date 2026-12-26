class_name LiteMesh
extends RefCounted
## Облегчённые двойники тяжёлых сеток для снимка отражений (128 точек на грань): вершины сведены в клетки, клетка растёт с расстоянием
## до зонда — примерно одна точка снимка. Рисуются только в снимке и в его тени, в кадре остаются исходные сетки.
const FROM := 5000          # тяжелее этого, треугольников
const CELL := 0.05          # наименьшая клетка, м
const PIX := 0.0125         # доля расстояния на клетку (точка снимка — 0,0156)
static var _of := {}        # ключ сетки → [двойник, исходный]
static var _all: Array = []

static func reset() -> void:
	for q: Array in _all:
		if is_instance_valid(q[0]): q[0].layers = 0

## Переносит биты слоёв bits с тяжёлых предметов на их двойников; L — список предметов отбора
static func swap(L: Array, bits: int, o: Vector3) -> String:
	var t0 := Time.get_ticks_msec(); reset(); var job: Array = []; var use: Array = []; var n0 := 0; var n1 := 0
	for e: Array in L:
		if e[4] < FROM or not is_instance_valid(e[0]) or not e[0] is MeshInstance3D or e[0].layers & bits == 0: continue
		var g: MeshInstance3D = e[0]
		if g.skin != null or not g.mesh is ArrayMesh or (g.mesh as ArrayMesh).get_blend_shape_count() > 0 or ShotCull._moves(g): continue
		var bb: AABB = e[1]; var near: bool = bb.size.length() < 60.0; var key := "%d %s" % [g.get_instance_id(), Vector3i((o / (8.0 if near else 4.0)).round())]
		if not _of.has(key):
			_of[key] = []
			for i in g.mesh.get_surface_count():
				if (g.mesh as ArrayMesh).surface_get_primitive_type(i) == Mesh.PRIMITIVE_TRIANGLES: job.append([key, g, i, g.mesh.surface_get_arrays(i), g.global_transform.affine_inverse() * o, g.global_transform.basis.get_scale().x, null])
		use.append([key, g, e[4]])
	if not job.is_empty():
		var id := WorkerThreadPool.add_group_task(func(i: int) -> void: job[i][6] = _cut(job[i][3], job[i][4], job[i][5]), job.size(), -1, true, "двойники"); WorkerThreadPool.wait_for_group_task_completion(id)
		var by := {}
		for j: Array in job:
			if not by.has(j[0]): by[j[0]] = [j[1], ArrayMesh.new()]
			if (j[6][0][0] as PackedVector3Array).is_empty(): continue
			var am: ArrayMesh = by[j[0]][1]; var src: ArrayMesh = j[1].mesh; var f: int = src.surface_get_format(j[2]); var keep := f & Mesh.ARRAY_FLAG_COMPRESS_ATTRIBUTES      # тот же вид вершин — те же конвейеры, без новой сборки шейдеров
			for c in 4: keep |= f & (Mesh.ARRAY_FORMAT_CUSTOM_MASK << (Mesh.ARRAY_FORMAT_CUSTOM_BASE + c * Mesh.ARRAY_FORMAT_CUSTOM_BITS))
			am.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, j[6][0], [], {}, keep); am.surface_set_material(am.get_surface_count() - 1, j[1].get_active_material(j[2]))
		for k: String in by:
			var g: MeshInstance3D = by[k][0]; var s := MeshInstance3D.new(); s.name = "lite"; s.set_meta("lite", true); s.mesh = by[k][1]; s.layers = 0; s.cast_shadow = g.cast_shadow; s.custom_aabb = g.custom_aabb; s.gi_mode = g.gi_mode
			var n := 0
			for i in s.mesh.get_surface_count(): n += (s.mesh as ArrayMesh).surface_get_array_index_len(i) / 3
			for p: Dictionary in RenderingServer.instance_geometry_get_shader_parameter_list(g.get_instance()):
				var v: Variant = g.get_instance_shader_parameter(p.name)
				if v != null: s.set_instance_shader_parameter(p.name, v)
			g.add_child(s); _of[k] = [s, n]; _all.append([s, g])
	for u: Array in use:
		var q: Array = _of[u[0]]; n0 += u[2]
		if q.is_empty() or not is_instance_valid(q[0]): n1 += u[2]; continue
		var b: int = u[1].layers & bits; u[1].layers &= ~bits; q[0].layers |= b; n1 += q[1]
	return "двойники %d: %.2f → %.2f млн, %d мс" % [use.size(), n0 / 1e6, n1 / 1e6, Time.get_ticks_msec() - t0]

## Сведение вершин в клетки: треугольник, у которого две вершины попали в одну клетку, уходит; повторы — тоже
static func _cut(A: Array, o: Vector3, sc: float) -> Array:
	var V: PackedVector3Array = A[0]; var N := PackedVector3Array()
	if A[1] != null: N = A[1]
	var ix := PackedInt32Array()
	if A[Mesh.ARRAY_INDEX] != null: ix = A[Mesh.ARRAY_INDEX]
	else: ix.resize(V.size()); for i in V.size(): ix[i] = i
	var rep := PackedInt32Array(); rep.resize(V.size()); var cell := PackedInt64Array(); cell.resize(V.size()); var at := {}; var own := PackedInt32Array(); var c0 := CELL / maxf(sc, 1e-3)
	for i in V.size():
		var p := V[i]; var lev := maxi(0, int(floor(log(maxf(p.distance_to(o) * PIX / c0, 1.0)) / log(2.0)))); var c := c0 * float(1 << lev); var q := (p / c).floor(); var k: int = ((int(q.x) & 0xFFFFF) << 40) | ((int(q.y) & 0xFFFF) << 24) | ((int(q.z) & 0xFFFFF) << 4) | (lev & 15)
		cell[i] = k; var side := 0
		if not N.is_empty(): var n := N[i]; var ax := n.abs().max_axis_index(); side = ax * 2 + (1 if n[ax] > 0.0 else 0)
		var kk := Vector3i(k >> 30, k & 0x3FFFFFFF, side)
		if at.has(kk): rep[i] = at[kk]
		else: at[kk] = own.size(); rep[i] = own.size(); own.append(i)
	var out := PackedInt32Array(); var seen := {}
	for t in range(0, ix.size() - 2, 3):
		var a := ix[t]; var b := ix[t + 1]; var d := ix[t + 2]
		if cell[a] == cell[b] or cell[b] == cell[d] or cell[a] == cell[d]: continue
		var ra := rep[a]; var rb := rep[b]; var rd := rep[d]; var m := mini(ra, mini(rb, rd)); var tk := Vector3i(ra, rb, rd) if m == ra else (Vector3i(rb, rd, ra) if m == rb else Vector3i(rd, ra, rb))
		if seen.has(tk): continue
		seen[tk] = true; out.append(ra); out.append(rb); out.append(rd)
	var R: Array = []; R.resize(Mesh.ARRAY_MAX); var nv := V.size()
	for s in Mesh.ARRAY_MAX:
		if s == Mesh.ARRAY_INDEX or A[s] == null or s == Mesh.ARRAY_BONES or s == Mesh.ARRAY_WEIGHTS or A[s].size() == 0: continue
		var src: Variant = A[s]; var w: int = src.size() / nv; var dst: Variant = src.slice(0, 0); dst.resize(own.size() * w)
		for i in own.size():
			for c in w: dst[i * w + c] = src[own[i] * w + c]
		R[s] = dst
	if out.is_empty(): R[0] = PackedVector3Array()
	else: R[Mesh.ARRAY_INDEX] = out
	return [R]
