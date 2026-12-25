class_name Litter
extends Node3D
## Мелкий мусор у бордюров: сухие листья, окурки, мятый целлофан, фантики, раздавленный стаканчик — объёмные предметы (assets/models/town/litter.glb).
## Каждый движется сам: ветер у земли с порывами, трение, подъёмная сила, кувыркание; у бордюра застревает, в дождь прилипает, под снегом скрывается, проезжающая техника сдувает.

# вид: число, масса кг, площадь м², трение покоя, радиус м, подъём 0…1
const KIND := {
	"leaf": {"n": 1500, "m": 0.00045, "a": 0.0016, "mu": 0.55, "r": 0.016, "lift": 0.75, "v": 6},
	"butt": {"n": 420, "m": 0.00022, "a": 0.00020, "mu": 0.30, "r": 0.004, "lift": 0.0, "v": 3},
	"bag": {"n": 12, "m": 0.0045, "a": 0.048, "mu": 0.45, "r": 0.05, "lift": 0.9, "v": 3},
	"wrap": {"n": 150, "m": 0.0008, "a": 0.0021, "mu": 0.45, "r": 0.012, "lift": 0.5, "v": 4},
	"cup": {"n": 18, "m": 0.006, "a": 0.0045, "mu": 0.35, "r": 0.02, "lift": 0.1, "v": 1},
	"paper": {"n": 38, "m": 0.0026, "a": 0.0036, "mu": 0.40, "r": 0.028, "lift": 0.2, "v": 4},
	"can": {"n": 9, "m": 0.013, "a": 0.0070, "mu": 0.12, "r": 0.033, "lift": 0.0, "v": 2},
	"bottle": {"n": 8, "m": 0.016, "a": 0.0125, "mu": 0.10, "r": 0.032, "lift": 0.0, "v": 1},
	"cap": {"n": 42, "m": 0.0020, "a": 0.00045, "mu": 0.30, "r": 0.007, "lift": 0.0, "v": 1},
	"twig": {"n": 0, "m": 0.0040, "a": 0.0012, "mu": 0.60, "r": 0.006, "lift": 0.0, "v": 4},      # ветки, солома, картон — из LitterField
	"straw": {"n": 0, "m": 0.00025, "a": 0.0008, "mu": 0.40, "r": 0.003, "lift": 0.4, "v": 3},
	"card": {"n": 0, "m": 0.0100, "a": 0.0090, "mu": 0.50, "r": 0.006, "lift": 0.35, "v": 2},
	"sheet": {"n": 0, "m": 0.0016, "a": 0.0120, "mu": 0.75, "r": 0.006, "lift": 0.45, "v": 4},
	"branch": {"n": 0, "m": 0.0600, "a": 0.0060, "mu": 0.70, "r": 0.012, "lift": 0.0, "v": 3},
}
static var me: Litter = null
var T: Terrain; var tg: TownGround; var items: Array = []; var mms := {}; var rng := RandomNumberGenerator.new(); var _t := 0.0; var edges: Array = []; var _acc := 0.0; var _fr := 0; var shown := 1.0

