class_name Roads
extends Node3D
## Дорожная сеть: граф узлов и рёбер, поиск маршрута (A*), полосы (правостороннее движение),
## блокировка перекрёстков, состояние покрытия по участкам (просыпи, колейность, грязь, снег).

var nodes := {}      # id -> {pos: Vector3, lock: Object, degree: int}
var edges: Array = []
var adj := {}        # id -> [{to, e, rev}]
var trims := {}      # отступ лент от узлов, м: «id ребра» + «a»/«b»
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
		# подразбиение (для рельефа и учёта состояния покрытия); ось с промежуточными точками сглаживается сплайном
		var dense: Array = [cl[0]]
		var smooth: bool = cl.size() >= 3 and cl.size() <= 8
		for i in range(1, cl.size()):
			var p: Vector3 = cl[i - 1]; var q: Vector3 = cl[i]
			var L := Vector2(q.x - p.x, q.z - p.z).length(); var k := maxi(1, int(ceil(L / (5.0 if smooth else 10.0))))
			var p0: Vector3 = cl[maxi(i - 2, 0)] if i >= 2 else p + (p - q)
			var q1: Vector3 = cl[mini(i + 1, cl.size() - 1)] if i + 1 < cl.size() else q + (q - p)
			for s in range(1, k + 1):
				var t := float(s) / k
				if smooth:
					var c: Vector3 = 0.5 * ((2.0 * p) + (q - p0) * t + (2.0 * p0 - 5.0 * p + 4.0 * q - q1) * t * t + (3.0 * p - p0 - 3.0 * q + q1) * t * t * t)
					c.y = lerpf(p.y, q.y, t)
					dense.append(c)
				else: dense.append(p.lerp(q, t))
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

## Направление движения по ребру u→v у начала (depart) или у конца (arrive), по точкам дальше 6 м
func _edir(e: Dictionary, u: String, arrive: bool) -> Vector2:
	var pts: Array = e.pts
	var seq: Array = pts if e.a == u else pts.duplicate()
	if e.a != u: seq.reverse()
	if seq.size() < 2: return Vector2.ZERO
	if arrive:
		var p1: Vector3 = seq[seq.size() - 1]
		for i in range(seq.size() - 2, -1, -1):
			var p0: Vector3 = seq[i]
			if Vector2(p1.x - p0.x, p1.z - p0.z).length() > 6.0: return Vector2(p1.x - p0.x, p1.z - p0.z).normalized()
		return Vector2(p1.x - seq[0].x, p1.z - seq[0].z).normalized()
	var q0: Vector3 = seq[0]
	for i in range(1, seq.size()):
		var q1: Vector3 = seq[i]
		if Vector2(q1.x - q0.x, q1.z - q0.z).length() > 6.0: return Vector2(q1.x - q0.x, q1.z - q0.z).normalized()
	return Vector2(seq[seq.size() - 1].x - q0.x, seq[seq.size() - 1].z - q0.z).normalized()

## A* по состояниям (узел, ребро въезда): развороты круче ~110° на развилках запрещены —
## карьерный самосвал (радиус поворота ≈10 м) не может развернуться на стыке съездов
## узлы на просторных площадках, где карьерный самосвал может развернуться
const TURN_OK := ["PIT_BOT", "FLOOR", "EX1_Q", "B36_E", "PARK", "RMB_YARD", "RMB_W", "RMB_E", "CAMP", "DUMP_IN", "DUMP_1", "DUMP_2", "DUMP_3", "DUMP_4", "DT_1", "DT_2", "DT_3", "DT_4", "ROM", "FUEL", "DISP", "LF", "OUT", "J_M", "J_PK", "J_F"]
var strict_only := false
var dbg := false
func find_path(from: String, to: String) -> Array:
	if from == to: return [from]
	var s0 := from + "|"
	var open := {s0: true}; var g := {s0: 0.0}; var f := {s0: 0.0}; var came := {}; var st_node := {s0: from}; var st_in := {s0: {}}; var st_from := {s0: ""}
	var tp: Vector3 = nodes[to].pos
	while open.size() > 0:
		var cur := ""; var best := INF
		for id in open:
			if f[id] < best: best = f[id]; cur = id
		var cn: String = st_node[cur]
		if cn == to:
			var path := [cn]
			while came.has(cur): cur = came[cur]; path.push_front(st_node[cur])
			return path
		open.erase(cur)
		var ein: Dictionary = st_in[cur]
		var arr := Vector2.ZERO
		if not ein.is_empty(): arr = _edir(ein, st_from[cur], true)
		for r in adj[cn]:
			if not ein.is_empty() and r.e.id == ein.id: continue
			if arr != Vector2.ZERO and not (cn in TURN_OK) and arr.dot(_edir(r.e, cn, false)) < -0.34:
				if dbg: print("  forbid ", st_from[cur], "->", cn, "->", r.to)
				continue   # разворот > 110°
			if dbg: print("  expand ", st_from[cur], "->", cn, "->", r.to)
			var key: String = r.to + "|" + str(r.e.id)
			var cost: float = g[cur] + r.e.len * (50.0 if r.e.blocked else 1.0)
			if not g.has(key) or cost < g[key]:
				g[key] = cost; came[key] = cur; open[key] = true; st_node[key] = r.to; st_in[key] = r.e; st_from[key] = cn
				f[key] = cost + nodes[r.to].pos.distance_to(tp)
	if strict_only: return []
	return _find_path_plain(from, to)   # нет пути без разворотов — обычный поиск

