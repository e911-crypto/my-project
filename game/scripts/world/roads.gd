class_name Roads
extends Node3D
## Дорожная сеть: граф узлов и рёбер, поиск маршрута (A*), полосы (правостороннее движение),
## блокировка перекрёстков, состояние покрытия по участкам (просыпи, колейность, грязь, снег).

var nodes := {}      # id -> {pos: Vector3, lock: Object, degree: int}
var edges: Array = []
var adj := {}        # id -> [{to, e, rev}]
var road_mat: StandardMaterial3D
var main_mat: StandardMaterial3D

func _init() -> void:
	for id in Layout.nodes():
		nodes[id] = {"id": id, "pos": Layout.nodes()[id], "lock": null, "degree": 0}
		adj[id] = []
	for E in Layout.edges():
		var A: Vector3 = nodes[E[0]].pos; var B: Vector3 = nodes[E[1]].pos
		var pts: Array = [A]
		for p in E[4]: pts.append(p)
		pts.append(B)
		# убираем дубли у концов
		var cl: Array = [pts[0]]
		for i in range(1, pts.size()):
			var p: Vector3 = pts[i]; var q: Vector3 = cl.back()
			if Vector2(p.x - q.x, p.z - q.z).length() > 1.5: cl.append(p)
			elif i == pts.size() - 1: cl[cl.size() - 1] = p
		# подразбиение (для рельефа и учёта состояния покрытия)
		var dense: Array = [cl[0]]
		for i in range(1, cl.size()):
			var p: Vector3 = cl[i - 1]; var q: Vector3 = cl[i]
			var L := Vector2(q.x - p.x, q.z - p.z).length(); var k := maxi(1, int(ceil(L / 10.0)))
			for s in range(1, k + 1): dense.append(p.lerp(q, float(s) / k))
		var length := 0.0
		for i in range(1, dense.size()): length += Vector2(dense[i].x - dense[i - 1].x, dense[i].z - dense[i - 1].z).length()
		var cond := PackedFloat32Array(); cond.resize(dense.size()); cond.fill(1.0)
		var e := {"id": edges.size(), "a": E[0], "b": E[1], "w": E[2], "type": E[3], "pts": dense, "len": length, "cond": cond, "blocked": false}
		edges.append(e)
		adj[E[0]].append({"to": E[1], "e": e, "rev": false})
		adj[E[1]].append({"to": E[0], "e": e, "rev": true})
	for id in nodes: nodes[id].degree = adj[id].size()

func lane_offset(e: Dictionary) -> float:
	return e.w * 0.24

func find_path(from: String, to: String) -> Array:
	if from == to: return [from]
	var open := {from: true}; var g := {from: 0.0}; var f := {from: 0.0}; var came := {}
	var tp: Vector3 = nodes[to].pos
	while open.size() > 0:
		var cur := ""; var best := INF
		for id in open:
			if f[id] < best: best = f[id]; cur = id
		if cur == to:
			var path := [cur]
			while came.has(cur): cur = came[cur]; path.push_front(cur)
			return path
		open.erase(cur)
		for r in adj[cur]:
			var cost: float = g[cur] + r.e.len * (50.0 if r.e.blocked else 1.0)
			if not g.has(r.to) or cost < g[r.to]:
				g[r.to] = cost; came[r.to] = cur; open[r.to] = true
				f[r.to] = cost + nodes[r.to].pos.distance_to(tp)
	return []

func edge_between(a: String, b: String) -> Dictionary:
	for r in adj[a]:
		if r.to == b: return r
	return {}

func nearest_node(p: Vector3) -> String:
	var best := ""; var bd := INF
	for id in nodes:
		var d := Vector2(nodes[id].pos.x - p.x, nodes[id].pos.z - p.z).length()
		if d < bd: bd = d; best = id
	return best

## Точки маршрута со смещением в правую полосу; точка помечается узлом, если это его конец.
func build_route(path: Array) -> Array:
	var out := []
	for k in path.size() - 1:
		var r := edge_between(path[k], path[k + 1])
		if r.is_empty(): continue
		var pts: Array = r.e.pts.duplicate()
		if r.rev: pts.reverse()
		var off := lane_offset(r.e)
		for i in pts.size():
			if k > 0 and i == 0: continue
			var p: Vector3 = pts[i]; var q: Vector3 = pts[mini(i + 1, pts.size() - 1)]; var o: Vector3 = pts[maxi(i - 1, 0)]
			var d := Vector2(q.x - o.x, q.z - o.z).normalized()
			var seg: int = (r.e.pts.size() - 1 - i) if r.rev else i
			var node_id := ""
			if i == pts.size() - 1: node_id = path[k + 1]
			elif i == 0: node_id = path[k]
			out.append({"p": Vector3(p.x - d.y * off, p.y, p.z + d.x * off), "edge": r.e, "seg": seg, "node": node_id})
	return out