func setup(t: Terrain, g: TownGround) -> void:
	me = self; T = t; tg = g; name = "Litter"; rng.seed = 77; edges = tg.curb_edges(); _heaps(); _grit()
	var L := TownGreen.lib("litter.glb"); var smoke := [Vector2(190.6, 175.0), Vector2(247.0, 231.0), Vector2(327.0, 231.0), Vector2(248.0, 150.0), Vector2(170.0, 160.0), Vector2(228.0, 160.6)]
	for k: String in KIND:
		var d: Dictionary = KIND[k]
		for i in d.n:
			var p := _spot(smoke[rng.randi() % smoke.size()] if k == "butt" and rng.randf() < 0.6 else Vector2.INF); if p == Vector2.INF: continue
			items.append(_item(k, p))
	_around_bins()
	for it: Dictionary in items:
		if OUT.has(it.k): it.p = _clear(it.p, float(OUT[it.k]) * float(it.s))
		it.p.y = _floor(it.p.x, it.p.z); var id := "%s_%d" % [it.k, it.v]; if not mms.has(id): mms[id] = []
		it.i = mms[id].size(); mms[id].append(it)
	for id: String in mms:
		var mm := MultiMesh.new(); mm.transform_format = MultiMesh.TRANSFORM_3D; mm.use_custom_data = true; mm.mesh = L[id]; mm.instance_count = mms[id].size(); var mi := MultiMeshInstance3D.new(); mi.multimesh = mm; mi.material_override = _mat(id.get_slice("_", 0)); mi.custom_aabb = AABB(Vector3(80, -60, 70), Vector3(350, 120, 190)); mi.visibility_range_end = 0.0; add_child(mi)
		ParticleShadows.add(mi, 0.25 if mms[id][0].k in ["bag", "bottle"] else 0.6, load("res://assets/textures/plants/leaf_a_d.png") if mms[id][0].k == "leaf" else null)
		for it: Dictionary in mms[id]: it["mm"] = mm; it["r2"] = rng.randf(); _place(it)
	print("мусор у бордюров и урн: ", items.size(), " предметов")
	if OS.get_cmdline_user_args().has("--litter"):      # отладка: где лежит гуще всего
		var R: Array = []
		for h: Array in heaps:
			var c := 0; for it: Dictionary in items: if Vector2(it.p.x, it.p.z).distance_to(h[0]) < 1.0: c += 1
			R.append([c, h[0].snapped(Vector2(0.1, 0.1)), h[1].snapped(Vector2(0.01, 0.01)), h[2].snapped(Vector2(0.01, 0.01))])
		R.sort_custom(func(p, q): return p[0] > q[0]); print("КУЧИ ", R.slice(0, 40))

## Банка, бутылка, стакан и пакет не входят в камень борта: отодвигаются от грани на свой размер
const OUT := {"can": 0.066, "bottle": 0.11, "cup": 0.055, "bag": 0.13, "paper": 0.05, "wrap": 0.022, "leaf": 0.018}
func _clear(p: Vector3, r: float) -> Vector3:
	for tr in 5:
		var y := _floor(p.x, p.z); var push := Vector3.ZERO
		for i in 12:
			var d := Vector3(cos(TAU * i / 12.0), 0, sin(TAU * i / 12.0)); if _floor(p.x + d.x * r, p.z + d.z * r) - y > 0.04: push -= d
		if push.length() < 0.1: break
		p += push.normalized() * r * 0.35
	return p
func _item(k: String, p: Vector2) -> Dictionary: var d: Dictionary = KIND[k]; return {"k": k, "v": rng.randi() % int(d.v), "p": Vector3(p.x, 0.0, p.y), "u": Vector3.ZERO, "h": 0.0, "q": Basis(Vector3.UP, rng.randf() * TAU) * Basis(Vector3.RIGHT, (PI if rng.randf() < 0.4 else 0.0) if k in ["leaf", "wrap", "cap"] else 0.0), "w": Vector3.ZERO, "s": rng.randf_range(0.8, 1.2) * (0.55 if k == "paper" else (1.0 if k != "can" and k != "bottle" else 0.95)), "c": rng.randf(), "mv": true, "i": 0}
## Промахнулись мимо урны: у каждой урны, бака, курилки и лавки лежит то, что не долетело. Гуще у самой урны, реже дальше; у задней стенки и ножек больше — там не достаёт метла.
const MISS := {"bin": [["butt", 1, 4], ["wrap", 1, 2], ["paper", 1, 2], ["cup", 0, 1], ["cap", 0, 1], ["can", 0, 1]], "smoke": [["butt", 6, 13], ["wrap", 1, 2], ["paper", 0, 1], ["cup", 0, 1]],
	"waste_bin": [["paper", 1, 4], ["wrap", 1, 3], ["cup", 0, 2], ["bottle", 0, 1], ["can", 0, 1], ["bag", 0, 1], ["cap", 0, 2]], "bench": [["butt", 0, 2], ["wrap", 0, 1], ["cap", 0, 1]], "s_picnic": [["wrap", 0, 2], ["cap", 0, 2], ["paper", 0, 1]]}
