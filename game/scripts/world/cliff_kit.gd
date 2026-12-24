class_name CliffKit
extends Node3D
## Стенки уступов карьера из фотосканов настоящих скал (Poly Haven, CC0): одна блочная порода, кусок — на всю высоту уступа, врезан в откос внахлёст;
## трещины, блоки и козырьки — настоящая геометрия, а не рисунок. Без повторов: рядом не ставится тот же скан, у каждого куска своя зеркальность, размер,
## глубина и поворот; пласты, цвет и потёки считаются по месту в мире (scan_rock.gdshader). Подробность по расстоянию выбирает движок (LOD сеток).

const DIR := "res://assets/scan/"
# средняя нормаль куска, наименьший и наибольший угол лицевой стороны (без торцов), м
const KIT := [[Vector3(-0.203, 0.655, 0.728), Vector3(-3.746, -3.436, 2.766), Vector3(2.332, 2.059, -2.679)], [Vector3(-0.015, 0.712, 0.703), Vector3(-2.74, -3.26, 2.665), Vector3(2.944, 2.938, -3.744)], [Vector3(-0.075, 0.61, 0.789), Vector3(-2.763, -3.901, 2.668), Vector3(2.921, 3.079, -3.587)], [Vector3(0.062, 0.607, 0.792), Vector3(-2.152, -4.243, 2.38), Vector3(3.522, 2.594, -2.51)], [Vector3(-0.062, 0.71, 0.701), Vector3(-3.839, -3.364, 2.843), Vector3(3.867, 2.589, -3.566)], [Vector3(-0.024, 0.611, 0.791), Vector3(-3.998, -3.928, 2.773), Vector3(4.922, 3.114, -3.621)]]
const FAR := [0.0, 42.0, 135.0, 0.0]      # дальность, с которой берётся следующая сетка, м (42 / 7 / 1,1 тыс. граней)
class Kind:
	var mesh: Array[Mesh] = []; var lo: Vector3; var hi: Vector3; var n: Vector3
class Piece:
	var p: Vector3; var r: float; var kind: int; var rid: Array[RID] = []; var on := true
var kinds: Array[Kind] = []
var mat: ShaderMaterial
var pieces: Array[Piece] = []
var grid := {}
const G0 := 16.0