func _find_path_plain(from: String, to: String) -> Array:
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
	# порядок: горизонтальные дороги → площадки развилок → спуски (спуск не перерезается площадками)
	var flat := []; var slope := []
	for e in edges:
		var pts: Array = e.pts
		var dy: float = absf(pts[pts.size() - 1].y - pts[0].y)
		for q in pts: dy = maxf(dy, absf(q.y - pts[0].y))
		(slope if dy > 1.0 else flat).append(e)
	for e in flat: _stamp_edge(T, e)
	for id in nodes:
		var np: Vector3 = nodes[id].pos
		var on_slope := false
		for r in adj[id]:
			if r.e in slope: on_slope = true
		if not on_slope: _disc(T, np.x, np.z, 16.0, np.y, 8.0)
	slope.sort_custom(func(a, b): return a.w < b.w)   # магистральные (широкие) съезды — последними, с приоритетом
	for e in slope: _stamp_edge(T, e)
	T.h = _H; T.zone = _Z
	_H = PackedFloat32Array(); _Z = PackedByteArray()

## Врезка дороги по сегментам: высота клетки — по проекции на ось (плавный продольный профиль, без ступенек)
func _stamp_edge(T, e: Dictionary) -> void:
	var pts: Array = e.pts
	var rad: float = e.w / 2.0 + 2.0; var blend := 10.0; var R := rad + blend
	var r: float = T.RES; var n: int = T.n; var bd := {}; var by := {}
	for i in range(1, pts.size()):
		var p: Vector3 = pts[i - 1]; var q: Vector3 = pts[i]
		var ab := Vector2(q.x - p.x, q.z - p.z); var L2 := ab.length_squared()
		if L2 < 1e-6: continue
		var i0 := maxi(0, int(floor((minf(p.x, q.x) - R - 8.0 - Layout.WORLD_MIN) / r))); var i1 := mini(n - 1, int(ceil((maxf(p.x, q.x) + R + 8.0 - Layout.WORLD_MIN) / r)))
		var j0 := maxi(0, int(floor((minf(p.z, q.z) - R - 8.0 - Layout.WORLD_MIN) / r))); var j1 := mini(n - 1, int(ceil((maxf(p.z, q.z) + R + 8.0 - Layout.WORLD_MIN) / r)))
		var first := i == 1; var last := i == pts.size() - 1
		for j in range(j0, j1 + 1):
			var z := Layout.WORLD_MIN + j * r
			for ii in range(i0, i1 + 1):
				var x := Layout.WORLD_MIN + ii * r
				var t := (Vector2(x - p.x, z - p.z).dot(ab)) / L2
				# торцы сегментов: середина цепочки — без перекрытия (стык берёт соседний сегмент), края — полукруг
				var tc := clampf(t, 0.0, 1.0)
				var d := Vector2(x - (p.x + ab.x * tc), z - (p.z + ab.y * tc)).length()
				var k := j * n + ii; var rock: bool = _Z[k] == 1
				if d > (R + 8.0 if rock else R) or d >= float(bd.get(k, 1e9)): continue
				bd[k] = d; by[k] = lerpf(p.y, q.y, tc)
	for k: int in bd:                                                # высоту даёт ближайший отрезок оси: на стыках нет ступенек
		var d: float = bd[k]; var y: float = by[k]
		if d <= rad:
			_H[k] = y
			if _Z[k] != 1: _Z[k] = 3
		elif _Z[k] == 1: _H[k] = clampf(_H[k], y - (d - rad) * 0.85, y + (d - rad) * 2.05)
		else:
			var u := 1.0 - (d - rad) / blend; var w := u * u * (3.0 - 2.0 * u)
			_H[k] = lerpf(_H[k], y, w)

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
	var nn := FastNoiseLite.new(); nn.noise_type = FastNoiseLite.TYPE_SIMPLEX_SMOOTH; nn.frequency = 0.012; nn.fractal_octaves = 4; nn.seed = 8
	var t_n := TerrainTextures._nt(nn, 512)
	var sh: Shader = load("res://shaders/road.gdshader")
	var mats := {}
	for ty in [["haul", Color(0.555, 0.525, 0.475)], ["main", Color(0.56, 0.545, 0.52)], ["yard", Color(0.55, 0.52, 0.48)], ["service", Color(0.58, 0.525, 0.45)]]:
		var m := ShaderMaterial.new(); m.shader = sh; RoadSide.dress(m); m.set_shader_parameter("noise_tex", t_n)
		m.set_shader_parameter("tint", Vector3(ty[1].r, ty[1].g, ty[1].b)); m.set_shader_parameter("snow_d", PBR.tex("snow_02", "diff"))
		mats[ty[0]] = m
	road_mats = mats
	# обрезка лент у узлов: место под скруглённое сопряжение
	var trim := {}; trims = trim
	for id in nodes:
		var hwm := 0.0
		for r in adj[id]: hwm = maxf(hwm, r.e.w / 2.0)
		for r in adj[id]:
			var t: float = minf(hwm + 7.0, r.e.len * 0.42)
			trim[str(r.e.id) + ("a" if r.e.a == id else "b")] = t
	for e in edges:
		_cum(e)
		var s0: float = trim[str(e.id) + "a"]; var s1: float = e.len - trim[str(e.id) + "b"]
		var st := SurfaceTool.new(); st.begin(Mesh.PRIMITIVE_TRIANGLES)
		var n := maxi(1, int(ceil((s1 - s0) / 3.0)))
		var hw: float = e.w / 2.0
		var offs := RoadSide.offsets(hw); var nc := offs.size()
		var rows := []
		for i in n + 1:
			var s: float = lerpf(s0, s1, float(i) / n)
			var pd := _at(e, s)
			var rut: float = 0.0 if TownGround.paved(e) else clampf(minf(s - s0, s1 - s) / 9.0, 0.0, 1.0)      # асфальт — без колей
			var row := []
			for c in nc:
				var o: float = offs[c]; var x: float = pd[0].x - pd[1].y * o; var z: float = pd[0].z + pd[1].x * o
				row.append([Vector3(x, T.height_at(x, z) + RoadSide.lift(absf(o), hw, rut), z), Vector2(o, s), Color(clampf((hw - absf(o)) / EDGE_W, 0.0, 1.0), rut, hw / 32.0), RoadSide.tilt(_nrm(T, x, z), pd[1], o, hw, rut)])
			rows.append(row)
		for i in range(1, rows.size()):
			for c in nc - 1: _quad(st, rows[i - 1][c], rows[i][c], rows[i][c + 1], rows[i - 1][c + 1])
		var mi := MeshInstance3D.new(); mi.mesh = st.commit()
		mi.material_override = mats.get(e.type, mats.haul)
		mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		add_child(mi); e.mesh = mi; _surface_body(mi)
	for id in nodes: _junction(T, id, trim, mats)
	# площадки, слитые с дорогами в единое покрытие (без разрывов): [x0, z0, x1, z1, тип]
	for P in Layout.PAVED: _pad(T, P[0], P[1], P[2], P[3], mats.get(P[4], mats.yard))
	side = RoadSide.new(); add_child(side); side.setup(self, T, t_n)                 # карта расстояний, валики, предохранительный вал, камни
	for ty in mats: mats[ty].set_shader_parameter("lf_sdf", side.sdf); T.maps.mats.append(mats[ty])
	town = TownGround.new(); add_child(town); town.setup(self, T, t_n)              # асфальт, бордюры, брусчатка и газоны городка
	for D in [VegMap.new(), CliffKit.new(), PitRocks.new(), PitEdge.new(), SteppeRocks.new(), NearRelief.new(), SteppeGrass.new(), StoneField.new(), Scrub.new(), SnowField.new()]: T.add_child(D); D.setup(T)      # осыпи уступов, подробный рельеф и трава вокруг камеры