func _around_bins() -> void:
	var tp := TownProps.me; if tp == null: return
	for id: String in MISS:
		var half: Vector2 = {"bin": Vector2(0.24, 0.24), "smoke": Vector2(1.7, 1.0), "waste_bin": Vector2(0.70, 0.56), "bench": Vector2(0.9, 0.30), "s_picnic": Vector2(0.95, 0.75)}[id]
		for xf: Transform3D in tp.placed.get(id, []):
			for e: Array in MISS[id]:
				for n in rng.randi_range(e[1], e[2]):
					for tr in 8:
						var a := rng.randf() * TAU; var dv := Vector2(cos(a), sin(a)); var edge := minf(half.x / maxf(absf(dv.x), 0.01), half.y / maxf(absf(dv.y), 0.01)); var dd := edge + 0.03 + absf(rng.randfn(0.0, 0.34)) * (1.5 if e[0] in ["wrap", "bag"] else 1.0)
						var w: Vector3 = xf * Vector3(dv.x * dd, 0.0, dv.y * dd); var p := Vector2(w.x, w.z); if absf(_floor(p.x, p.y) - xf.origin.y) > 0.22 or TownGround.kind_at(p.x, p.y) == TownGround.HOUSE: continue
						items.append(_item(e[0], p)); break

func _mat(k: String) -> ShaderMaterial:
	var m := ShaderMaterial.new(); m.shader = load("res://shaders/litter%s.gdshader" % ("_film" if k in ["bag", "bottle"] else "")); m.set_shader_parameter("kind", KIND.keys().find(k)); T.maps.bind(m)
	if k == "leaf": m.set_shader_parameter("tx_d", load("res://assets/textures/plants/leaf_a_d.png")); m.set_shader_parameter("tx_n", load("res://assets/textures/plants/leaf_a_n.jpg"))
	return m

## Кучки у камня: ветер и дворник сгоняют мусор в одни и те же места — под деревья, к лавкам, к переходам, в углы. Остальной борт почти чистый
var heaps: Array = []      # [середина, вдоль борта, от борта, размах м, вес]
func _heaps() -> void:
	var pull: Array = []; var tp := TownProps.me
	if tp != null: for id: String in ["bench", "bin", "smoke", "waste_bin"]: for xf: Transform3D in tp.placed.get(id, []): pull.append(Vector2(xf.origin.x, xf.origin.z))
	for e: Array in edges:
		var c: Vector2 = (e[0] + e[1]) * 0.5; var w := 0.10 + 0.9 * smoothstep(0.62, 0.95, TownGround.lf((c / 5.0).floor())); for q: Vector2 in pull: w += 0.8 * maxf(0.0, 1.0 - c.distance_to(q) / 7.0)
		if rng.randf() > w * 0.75: continue
		var d: Vector2 = (e[1] - e[0]).normalized(); var n := Vector2(-d.y, d.x); if TownGround.kind_at(c.x + n.x * 0.3, c.y + n.y * 0.3) != 0: n = -n
		heaps.append([c + d * rng.randf_range(-0.4, 0.4), d, n, rng.randf_range(0.18, 0.75), w])