## Врезка дорог в рельеф (прямые циклы — быстро)
func stamp_terrain(T) -> void:
	# работаем с локальными массивами (без копирования на каждую запись), потом возвращаем
	_H = T.h; _Z = T.zone
	for e in edges:
		var pts: Array = e.pts
		for i in range(1, pts.size()):
			var p: Vector3 = pts[i - 1]; var q: Vector3 = pts[i]
			var L := Vector2(q.x - p.x, q.z - p.z).length(); var steps := int(ceil(L / 2.0))
			for s in steps + 1:
				var t := float(s) / steps
				var x := lerpf(p.x, q.x, t); var z := lerpf(p.z, q.z, t)
				_disc(T, x, z, e.w / 2.0 + 2.0, lerpf(p.y, q.y, t), 10.0)
	for id in nodes:
		var np: Vector3 = nodes[id].pos
		_disc(T, np.x, np.z, 16.0, np.y, 8.0)
	T.h = _H; T.zone = _Z
	_H = PackedFloat32Array(); _Z = PackedByteArray()

var _H := PackedFloat32Array()
var _Z := PackedByteArray()

func _disc(T, cx: float, cz: float, rad: float, y: float, blend: float) -> void:
	var R := rad + blend; var r: float = T.RES; var n: int = T.n
	var i0 := maxi(0, int(floor((cx - R - Layout.WORLD_MIN) / r))); var i1 := mini(n - 1, int(ceil((cx + R - Layout.WORLD_MIN) / r)))
	var j0 := maxi(0, int(floor((cz - R - Layout.WORLD_MIN) / r))); var j1 := mini(n - 1, int(ceil((cz + R - Layout.WORLD_MIN) / r)))
	for j in range(j0, j1 + 1):
		var z := Layout.WORLD_MIN + j * r
		for i in range(i0, i1 + 1):
			var x := Layout.WORLD_MIN + i * r
			var d := sqrt((x - cx) * (x - cx) + (z - cz) * (z - cz))
			if d > R: continue
			var k := j * n + i
			if d <= rad:
				_H[k] = y
				if _Z[k] != 1: _Z[k] = 3
			else:
				var t := 1.0 - (d - rad) / blend; var w := t * t * (3.0 - 2.0 * t)
				_H[k] = lerpf(_H[k], y, w)

## Ленты дорожного покрытия с UV вдоль оси (колея, протектор)
func build_visual(T) -> void:
	var tex := _road_texture()
	road_mat = StandardMaterial3D.new(); road_mat.albedo_texture = tex; road_mat.albedo_color = Color(0.78, 0.72, 0.64); road_mat.roughness = 0.95
	road_mat.vertex_color_use_as_albedo = true
	main_mat = StandardMaterial3D.new(); main_mat.albedo_texture = tex; main_mat.albedo_color = Color(0.45, 0.45, 0.47); main_mat.roughness = 0.85
	main_mat.vertex_color_use_as_albedo = true
	for e in edges:
		var st := SurfaceTool.new(); st.begin(Mesh.PRIMITIVE_TRIANGLES)
		var pts: Array = e.pts; var hw: float = e.w / 2.0; var acc := 0.0
		var vv := []
		for i in pts.size():
			var p: Vector3 = pts[i]; var q: Vector3 = pts[mini(i + 1, pts.size() - 1)]; var o: Vector3 = pts[maxi(i - 1, 0)]
			var d := Vector2(q.x - o.x, q.z - o.z).normalized()
			if i > 0: acc += Vector2(p.x - pts[i - 1].x, p.z - pts[i - 1].z).length()
			for sd in [-1.0, 1.0]:
				var x: float = p.x - d.y * hw * sd; var z: float = p.z + d.x * hw * sd
				vv.append([Vector3(x, T.height_at(x, z) + 0.12, z), Vector2((sd + 1.0) / 2.0, acc / e.w)])
		for i in range(1, pts.size()):
			var a := (i - 1) * 2
			for t in [a, a + 2, a + 1, a + 1, a + 2, a + 3]:
				st.set_color(Color(1, 1, 1)); st.set_uv(vv[t][1]); st.set_normal(Vector3.UP); st.add_vertex(vv[t][0])
		var mi := MeshInstance3D.new(); mi.mesh = st.commit()
		mi.material_override = main_mat if e.type in ["main", "yard"] else road_mat
		mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		add_child(mi); e.mesh = mi
		if e.type == "haul": _berms(e, T)