## Сплошная площадка с тем же покрытием: кромка с плавным сходом по периметру, под дорогой — перекрытие
func _pad(T, x0: float, z0: float, x1: float, z1: float, m: Material) -> void:
	var xs := [x0, x0 + EDGE_W]; var zs := [z0, z0 + EDGE_W]
	var x := x0 + EDGE_W + 3.0
	while x < x1 - EDGE_W - 1.0: xs.append(x); x += 3.0
	xs.append(x1 - EDGE_W); xs.append(x1)
	var z := z0 + EDGE_W + 3.0
	while z < z1 - EDGE_W - 1.0: zs.append(z); z += 3.0
	zs.append(z1 - EDGE_W); zs.append(z1)
	var st := SurfaceTool.new(); st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var g := []
	for j in zs.size():
		var row := []
		for i in xs.size():
			var edge: float = 0.0 if i == 0 or j == 0 or i == xs.size() - 1 or j == zs.size() - 1 else 1.0
			var v := Vector3(xs[i], T.height_at(xs[i], zs[j]) + (LIFT_PAD if edge > 0.5 else RoadSide.BURY), zs[j])
			row.append([v, Vector2(0.5, 0.0), Color(edge, 0.0, 0.0), _nrm(T, xs[i], zs[j])])
		g.append(row)
	for j in range(1, zs.size()):
		for i in range(1, xs.size()): _quad(st, g[j - 1][i - 1], g[j - 1][i], g[j][i], g[j][i - 1])
	var mi := MeshInstance3D.new(); mi.mesh = st.commit(); mi.material_override = m
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF; add_child(mi); _surface_body(mi); pads.append([Vector2((x0 + x1) * 0.5, (z0 + z1) * 0.5), mi])