## Песок, крошка и мелкие камешки в лотке у борта: настоящие зёрна 3–14 мм, ложатся полосой и гуще в кучках. Лежат неподвижно — ветру тяжелы
func _grit() -> void:
	var sm := SphereMesh.new(); sm.radius = 0.5; sm.height = 0.8; sm.radial_segments = 6; sm.rings = 3; var A := sm.get_mesh_arrays(); var V: PackedVector3Array = A[Mesh.ARRAY_VERTEX]
	for i in V.size(): V[i] *= 1.0 + 0.42 * (TownGround.lf(Vector2(roundf(V[i].x * 9.0), roundf(V[i].z * 9.0) + roundf(V[i].y * 9.0) * 3.0)) - 0.5)
	A[Mesh.ARRAY_VERTEX] = V; var me0 := ArrayMesh.new(); me0.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, A); var st := SurfaceTool.new(); st.create_from(me0, 0); st.generate_normals(); var gm := st.commit()
	var mt := StandardMaterial3D.new(); mt.vertex_color_use_as_albedo = true; mt.roughness = 0.95; mt.metallic_specular = 0.25; var by := {}
	for e: Array in edges:
		var c: Vector2 = (e[0] + e[1]) * 0.5; var d: Vector2 = (e[1] - e[0]).normalized(); var n := Vector2(-d.y, d.x); if TownGround.kind_at(c.x + n.x * 0.3, c.y + n.y * 0.3) != 0: n = -n
		var k := Vector2i(floori(c.x / 16.0), floori(c.y / 16.0)); if not by.has(k): by[k] = []
		for i in int(26.0 + 60.0 * TownGround.lf((c / 2.3).floor())):
			var p := (e[0] as Vector2).lerp(e[1], rng.randf()) + n * (0.012 - log(maxf(rng.randf(), 0.002)) * 0.055); if TownGround.kind_at(p.x, p.y) == 0 and tg.R.lift_at(p.x, p.y) > 0.0: by[k].append(p)
	var total := 0
	for k: Vector2i in by:
		var L: Array = by[k]; if L.is_empty(): continue
		var o := Vector3(k.x * 16.0 + 8.0, 0, k.y * 16.0 + 8.0); var mm := MultiMesh.new(); mm.transform_format = MultiMesh.TRANSFORM_3D; mm.use_colors = true; mm.use_custom_data = true; mm.mesh = gm; mm.instance_count = L.size(); total += L.size()
		for i in L.size():
			var p: Vector2 = L[i]; var r := 0.0035 + 0.0105 * pow(rng.randf(), 3.2); var g := rng.randf(); var q := Basis.from_euler(Vector3(rng.randf() * TAU, rng.randf() * TAU, rng.randf() * TAU)).scaled(Vector3(r, r * 0.7, r * rng.randf_range(0.7, 1.3)))
			mm.set_instance_transform(i, Transform3D(q, Vector3(p.x, _floor(p.x, p.y) + r * 0.22, p.y) - o)); mm.set_instance_color(i, Color(0.30, 0.255, 0.20).lerp(Color(0.36, 0.35, 0.33), g) * (0.55 + 0.75 * rng.randf())); mm.set_instance_custom_data(i, Color(0, 0, r * 0.22, 1))
		var mi := MultiMeshInstance3D.new(); mi.multimesh = mm; mi.position = o; mi.material_override = mt; mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF; mi.visibility_range_end = 34.0; mi.set_meta("rt", false); add_child(mi); ParticleShadows.add(mi)
	print("кучек у бордюра ", heaps.size(), ", зёрен песка и крошки ", total)