func setup(T: Terrain) -> void:
	name = "CliffKit"; if not ResourceLoader.exists(DIR + "cliff_0_l0.glb") or G.world.args.has("noscan"): return
	var t0 := Time.get_ticks_msec()
	_mat(T); for i in KIT.size(): kinds.append(_kind(i))
	var W := _walls(T).filter(func(w: Array) -> bool: return w[0].y < -13.5);      # верхний уступ — рыхлая вскрыша, без скалы
	var r := RandomNumberGenerator.new(); r.seed = 2024; var side: RoadSide = G.world.roads.side; var scn := get_world_3d().scenario; var n := 0
	for ps in 3:      # ряд вдоль уступа, затем заплаты в просветах
		var ord := range(W.size()); for i in range(ord.size() - 1, 0, -1): var j := r.randi_range(0, i); var tmp = ord[i]; ord[i] = ord[j]; ord[j] = tmp
		for wi: int in ord:
			var w: Array = W[wi]; var c: Vector3 = w[0]; var hw: float = w[2]; var toe: float = w[3]; var d: Vector3 = w[1]; var at := (c.y - toe) / hw; if at < 0.12 or at > 0.90: continue
			var best := -1; var bs := -1.0; var rad := 0.0; var sc := 1.0; var len := hw / maxf(cos(w[5]), 0.35)
			for tr in 4:
				var k := r.randi() % kinds.size(); var K := kinds[k]; var sl := Vector2(K.hi.y - K.lo.y, K.hi.z - K.lo.z).length(); var s: float = minf(r.randf_range(1.10, 1.45), len * 1.05 / sl); if s < 0.4: continue
				var rr: float = 0.5 * sqrt((K.hi.x - K.lo.x) * sl) * s; if (1.0 - at) * len < sl * s * 0.36: continue      # верх куска не выше бровки
				var f := _free(c, rr, k, float([0.86, 0.66, 0.50][ps])); if f > bs: bs = f; best = k; rad = rr; sc = s
			if best < 0 or bs <= 0.0: continue
			var K := kinds[best]; if side.sd_at(c.x, c.z) < 0.6 or side.sd_at(c.x + d.x * 1.6, c.z + d.z * 1.6) < 0.2: continue
			var a := d * cos(w[5]) + Vector3.UP * sin(w[5]); var p := c + a * r.randf_range(0.05, 0.40)
			var mir := -1.0 if r.randf() < 0.5 else 1.0; var nk := Vector3(K.n.x * mir, K.n.y, K.n.z).normalized(); var yaw := atan2(d.x, d.z) - atan2(nk.x, nk.z) + r.randf_range(-0.16, 0.16)
			var pit := clampf(asin(clampf(nk.y, -1.0, 1.0)) - w[5], -0.62, 0.62) + r.randf_range(-0.06, 0.06); var side_ax := Vector3(d.z, 0.0, -d.x)
			var B := Basis(a, r.randf_range(-0.07, 0.07)) * Basis(side_ax, pit) * Basis(Vector3.UP, yaw) * Basis.from_scale(Vector3(mir * sc * r.randf_range(0.88, 1.18), sc * r.randf_range(0.92, 1.1), sc * r.randf_range(0.9, 1.1)))
			var kf := r.randf_range(0.42, 0.60) - 1.0; B = Basis(Vector3.RIGHT + a * (a.x * kf), Vector3.UP + a * (a.y * kf), Vector3.BACK + a * (a.z * kf)) * B      # уступ после взрыва и ковша ровнее природной скалы: глубина выступов вдвое меньше
			var P := Piece.new(); P.p = c; P.r = rad; P.kind = best; var ex := 0.0      # верх куска не выше грунта за бровкой: иначе с бермы видны его торцы
			for q in 3: var v: Vector3 = p + B * Vector3(lerpf(K.lo.x, K.hi.x, 0.1 + 0.4 * q), K.hi.y, K.lo.z); ex = maxf(ex, v.y - T.height_at(v.x, v.z))
			if ex > 2.4: continue
			if ex > 0.15: p += Vector3.DOWN * (ex - 0.1) * 0.55 - d * (ex - 0.1) * 0.45
			var X := Transform3D(B, p)
			for lv in 3:
				var id := RenderingServer.instance_create2(K.mesh[lv].get_rid(), scn); RenderingServer.instance_geometry_set_material_override(id, mat.get_rid()); RenderingServer.instance_set_transform(id, X)
				RenderingServer.instance_geometry_set_visibility_range(id, FAR[lv], FAR[lv + 1], 0.0, 0.0, RenderingServer.VISIBILITY_RANGE_FADE_DISABLED); P.rid.append(id)
			pieces.append(P); n += 1
			var gk := Vector2i(int(floor(P.p.x / G0)), int(floor(P.p.z / G0))); if not grid.has(gk): grid[gk] = []
			grid[gk].append(P)
	print("карьер: кусков скалы (фотосканы) — ", n, ", точек стен ", W.size(), ", ", Time.get_ticks_msec() - t0, " мс")

func _kind(i: int) -> Kind:
	var K := Kind.new(); K.n = (KIT[i][0] as Vector3).normalized(); K.lo = (KIT[i][1] as Vector3).min(KIT[i][2]); K.hi = (KIT[i][1] as Vector3).max(KIT[i][2])
	for lv in 3: var sc: Node = (load("%scliff_%d_l%d.glb" % [DIR, i, lv]) as PackedScene).instantiate(); K.mesh.append((sc.find_children("*", "MeshInstance3D", true, false)[0] as MeshInstance3D).mesh); sc.free()
	return K