## Колёса физической техники и камни катятся по видимому покрытию (оно на 11–13 см выше сетки рельефа)
func _surface_body(mi: MeshInstance3D) -> void:
	var sb := StaticBody3D.new(); sb.collision_layer = 1; sb.collision_mask = 0
	var cs := CollisionShape3D.new(); var sh := mi.mesh.create_trimesh_shape(); sh.backface_collision = true; cs.shape = sh
	sb.add_child(cs); mi.add_child(sb)

var road_mats := {}
var pads: Array = []      # площадки: [центр, сетка]
var town: TownGround
var jm := {}              # узел → сетка сопряжения
var side: RoadSide
var jn := {}      # узел → контур сопряжения (PackedVector2Array)
const EDGE_W := 1.7   # ширина кромки с плавным сходом в грунт
var _cums := {}

## Подъём видимого покрытия над сеткой рельефа: лента дороги и сопряжения узлов — +0,13 м, площадки — +0,11 м, вне покрытия — 0.
## По нему ставятся люди, лёгкая техника и прицепы — иначе ступни и колёса «тонут» в покрытии на 11–13 см.
const LIFT_ROAD := 0.13
const RINGS := 7
const LIFT_PAD := 0.11
const LIFT_CELL := 24.0
var _lift_hash := {}      # ячейка 24×24 м → [[A: Vector2, B: Vector2, полуширина]] — отрезки осей дорог и круги узлов
func _lift_build() -> void:
	for e in edges:
		var pts: Array = e.pts; var hw: float = e.w / 2.0
		for i in range(1, pts.size()): _lift_add(Vector2(pts[i - 1].x, pts[i - 1].z), Vector2(pts[i].x, pts[i].z), hw)
	for id in nodes:
		var hwm := 0.0
		for r in adj[id]: hwm = maxf(hwm, r.e.w / 2.0)
		var c := Vector2(nodes[id].pos.x, nodes[id].pos.z)
		_lift_add(c, c, hwm + 2.5)                                   # сопряжение у узла шире ветвей