## Место у камня: на асфальте в 2–14 см от борта, кучками в подветренных углах
func _spot(near: Vector2) -> Vector2:
	if near == Vector2.INF and not heaps.is_empty() and rng.randf() < 0.82:
		for tr in 12:
			var h: Array = heaps[rng.randi() % heaps.size()]; var q: Vector2 = h[0] + (h[1] as Vector2) * rng.randfn(0.0, h[3]) + (h[2] as Vector2) * (0.02 + absf(rng.randfn(0.0, 0.075))); if TownGround.kind_at(q.x, q.y) == 0 and tg.R.lift_at(q.x, q.y) > 0.0: return q
	for tr in 40:
		var e: Array = edges[rng.randi() % edges.size()]; var c: Vector2 = (e[0] + e[1]) * 0.5; if near != Vector2.INF and c.distance_to(near) > 9.0: continue
		if near == Vector2.INF and TownGround.lf((c / 9.0).floor()) < 0.55: continue      # не ровной строчкой по всему борту
		var d: Vector2 = (e[1] - e[0]).normalized(); var n := Vector2(-d.y, d.x); if TownGround.kind_at(c.x + n.x * 0.3, c.y + n.y * 0.3) != 0: n = -n
		var p := (e[0] as Vector2).lerp(e[1], rng.randf()) + n * (0.09 + absf(rng.randfn(0.0, 0.06)) + (rng.randf_range(0.0, 0.8) if rng.randf() < 0.12 else 0.0)); if TownGround.kind_at(p.x, p.y) == 0 and tg.R.lift_at(p.x, p.y) > 0.0: return p
	return Vector2.INF
func _floor(x: float, z: float) -> float: return tg.road_y(x, z)

## Предмет стоит на покрытии своей нижней точкой: у меша начало внизу, и перевёрнутый лист без этого уходил
## под асфальт целиком (так пропадало 40 % листьев, фантиков и крышек)
func _place(it: Dictionary) -> void:
	var mm := it.mm as MultiMesh
	if not it.has("a"): it["a"] = mm.mesh.get_aabb()
	var q: Basis = it.q; var a: AABB = it.a; var e := a.size * 0.5
	var low: float = ((q * a.get_center()).y - (absf(q.x.y) * e.x + absf(q.y.y) * e.y + absf(q.z.y) * e.z)) * float(it.s)
	var up: float = float(it.h) - low
	mm.set_instance_transform(it.i, Transform3D(q.scaled(Vector3.ONE * float(it.s)), (it.p as Vector3) + Vector3(0, up, 0) - (it.get("o", Vector3.ZERO) as Vector3)))
	mm.set_instance_custom_data(it.i, Color(it.c, it.r2, up, 1))

## Скорость воздуха у земли: логарифмический профиль, порывы и вихри, за бордюром — затишье
func _air(p: Vector3, h: float, w: Vector3) -> Vector3:
	var k := clampf(log(maxf(h, 0.01) / 0.0015) / log(10.0 / 0.0015), 0.18, 0.9); var a := Vector3(w.x, 0, w.z) * k; var U := a.length()
	var q := p * 0.31 + Vector3(_t * 0.7, 0, _t * 0.5); a += Vector3(sin(q.x * 2.1 + q.z * 1.3) + 0.5 * sin(q.z * 5.3 - _t * 2.1), 0, cos(q.z * 1.9 - q.x * 1.7) + 0.5 * sin(q.x * 4.7 + _t * 1.7)) * U * 0.33
	for v: Array in _near:      # след проехавшей машины
		var o: Vector3 = (v[0] as Vector3) - p; if absf(o.x) > 9.0 or absf(o.z) > 9.0: continue
		a += (v[1] as Vector3) * maxf(0.0, 1.0 - Vector2(o.x, o.z).length() / 8.0)
	return a

func _process(dt: float) -> void:
	step(minf(dt, 0.05))