func _mat(T: Terrain) -> void:
	mat = ShaderMaterial.new(); mat.shader = load("res://shaders/scan_rock.gdshader"); T.maps.bind(mat); T.maps.mats.append(mat); T.maps.scan.append(mat)
	for q in [["s_d", "diff"], ["s_n", "nor_gl"], ["s_a", "arm"]]: mat.set_shader_parameter(q[0], load("%snamaqualand_cliff_02_%s.jpg" % [DIR, q[1]]))
	mat.set_shader_parameter("det_n", PBR.tex("rock_face_03", "nor")); mat.set_shader_parameter("det_d", PBR.tex("rock_face_03", "diff")); mat.set_shader_parameter("lum", 0.1027); mat.set_shader_parameter("keep", 0.40)

## Точки стен: [место, куда смотрит стена, высота стены, подошва, бровка, наклон нормали вверх]
func _walls(T: Terrain) -> Array:
	var B := Layout.PIT_BOX; var H := T.h; var N := T.n; var out := []
	for j in range(int((B.z0 + 1000.0) * 0.5) + 6, int((B.z1 + 1000.0) * 0.5) - 6):
		for i in range(int((B.x0 + 1000.0) * 0.5) + 6, int((B.x1 + 1000.0) * 0.5) - 6):
			var k := j * N + i; if T.zone[k] != 1 and T.zone[k] != 3: continue
			var g := Vector2(H[k + 1] - H[k - 1], H[k + N] - H[k - N]) * 0.25; if g.length() < 0.75: continue
			var gs := Vector2.ZERO; for q in [-2 * N - 2, -2 * N + 2, 2 * N - 2, 2 * N + 2, 0, 2, -2, 2 * N, -2 * N]: gs += Vector2(H[k + q + 1] - H[k + q - 1], H[k + q + N] - H[k + q - N])
			var d := -gs.normalized(); var x := i * 2.0 - 1000.0; var z := j * 2.0 - 1000.0; var y := H[k]; var hi := y; var lo := y; var ru := 0.0; var rd := 0.0
			for s in range(1, 15): var q := T.height_at(x - d.x * s, z - d.y * s); if q - hi < 0.42: break
			else: hi = q; ru = s
			for s in range(1, 15): var q := T.height_at(x + d.x * s, z + d.y * s); if lo - q < 0.42: break
			else: lo = q; rd = s
			if hi - lo < 3.0: continue
			out.append([Vector3(x, y, z), Vector3(d.x, 0.0, d.y), hi - lo, lo, hi, atan2(maxf(ru + rd, 1.0), hi - lo)])
	return out

func _free(p: Vector3, r: float, kind: int, k: float) -> float:
	var g := Vector2i(int(floor(p.x / G0)), int(floor(p.z / G0))); var m := 99.0; var R := int(ceil((r + 14.0) / G0))
	for dj in range(-R, R + 1): for di in range(-R, R + 1):
		for q: Piece in grid.get(g + Vector2i(di, dj), []):
			var d := Vector3(q.p.x - p.x, (q.p.y - p.y) * 1.5, q.p.z - p.z).length() - (q.r + r) * k * (1.45 if q.kind == kind else 1.0) * 0.86; m = minf(m, d); if m <= 0.0: return -1.0
	return m

## Стенку разработали или подсыпали: куски, которые оказались в стороне от нового рельефа, убираются
func changed(p: Vector3, r: float) -> void:
	var T: Terrain = G.world.terrain
	for q in pieces: if q.on and q.p.distance_to(p) < r + q.r and absf(T.height_at(q.p.x, q.p.z) - q.p.y) > 2.5: q.on = false; for id in q.rid: RenderingServer.instance_set_visible(id, false)
func _exit_tree() -> void:
	for q in pieces: for id in q.rid: RenderingServer.free_rid(id)
	pieces.clear()