func _lift_add(a: Vector2, b: Vector2, r: float) -> void:
	for i in range(int(floor((minf(a.x, b.x) - r) / LIFT_CELL)), int(floor((maxf(a.x, b.x) + r) / LIFT_CELL)) + 1):
		for j in range(int(floor((minf(a.y, b.y) - r) / LIFT_CELL)), int(floor((maxf(a.y, b.y) + r) / LIFT_CELL)) + 1):
			var k := Vector2i(i, j)
			if not _lift_hash.has(k): _lift_hash[k] = []
			_lift_hash[k].append([a, b, r])
func lift_at(x: float, z: float) -> float:
	var tp := TownGround.top(x, z)
	if tp > 0.0: return tp                                                  # тротуары, газоны и островки городка
	if _lift_hash.is_empty(): _lift_build()
	var P := Vector2(x, z)
	var cell = _lift_hash.get(Vector2i(int(floor(x / LIFT_CELL)), int(floor(z / LIFT_CELL))))
	var best := 0.0
	if cell != null:
		for s in cell:
			var d := P.distance_to(Geometry2D.get_closest_point_to_segment(P, s[0], s[1]))
			if d <= s[2]: best = maxf(best, RoadSide.lift(d, s[2], 0.0 if s[0] == s[1] or TownGround.zone(x, z) else 1.0))      # профиль с колеями; в узлах — ровно
	if best > 0.0: return best
	for pd in Layout.PAVED:
		if x >= pd[0] and x <= pd[2] and z >= pd[1] and z <= pd[3]: return LIFT_PAD
	return 0.0

func _cum(e: Dictionary) -> void:
	var c := PackedFloat32Array([0.0])
	for i in range(1, e.pts.size()): c.append(c[i - 1] + Vector2(e.pts[i].x - e.pts[i - 1].x, e.pts[i].z - e.pts[i - 1].z).length())
	_cums[e.id] = c

## Точка оси и направление на расстоянии s от начала ребра
func _pos(e: Dictionary, s: float) -> Vector3:
	var c: PackedFloat32Array = _cums[e.id]; var pts: Array = e.pts
	s = clampf(s, 0.0, c[c.size() - 1])
	var i := 1
	while i < c.size() - 1 and c[i] < s: i += 1
	var L: float = maxf(0.0001, c[i] - c[i - 1])
	return (pts[i - 1] as Vector3).lerp(pts[i], (s - c[i - 1]) / L)

func _at(e: Dictionary, s: float) -> Array:
	var p := _pos(e, s); var a := _pos(e, s - 2.5); var b := _pos(e, s + 2.5)
	var d := Vector2(b.x - a.x, b.z - a.z)
	return [p, d.normalized() if d.length() > 0.01 else Vector2(1, 0)]

func _nrm(T, x: float, z: float) -> Vector3:
	return Vector3(T.height_at(x - 1.0, z) - T.height_at(x + 1.0, z), 2.0, T.height_at(x, z - 1.0) - T.height_at(x, z + 1.0)).normalized()

func _quad(st: SurfaceTool, a: Array, b: Array, c: Array, d: Array) -> void:
	for v in [a, b, c, a, c, d]:
		st.set_color(v[2]); st.set_uv(v[1]); st.set_normal(v[3]); st.add_vertex(v[0])

func _tri(st: SurfaceTool, a: Array, b: Array, c: Array) -> void:
	for v in [a, b, c]:
		st.set_color(v[2]); st.set_uv(v[1]); st.set_normal(v[3]); st.add_vertex(v[0])