func step(dt: float) -> void:
	_t += dt; var cam := get_viewport().get_camera_3d() if is_inside_tree() else null; var env = G.world.env_ctrl; if env == null: return
	var w: Vector3 = env.wind_now; var wet: float = env.ground_wet; var deep: float = env.snow_cover; var cp := cam.global_position if cam != null else Vector3(1e6, 0, 0)
	_fr = (_fr + 1) & 31
	if cp.y - T.height_at(cp.x, cp.z) > 45.0: return      # с высоты соринок не видно — физика не нужна
	_near.clear()
	for v in G.world.vehicles:      # только движущиеся машины рядом с камерой
		if not is_instance_valid(v) or not (v is RigidBody3D): continue
		var rb := v as RigidBody3D
		if rb.linear_velocity.length_squared() > 0.25 and absf(rb.global_position.x - cp.x) < 40.0 and absf(rb.global_position.z - cp.z) < 40.0: _near.append([rb.global_position, rb.linear_velocity * 0.55])
	_act_t -= dt
	if _act_t <= 0.0 or cp.distance_to(_act_at) > 10.0: _activate(cp)
	var todo: Array = awake; awake = []
	if todo.size() < LIVE:
		for j in range(_fr, act.size(), 32):
			var q: Dictionary = act[j]
			if absf(q.p.x - cp.x) < NEAR and absf(q.p.z - cp.z) < NEAR and q.h <= 0.0 and (q.u as Vector3).is_zero_approx(): todo.append(q)
	for it: Dictionary in todo:
		if deep > 0.03 or absf(it.p.x - cp.x) > NEAR + 4.0 or absf(it.p.z - cp.z) > NEAR + 4.0:      # под снегом и вдали лежит на месте
			if it.h > 0.0 or not (it.u as Vector3).is_zero_approx(): it.u = Vector3.ZERO; it.h = 0.0; _place(it)
			continue
		var K: Dictionary = KIND[it.k]
		var a := _air(it.p, it.h + K.r, w); var rel: Vector3 = a - it.u; var rv := rel.length(); var Fd: float = 0.5 * 1.2 * 1.1 * float(K.a) * rv; var g: float = float(K.m) * 9.81
		var L: float = 0.5 * 1.2 * float(K.a) * float(K.lift) * Vector2(rel.x, rel.z).length_squared() * (0.55 + 0.6 * sin(_t * 3.1 + it.c * 40.0)); var stick: float = 1.0 + 5.0 * smoothstep(0.25, 0.7, wet)
		if it.h <= 0.0 and it.u.length() < 0.02:
			if Fd * rv < float(K.mu) * maxf(g * stick - L, 0.0) and L < g * stick: it.u = Vector3.ZERO; continue
		var acc: Vector3 = rel * Fd / float(K.m); var damp := 1.0 / (1.0 + dt * Fd / float(K.m)); it.u = (it.u + a * dt * Fd / float(K.m)) * damp; it.u.y += dt * ((L - g) / float(K.m)) if it.h > 0.0 or L > g * stick else 0.0
		if it.h <= 0.0: var hv := Vector3(it.u.x, 0, it.u.z); var f: float = dt * float(K.mu) * maxf(g * stick - L, 0.0) / float(K.m) * 0.6; it.u -= hv.normalized() * minf(f, hv.length())
		it.u = it.u.limit_length(14.0); var n: Vector3 = it.p + it.u * dt; var now := TownGround.kind_at(it.p.x, it.p.z); var y1 := _floor(n.x, n.z); var up: float = y1 - (it.p.y + it.h)
		if up > 0.05:      # упёрся в камень: вдоль борта ещё скользит
			var nx: float = _floor(it.p.x + it.u.x * dt, it.p.z) - it.p.y; if nx > 0.05: it.u.x *= -0.12
			var nz: float = _floor(it.p.x, it.p.z + it.u.z * dt) - it.p.y; if nz > 0.05: it.u.z *= -0.12
			if nx <= 0.05 and nz <= 0.05: it.u.x *= -0.1; it.u.z *= -0.1
			n = it.p + it.u * dt; y1 = _floor(n.x, n.z)
		var alt: float = maxf(0.0, it.p.y + it.h + it.u.y * dt - y1); if alt <= 0.0 and it.u.y < 0.0: it.u.y = -it.u.y * 0.15 if it.u.y < -0.6 else 0.0
		n.y = y1; it.p = n; it.h = alt; var hs := Vector2(it.u.x, it.u.z).length()
		if hs > 0.05:
			var ax := Vector3(it.u.z, 0, -it.u.x) / hs; var sp: float = hs / maxf(float(K.r) * 1.6, 0.012) if it.h <= 0.002 else 5.0 + 9.0 * it.c; if it.k == "butt": var qx: Vector3 = (it.q as Basis).x; var turn := signf(qx.dot(ax)); ax = (qx * (turn if turn != 0.0 else 1.0)).lerp(ax, 0.25).normalized()
			it.q = (Basis(ax, clampf(sp * dt, 0.0, 0.9)) * (it.q as Basis)).orthonormalized()
		elif it.h <= 0.0 and it.k != "butt": it.q = _settle(it.q, dt)
		if it.has("home") and (it.p as Vector3).distance_to(it.home) > 25.0 and (it.p as Vector3).distance_to(cp) > 30.0: it.p = it.home; it.u = Vector3.ZERO; it.h = 0.0      # унесло далеко — вернулось на место
		if not it.has("home") and (not TownGround.zone(it.p.x, it.p.z) or (now == 0 and tg.R.lift_at(it.p.x, it.p.z) <= 0.0 and it.p.distance_to(cp) > 25.0)): var s := _spot(Vector2.INF); if s != Vector2.INF: it.p = Vector3(s.x, _floor(s.x, s.y), s.y); it.u = Vector3.ZERO; it.h = 0.0
		_place(it)
		if it.h > 0.0 or not (it.u as Vector3).is_zero_approx():
			if awake.size() < LIVE: awake.append(it)
			else: it.u = Vector3.ZERO; it.h = 0.0; _place(it)      # очередь полна: эта пока лежит