## Предохранительный вал вдоль бровки в карьере (MultiMesh — одна отрисовка)
func _berms(e: Dictionary, T) -> void:
	var xf := []
	var pts: Array = e.pts
	for i in range(1, pts.size()):
		var p: Vector3 = pts[i - 1]; var q: Vector3 = pts[i]
		var L := Vector2(q.x - p.x, q.z - p.z).length(); var d := Vector2(q.x - p.x, q.z - p.z) / L
		var s := 0.0
		while s < L:
			var c := p.lerp(q, s / L)
			for sd in [-1.0, 1.0]:
				var x: float = c.x - d.y * (e.w / 2.0 + 1.4) * sd; var z: float = c.z + d.x * (e.w / 2.0 + 1.4) * sd
				if T.zone_at(x, z) == 1 and T.height_at(x, z) < c.y + 1.0:
					xf.append(Transform3D(Basis(Vector3.UP, randf() * TAU).scaled(Vector3(1.0, 0.8 + randf() * 0.5, 1.0)), Vector3(x, T.height_at(x, z) + 0.3, z)))
			s += 3.2
	if xf.is_empty(): return
	var mm := MultiMesh.new(); mm.transform_format = MultiMesh.TRANSFORM_3D
	var cm := CylinderMesh.new(); cm.top_radius = 0.5; cm.bottom_radius = 1.6; cm.height = 1.4; cm.radial_segments = 6; cm.rings = 1
	var m := StandardMaterial3D.new(); m.albedo_color = Color(0.55, 0.45, 0.36); m.roughness = 1.0
	cm.material = m; mm.mesh = cm; mm.instance_count = xf.size()
	for i in xf.size(): mm.set_instance_transform(i, xf[i])
	var mmi := MultiMeshInstance3D.new(); mmi.multimesh = mm; add_child(mmi)

func _road_texture() -> Texture2D:
	var S := 256
	var img := Image.create(S, S, false, Image.FORMAT_RGB8)
	var nz := FastNoiseLite.new(); nz.frequency = 0.05; nz.fractal_octaves = 4
	var pb := FastNoiseLite.new(); pb.noise_type = FastNoiseLite.TYPE_CELLULAR; pb.cellular_return_type = FastNoiseLite.RETURN_CELL_VALUE; pb.frequency = 0.12
	for y in S:
		for x in S:
			var u := float(x) / S
			var rut := exp(-pow((u - 0.3) / 0.06, 2.0)) + exp(-pow((u - 0.7) / 0.06, 2.0))
			var tread := (0.06 if sin(float(y) / S * TAU * 40.0) > 0.6 else 0.0) * rut
			var edge := minf(1.0, minf(u, 1.0 - u) * 8.0)
			var v := 0.6 + nz.get_noise_2d(x, y) * 0.18 + pb.get_noise_2d(x, y) * 0.08 - rut * 0.13 - tread
			v *= 0.78 + 0.22 * edge
			img.set_pixel(x, y, Color(v, v * 0.97, v * 0.92))
	img.generate_mipmaps()
	return ImageTexture.create_from_image(img)

## окраска сегментов по состоянию покрытия
func update_condition_colors(e: Dictionary) -> void:
	pass

# --- перекрёстки: в зоне узла одновременно может находиться только одна машина ---
func try_lock(node_id: String, v: Object) -> bool:
	var n: Dictionary = nodes.get(node_id, {})
	if n.is_empty() or n.degree < 3: return true
	if n.lock == null or n.lock == v or not is_instance_valid(n.lock):
		n.lock = v
		return true
	return false

func release(node_id: String, v: Object) -> void:
	var n: Dictionary = nodes.get(node_id, {})
	if not n.is_empty() and n.lock == v: n.lock = null