## Скруглённое сопряжение дорог в узле: кромки соседних дорог соединяются плавными кривыми
## (в т. ч. переход ширины и закругление тупика), полотно — единой поверхностью без стыков.
func _junction(T, id: String, trim: Dictionary, mats: Dictionary) -> void:
	var arms := []
	for r in adj[id]:
		var e: Dictionary = r.e; var at_a: bool = e.a == id
		var t: float = trim[str(e.id) + ("a" if at_a else "b")]
		var pd := _at(e, t if at_a else e.len - t)
		var d: Vector2 = pd[1] if at_a else -pd[1]     # направление от узла
		arms.append({"p": Vector2(pd[0].x, pd[0].z), "d": d, "hw": e.w / 2.0, "ang": atan2(d.y, d.x), "type": e.type, "w": e.w})
	if arms.is_empty(): return
	arms.sort_custom(func(a, b): return a.ang < b.ang)
	var outer := []; var inner := []
	var wide: Dictionary = arms[0]
	for a in arms: if a.w > wide.w: wide = a
	for i in arms.size():
		var a: Dictionary = arms[i]; var b: Dictionary = arms[(i + 1) % arms.size()]
		var na := Vector2(-a.d.y, a.d.x); var nb := Vector2(-b.d.y, b.d.x)
		var A: Vector2 = a.p + na * a.hw; var B: Vector2 = b.p - nb * b.hw
		var Ai: Vector2 = a.p + na * (a.hw - EDGE_W); var Bi: Vector2 = b.p - nb * (b.hw - EDGE_W)
		# поперечное сечение ветви (стык с лентой): от «минус»-кромки к «плюс»-кромке
		var Am: Vector2 = a.p - na * a.hw; var Ami: Vector2 = a.p - na * (a.hw - EDGE_W)
		outer.append(Am); inner.append(Ami)
		for o: float in RoadSide.offsets(a.hw):      # те же узлы сечения, что у ленты: стык без щели на любом рельефе
			if absf(o) < a.hw - EDGE_W - 0.05: var q: Vector2 = a.p + na * o; outer.append(q); inner.append(q)
		# кривая сопряжения A → B (кубическая Безье с касательными вдоль кромок)
		var k: float = A.distance_to(B) * (0.66 if arms.size() == 1 else 0.45)
		var c1: Vector2 = A - a.d * k; var c2: Vector2 = B - b.d * k
		var ki: float = Ai.distance_to(Bi) * (0.66 if arms.size() == 1 else 0.45)
		var c1i: Vector2 = Ai - a.d * ki; var c2i: Vector2 = Bi - b.d * ki
		var steps := maxi(4, int(A.distance_to(B) / 2.0))
		for s in steps:
			var u := float(s) / steps; var m := 1.0 - u
			outer.append(m * m * m * A + 3.0 * m * m * u * c1 + 3.0 * m * u * u * c2 + u * u * u * B)
			inner.append(m * m * m * Ai + 3.0 * m * m * u * c1i + 3.0 * m * u * u * c2i + u * u * u * Bi)
	jn[id] = PackedVector2Array(outer)
	var st := SurfaceTool.new(); st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var np: Vector3 = nodes[id].pos; var c0 := Vector2(np.x, np.z)
	var n := outer.size()
	var mk := func(p: Vector2, edge: float) -> Array: return [Vector3(p.x, T.height_at(p.x, p.y) + (LIFT_ROAD if edge > 0.5 else RoadSide.BURY), p.y), Vector2(0.5, 0.0), Color(edge, 0.0, 0.0), _nrm(T, p.x, p.y)]
	var vc: Array = mk.call(c0, 1.0)
	for i in n:
		var j := (i + 1) % n
		var o0: Array = mk.call(outer[i], 0.0 if outer[i] != inner[i] else 1.0); var o1: Array = mk.call(outer[j], 0.0 if outer[j] != inner[j] else 1.0)
		var i0: Array = mk.call(inner[i], 1.0); var i1: Array = mk.call(inner[j], 1.0)
		if outer[i] != inner[i] or outer[j] != inner[j]: _quad(st, o0, o1, i1, i0)
		for r in RINGS:      # кольца к центру через 2–4 м: полотно повторяет перегиб, а не срезает его хордой
			if r == RINGS - 1: _tri(st, i0, i1, vc); break
			var u := float(r + 1) / RINGS; var m0: Array = mk.call(inner[i].lerp(c0, u), 1.0); var m1: Array = mk.call(inner[j].lerp(c0, u), 1.0); _quad(st, i0, i1, m1, m0); i0 = m0; i1 = m1
	var mi := MeshInstance3D.new(); mi.mesh = st.commit()
	mi.material_override = mats.get(wide.type, mats.haul)
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(mi); _surface_body(mi); jm[id] = mi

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