## Двигаются только предметы рядом с камерой: раскладка по клеткам, чтобы не перебирать всю территорию каждый кадр
const CELL := 32.0
const LIVE := 140          # столько соринок одновременно в движении — дальше такт дорожает
const NEAR := 26.0         # движение — только рядом: дальше соринка меньше трёх пикселей
var _near: Array = []
var cells := {}; var act: Array = []; var awake: Array = []; var _act_t := 0.0; var _act_at := Vector3.INF
func adopt(extra: Array) -> void:
	items.append_array(extra); cells.clear(); _act_t = 0.0
func _bucket(it: Dictionary) -> void:
	var k := Vector2i(floori(it.p.x / CELL), floori(it.p.z / CELL)); it["cell"] = k
	if not cells.has(k): cells[k] = []
	(cells[k] as Array).append(it)
func _activate(cp: Vector3) -> void:
	_act_t = 1.0; _act_at = cp
	if cells.is_empty():
		for it: Dictionary in items: _bucket(it)
	else:
		for it: Dictionary in act:
			if Vector2i(floori(it.p.x / CELL), floori(it.p.z / CELL)) != it.cell:
				(cells[it.cell] as Array).erase(it); _bucket(it)
	act = []
	if absf(cp.x) > 1e5: return
	var c := Vector2i(floori(cp.x / CELL), floori(cp.z / CELL))
	for i in range(-1, 2):
		for j in range(-1, 2):
			act.append_array(cells.get(c + Vector2i(i, j), []))

func _settle(q: Basis, dt: float) -> Basis:      # ложится плашмя
	var y := q.y; var t := Vector3.UP if y.y >= 0.0 else Vector3.DOWN; var ax := y.cross(t); if ax.length() < 0.02: return q
	return (Basis(ax.normalized(), minf(ax.length(), dt * 6.0)) * q).orthonormalized()
func state() -> Array: return items.filter(func(i): return not i.has("home")).map(func(i): return [i.p.x, i.p.z])
func restore(a: Array) -> void:
	for i in mini(a.size(), items.size()):
		items[i].p = Vector3(a[i][0], _floor(a[i][0], a[i][1]), a[i][1]); items[i].h = 0.0; items[i].u = Vector3.ZERO; _place(items[i])
	awake.clear(); cells.clear(); _act_t = 0.0
