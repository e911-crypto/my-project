class_name CatLife
extends Node3D
## Три кошки у столовой: толстый рыжий кот, чёрно-белая худощавая кошка, белый котёнок. Живут во дворе кухни, трижды в день повар выносит остатки.
## Каждая решает сама, чем заняться: голод, сон, игра, погода, шум. Днём больше спят, утром и вечером бродят; от дождя прячутся в домик и под козырёк, от машин и грома убегают; к повару выходят с поднятым хвостом.
## Скорости: шаг ≈ 0,7 м/с, рысь ≈ 1,8 м/с, бегство до 6 м/с; спят 12–16 ч в сутки ([Cat](https://en.wikipedia.org/wiki/Cat)). Остальное — ОЦЕНКА.
static var me: CatLife; static var saved := {}
const DOOR := Vector3(233.51, 0, 174.2)           # служебная дверь кухни
const WALL := Rect2(217.45, 161.45, 21.1, 13.15)   # столовая с запасом на тело
const ROAM := Rect2(214.4, 156.5, 26.5, 29.0)
const CORN := [Vector2(216.4, 175.7), Vector2(216.4, 160.6), Vector2(239.7, 160.6), Vector2(239.7, 175.7)]
const BOWLS := [Vector2(235.55, 174.62), Vector2(236.15, 174.62), Vector2(236.68, 174.62)]      # у каждой своя миска
const WATER := Vector2(237.25, 174.66)
const HUT := Vector2(238.05, 175.35)
const FEED := [8.35, 13.75, 19.75]                   # после завтрака, обеда и ужина
const KINDS := {"ryzhiy": {"r": 0.24, "bold": 0.95, "lazy": 0.85, "play": 0.10, "v": 0.55}, "ryaba": {"r": 0.18, "bold": 0.45, "lazy": 0.45, "play": 0.25, "v": 0.72}, "kotenok": {"r": 0.12, "bold": 0.25, "lazy": 0.40, "play": 0.95, "v": 0.48}}
var cats: Array = []; var food := [0.0, 0.0, 0.0]; var _heap: Array = []; var _last_feed := -1.0; var _cook = null; var _feeding := false; var rng := RandomNumberGenerator.new(); var _cars_t := 0.0; var _threat := Vector4(0, 0, 0, 0); var hold := false

func setup() -> void:
	me = self; name = "CatLife"; rng.seed = 505; _build()
	for n: String in ["ryzhiy", "ryaba", "kotenok"]:
		var b := CatBody.new().setup(n); add_child(b); b.ground = _gy; b.frozen = true; var i := cats.size()
		cats.append({"n": n, "b": b, "k": KINDS[n], "i": i, "do": "", "t": 0.0, "path": [], "v": 0.0, "hunger": rng.randf_range(0.2, 0.6), "tired": rng.randf_range(0.2, 0.7), "wet": 0.0, "fear": 0.0, "goal": "", "vy": 0.0, "h": 0.0, "with": null})
		var p := _spot(cats[i]); _put(cats[i], p, rng.randf() * TAU); _begin(cats[i], ["loaf", "sit", "sit"][i], rng.randf_range(20, 60))
	if not saved.is_empty(): from_dict(saved); saved = {}
func _gy(x: float, z: float) -> float:
	var W = G.world; if W == null: return 0.0
	return W.ground_at(x, z) if W.get("roads") != null else W.terrain.height_at(x, z)
func _put(c: Dictionary, p: Vector2, yaw: float) -> void: c.b.position = Vector3(p.x, _gy(p.x, p.y), p.y); c.b.rotation.y = yaw; c.path = []
func _v(x: float, z: float) -> Vector3: return Vector3(x, _gy(x, z), z)
func _p2(c: Dictionary) -> Vector2: return Vector2(c.b.position.x, c.b.position.z)

# ---------- миски и домик ----------
func _build() -> void:
	var st := _mt(Color(0.62, 0.63, 0.64), 0.32, 0.9); var pl := _mt(Color(0.16, 0.30, 0.52), 0.42); var ln := _mt(Color(0.13, 0.12, 0.11), 0.9); var wt := _mt(Color(0.02, 0.03, 0.03), 0.03); var pw := _mt(Color(0.52, 0.38, 0.23), 0.82); var rf := _mt(Color(0.09, 0.09, 0.10), 0.95)
	for i in 4:
		var q: Vector2 = BOWLS[i] if i < 3 else WATER; var o := Vector3(q.x, _gy(q.x, q.y), q.y); var R := 0.095 if i != 2 else 0.075; var bowl := _lathe([[0.0, 0.004], [R * 0.86, 0.004], [R * 0.95, 0.0], [R, 0.008], [R * 0.97, 0.040], [R * 1.05, 0.044], [R * 1.05, 0.047], [R * 0.95, 0.047], [R * 0.86, 0.014], [0.0, 0.012]], st if i != 1 else pl); bowl.position = o; add_child(bowl)
		if i < 3: var hp := _heap_mesh(i); hp.position = o + Vector3(0, 0.013, 0); add_child(hp); _heap.append(hp); hp.visible = false
		else: var w := _lathe([[0.0, 0.034], [R * 0.93, 0.034]], wt); w.position = o; add_child(w)
	# утеплённый домик из фанеры: щели, рубероид на крыше, внутри старая куртка
	var y := _gy(HUT.x, HUT.y); var k := Kit.new(); var o := Vector3(HUT.x, y, HUT.y); var bx := func(m: Material, s: Vector3, p: Vector3, r := Vector3.ZERO) -> void: k.box(m, s, o + p, r)
	bx.call(pw, Vector3(0.62, 0.018, 0.92), Vector3(0, 0.069, 0)); for sx: float in [-0.24, 0.24]: bx.call(pw, Vector3(0.05, 0.06, 0.92), Vector3(sx, 0.03, 0))
	bx.call(pw, Vector3(0.018, 0.40, 0.92), Vector3(0.301, 0.278, 0)); for sz: float in [-0.451, 0.451]: bx.call(pw, Vector3(0.585, 0.40, 0.018), Vector3(0, 0.278, sz))
	bx.call(pw, Vector3(0.018, 0.40, 0.34), Vector3(-0.301, 0.278, -0.29)); bx.call(pw, Vector3(0.018, 0.40, 0.30), Vector3(-0.301, 0.278, 0.31)); bx.call(pw, Vector3(0.018, 0.12, 0.28), Vector3(-0.301, 0.418, 0.02)); bx.call(pw, Vector3(0.018, 0.05, 0.28), Vector3(-0.301, 0.103, 0.02))
	bx.call(pw, Vector3(0.74, 0.018, 1.04), Vector3(0.0, 0.503, 0), Vector3(0, 0, 0.10)); bx.call(rf, Vector3(0.76, 0.005, 1.06), Vector3(0.0, 0.5145, 0), Vector3(0, 0, 0.10)); bx.call(ln, Vector3(0.54, 0.045, 0.82), Vector3(0, 0.10, 0)); k.build(self)
	var sb := StaticBody3D.new(); sb.collision_layer = 2; sb.collision_mask = 0; add_child(sb); var cs := CollisionShape3D.new(); var bs := BoxShape3D.new(); bs.size = Vector3(0.62, 0.52, 0.92); cs.shape = bs; cs.position = o + Vector3(0, 0.26, 0); sb.add_child(cs)
static func _mt(c: Color, r: float, m := 0.0) -> StandardMaterial3D: var x := StandardMaterial3D.new(); x.albedo_color = c; x.roughness = r; x.metallic = m; return x
static func _lathe(pr: Array, m: Material) -> MeshInstance3D:
	var s := SurfaceTool.new(); s.begin(Mesh.PRIMITIVE_TRIANGLES); s.set_smooth_group(0); var n := 48
	for i in pr.size() - 1:
		for j in n:
			var a := TAU * j / n; var b := TAU * (j + 1) / n; var p := func(k: int, t: float) -> Vector3: return Vector3(cos(t) * pr[k][0], pr[k][1], sin(t) * pr[k][0])
			for v: Vector3 in [p.call(i, a), p.call(i + 1, a), p.call(i + 1, b), p.call(i, a), p.call(i + 1, b), p.call(i, b)]: s.add_vertex(v)
	s.index(); s.generate_normals(); var mi := MeshInstance3D.new(); mi.mesh = s.commit(); var mm := m.duplicate() as StandardMaterial3D; mm.cull_mode = BaseMaterial3D.CULL_DISABLED; mi.material_override = mm; mi.visibility_range_end = 60.0; return mi
## Остатки: каша с кусочками мяса — горка из мелких комков
func _heap_mesh(i: int) -> MultiMeshInstance3D:
	var mm := MultiMesh.new(); mm.transform_format = MultiMesh.TRANSFORM_3D; mm.use_colors = true; var sp := SphereMesh.new(); sp.radius = 0.5; sp.height = 1.0; sp.radial_segments = 9; sp.rings = 5; mm.mesh = sp; mm.instance_count = 260; var R := 0.072 if i != 2 else 0.056
	for j in 260:
		var a := rng.randf() * TAU; var r := R * sqrt(rng.randf()); var h := 0.030 * (1.0 - pow(r / R, 2.0)) * rng.randf_range(0.5, 1.0); var meat := rng.randf() < 0.16; var s := rng.randf_range(0.010, 0.019) if meat else rng.randf_range(0.0045, 0.008); var B := Basis.from_euler(Vector3(rng.randf(), rng.randf(), rng.randf()) * TAU).scaled(Vector3(1.0, 0.7, 1.4) * s); mm.set_instance_transform(j, Transform3D(B, Vector3(cos(a) * r, h, sin(a) * r))); var c := Color(0.27, 0.13, 0.075) if meat else (Color(0.62, 0.47, 0.30) if rng.randf() < 0.8 else Color(0.66, 0.30, 0.08)); mm.set_instance_color(j, c * rng.randf_range(0.8, 1.1))
	var m := StandardMaterial3D.new(); m.vertex_color_use_as_albedo = true; m.roughness = 0.42; var mi := MultiMeshInstance3D.new(); mi.multimesh = mm; mi.material_override = m; mi.visibility_range_end = 40.0; return mi
func _food_up() -> void:
	for i in 3: _heap[i].visible = food[i] > 0.02; _heap[i].multimesh.visible_instance_count = int(260 * clampf(food[i], 0.0, 1.0))

# ---------- куда пойти ----------
func _rainy() -> bool: return WeatherFront.me != null and (WeatherFront.me.rain > 0.15 or WeatherFront.me.snow > 0.8)
func _temp() -> float: return float(G.world.env_ctrl.temp) if G.world and G.world.get("env_ctrl") else 18.0
func _spot(c: Dictionary) -> Vector2:
	var L: Array
	if _rainy(): L = [HUT + Vector2(0.0, 0.0), Vector2(234.6, 174.95), Vector2(232.3, 174.95)]; return L[mini(c.i, 2)] if c.n != "kotenok" else L[0]      # домик — котёнку, взрослые жмутся к стене под козырьком
	var sun: bool = G.world.env_ctrl.sun.light_energy > 0.3 if G.world and G.world.get("env_ctrl") else true
	if _temp() > 27.0: L = [Vector2(221.5, 161.0), Vector2(233.6, 160.9), Vector2(216.7, 163.2), Vector2(226.8, 160.7)]      # в жару — в тень северной стены
	elif sun and _temp() < 27.0: L = [Vector2(230.8, 175.25), Vector2(228.0, 175.3), Vector2(224.6, 175.4), Vector2(234.9, 176.4), Vector2(220.4, 176.0), Vector2(236.6, 177.3)]      # на солнце у тёплой стены
	else: L = [Vector2(232.0, 175.1), Vector2(236.9, 176.4), Vector2(229.4, 175.2)]
	for i in 6:
		var p: Vector2 = L[rng.randi() % L.size()] + Vector2(rng.randf_range(-0.4, 0.4), rng.randf_range(-0.05, 0.35)); var ok := true
		for q in cats: if q != c and _p2(q).distance_to(p) < 0.7: ok = false
		if ok and not WALL.has_point(p): return p
	return L[0]
func _hits(a: Vector2, b: Vector2) -> bool:      # отрезок задевает здание
	for i in 25: if WALL.has_point(a.lerp(b, i / 24.0)): return true
	return false
func _route(a: Vector2, b: Vector2) -> Array:
	if not _hits(a, b): return [b]
	var best: Array = []; var bl := 1e9
	for s in 4:
		if _hits(a, CORN[s]): continue
		for dir: int in [1, -1]:
			var pts: Array = [CORN[s]]; var k := s; var L := a.distance_to(CORN[s])
			for n in 3:
				if not _hits(CORN[k], b): break
				var k2 := posmod(k + dir, 4); L += (CORN[k] as Vector2).distance_to(CORN[k2]); k = k2; pts.append(CORN[k])
			if _hits(CORN[k], b): continue
			L += (CORN[k] as Vector2).distance_to(b); if L < bl: bl = L; best = pts + [b]
	return best if not best.is_empty() else [b]
func _go(c: Dictionary, p: Vector2, then_: String, t: float, fast := 0.0) -> void: c.path = _route(_p2(c), p); c.goal = then_; c.t = t; c.do = "go"; c.fast = fast
func _begin(c: Dictionary, d: String, t: float) -> void: c.do = d; c.t = t; c.path = []; c.st = 0.0

# ---------- выбор занятия ----------
func _choose(c: Dictionary) -> void:
	var h := G.hour_f(); var act := 0.25 + 0.75 * maxf(exp(-pow((h - 7.0) / 2.2, 2.0)), exp(-pow((h - 19.5) / 2.6, 2.0))); var k: Dictionary = c.k; var W := {}      # активнее всего — на рассвете и закате
	var bw: int = c.i if food[c.i] > 0.04 else (food.find(food.max()) if food.max() > 0.04 else -1); var pre := false
	for f: float in FEED: if h > f - 0.22 and h < f: pre = true
	if bw >= 0 and c.hunger > 0.12: _go(c, _at_bowl(c, BOWLS[bw]), "eat", rng.randf_range(50, 110), 1.2 if c.hunger > 0.5 else 0.0); c.bowl = bw; return
	if pre and c.hunger > 0.3 and not _rainy(): _go(c, Vector2(DOOR.x + [-1.3, 1.25, 0.2][c.i], 175.9 + 0.3 * c.i), "wait", 60.0); return      # знают час кормёжки
	if _rainy():
		if _p2(c).distance_to(_spot(c)) < 0.6: _begin(c, "curl" if rng.randf() < 0.5 else "loaf", rng.randf_range(200, 700))
		else: _go(c, _spot(c), "curl" if rng.randf() < 0.5 else "loaf", rng.randf_range(200, 700), 1.6)
		return
	W["curl"] = 1.4 * c.tired * k.lazy + 0.6 * (1.0 - act); W["loaf"] = 0.8 * k.lazy + 0.3 * c.tired; W["sit"] = 0.55; W["groom"] = 0.50; W["stroll"] = 0.75 * act * (1.2 - 0.7 * k.lazy); W["stretch"] = 0.12; W["drink"] = 0.10; W["play"] = 1.1 * k.play * (1.0 - c.tired) * (0.4 + act); W["rub"] = 0.10 if c.n != "kotenok" else 0.25
	var s := 0.0; for x in W.values(): s += x
	var r := rng.randf() * s; var d := "sit"
	for x: String in W: r -= W[x]; if r <= 0.0: d = x; break
	match d:
		"curl", "loaf": _go(c, _spot(c), d, rng.randf_range(240, 1500) if d == "curl" else rng.randf_range(90, 500))
		"stroll":
			var p := Vector2(rng.randf_range(ROAM.position.x, ROAM.end.x), rng.randf_range(ROAM.position.y, ROAM.end.y))
			if WALL.has_point(p): p = CORN[rng.randi() % 4]
			_go(c, p, "sit", rng.randf_range(10, 60))
		"drink": _go(c, _at_bowl(c, WATER), "drink", rng.randf_range(10, 25))
		"play": c.with = cats[0] if rng.randf() < 0.6 and c.i != 0 else null; var q: Vector2 = _p2(c.with) if c.with else _p2(c) + Vector2.from_angle(rng.randf() * TAU) * 2.0; c.prey = q; _go(c, q + (_p2(c) - q).normalized() * 1.3, "stalk", rng.randf_range(2.0, 4.5))
		"rub": var o: Dictionary = cats[(c.i + 1 + rng.randi() % 2) % 3]; c.with = o; _go(c, _p2(o) + Vector2(0.28, 0.0).rotated(rng.randf() * TAU), "sit", rng.randf_range(20, 90))
		_: _begin(c, d, rng.randf_range(20, 90) if d != "stretch" else 3.4)
func _at_bowl(c: Dictionary, b: Vector2) -> Vector2: return b + Vector2(0, 0.245 * float(c.b.K) + 0.03)

# ---------- ход времени ----------
func _process(dt: float) -> void:
	if hold: return
	if G.fixed_dt > 0.0: dt = G.fixed_dt
	dt = minf(dt, 0.1); _feed_clock(); _cars_t -= dt
	if _cars_t <= 0.0: _cars_t = 0.4; _look_for_threat()
	for c in cats: _step(c, dt)
func _look_for_threat() -> void:
	_threat = Vector4.ZERO; var w = G.world; if w == null: return
	for v in w.vehicles:
		if not is_instance_valid(v) or not (v is RigidBody3D or v is CharacterBody3D or v is Node3D): continue
		var sp: float = v.linear_velocity.length() if v is RigidBody3D else (v.velocity.length() if v is CharacterBody3D else 0.0); var p: Vector3 = v.global_position; var d := Vector2(p.x - 228.0, p.z - 172.0).length()
		if sp > 1.5 and d < 30.0: _threat = Vector4(p.x, p.z, 9.0, 1.0)
	if WeatherFront.me and WeatherFront.me.flash > 0.5: _threat = Vector4(228, 168, 100, 0.8)
func _scare(c: Dictionary, from: Vector2, k: float) -> void:
	if c.do == "go" and c.get("fast", 0.0) > 3.0 or c.do == "hide": return
	c.fear = k; var away := (_p2(c) - from).normalized(); var p := HUT if c.n == "kotenok" else (_p2(c) + away * 6.0).clamp(ROAM.position, ROAM.end); if WALL.has_point(p): p = CORN[2]
	_go(c, p, "hide", rng.randf_range(20, 60), 4.6 if c.n != "ryzhiy" else 3.2)
func _step(c: Dictionary, dt: float) -> void:
	var b: CatBody = c.b; var k: Dictionary = c.k; var p := _p2(c); var sim := dt * maxf(1.0, float(G.get("time_scale") if G.get("time_scale") != null else 1.0)); c.hunger = minf(1.0, c.hunger + sim / 21600.0); c.tired = clampf(c.tired + sim * (-1.0 / 5400.0 if c.do in ["curl", "loaf"] else 1.0 / 9000.0), 0.0, 1.0); c.fear = maxf(0.0, c.fear - dt / 25.0)
	if _threat.w > 0.0 and p.distance_to(Vector2(_threat.x, _threat.y)) < _threat.z * (1.3 - k.bold * 0.6) and c.fear < 0.3: _scare(c, Vector2(_threat.x, _threat.y), _threat.w)
	var T := {"sit": 0.0, "loaf": 0.0, "curl": 0.0, "eat": 0.0, "groom": 0.0, "stretch": 0.0, "crouch": 0.0, "wiggle": 0.0, "tail_up": 0.0, "mouth": 0.0}; var al := 0.35; var sw := 0.06; var want := 0.0; b.free_look = true
	match c.do:
		"go":
			if c.path.is_empty(): _begin(c, c.goal, c.t)
			else:
				var q: Vector2 = c.path[0]; var d := q - p; var L := d.length(); var last: bool = c.path.size() == 1; var vm: float = c.get("fast", 0.0); vm = vm if vm > 0.0 else k.v; var yaw := atan2(d.x, d.y); var e := angle_difference(b.rotation.y, yaw); var mw := lerpf(2.8, 5.5, clampf(vm / 4.0, 0.0, 1.0)); var w := clampf(e * 4.5, -mw, mw); b.rotation.y += w * dt; b.turn = lerpf(b.turn, w, dt * 8.0); want = vm * clampf(1.15 - absf(e) * 0.8, 0.10, 1.0) * (clampf(L / (0.30 + 0.25 * vm), 0.18, 1.0) if last else 1.0); al = 0.45 + 0.4 * c.fear; T.tail_up = 0.75 if c.goal in ["wait", "eat"] and c.fear < 0.1 else (0.35 if c.n == "kotenok" else 0.12)
				if L < (0.035 if last else 0.35): c.path.pop_front()
				if c.goal == "stalk": T.crouch = 0.45 * smoothstep(3.0, 1.5, p.distance_to(c.prey)); al = 1.0
		"eat", "drink":
			var bw: Vector2 = BOWLS[c.get("bowl", c.i)] if c.do == "eat" else WATER; b.rotation.y = lerp_angle(b.rotation.y, atan2(bw.x - p.x, bw.y - p.y), minf(1.0, dt * 5.0)); T.eat = 1.0; al = 0.2
			if c.do == "eat": var bi: int = c.get("bowl", c.i); food[bi] = maxf(0.0, food[bi] - dt / 95.0 * (1.2 if c.n == "ryzhiy" else 0.8)); c.hunger = maxf(0.0, c.hunger - dt / 80.0); _food_up(); if food[bi] <= 0.0 or c.hunger <= 0.02: c.t = 0.0; c.after = "groom"      # после еды кошки умываются
		"wait": T.sit = 1.0 if c.n != "kotenok" else 0.0; T.tail_up = 0.9 if c.n == "kotenok" or _cook != null else 0.0; b.rotation.y = lerp_angle(b.rotation.y, atan2(DOOR.x - p.x, 173.9 - p.y), dt * 2.5); al = 0.8; b.free_look = false; b.look = Vector2(0, 0.22); if _cook != null: T.sit = 0.0
		"sit": T.sit = 1.0; al = 0.5; sw = 0.10
		"groom": T.sit = 1.0; T.groom = 1.0; al = 0.1
		"loaf": T.loaf = 1.0; b.tuck = 1.0 if c.n != "ryaba" else 0.0; al = 0.15; sw = 0.04
		"curl": T.curl = 1.0; al = 0.0; sw = 0.0
		"hide": T.loaf = 1.0; b.tuck = 0.0; al = 1.0
		"stretch": var u: float = c.get("st", 0.0) / 3.4; T.stretch = sin(clampf(u, 0.0, 1.0) * PI); T.mouth = 0.9 * exp(-pow((u - 0.5) / 0.16, 2.0)); T.tail_up = 0.5
		"stalk":
			if c.with: c.prey = _p2(c.with)
			T.crouch = 1.0; al = 1.0; sw = 0.35; T.wiggle = 1.0 if c.t < 1.3 else 0.0; b.rotation.y = lerp_angle(b.rotation.y, atan2(c.prey.x - p.x, c.prey.y - p.y), dt * 6.0); b.free_look = false; b.look = Vector2.ZERO
			if c.t <= dt: var J: Vector2 = c.prey - p; c.do = "leap"; c.t = 0.42; c.vy = 9.81 * 0.21; c.jv = J.normalized() * minf(J.length() * 0.8, 1.4) / 0.42; b.air = 0.6
		"leap":      # баллистический прыжок: толчок задними лапами, приземление на передние
			al = 1.0; b.air = move_toward(b.air, 1.0 if c.t > 0.10 else 0.0, dt * 9.0); c.vy -= 9.81 * dt; c.h = maxf(0.0, c.h + c.vy * dt); b.position.x += c.jv.x * dt; b.position.z += c.jv.y * dt; b.rotation.x = -0.35 * clampf(c.vy / 2.0, -1.0, 1.0)
			if c.t <= dt: c.h = 0.0; b.air = 0.0; b.rotation.x = 0.0; if c.with and c.with.do in ["curl", "loaf", "sit"]: _begin(c.with, "sit", rng.randf_range(4, 12)); c.with.b.ears_back = 1.0
			if c.t <= dt: _go(c, p + Vector2.from_angle(rng.randf() * TAU) * rng.randf_range(1.0, 3.0), "sit", rng.randf_range(4, 14), 2.0)
	if c.do != "go": b.turn = lerpf(b.turn, 0.0, dt * 6.0); c.st = c.get("st", 0.0) + dt; if c.do != "wait" or _cook == null: c.t -= dt * (1.0 if c.do in ["eat", "leap", "stalk", "stretch", "drink"] else maxf(1.0, minf(sim / dt, 20.0)))
	var acc := 5.0 if want > 2.0 else 1.8; c.v = move_toward(c.v, want, acc * dt); b.speed = c.v
	if c.do == "go" and c.v > 0.0:
		var f := Vector2(sin(b.rotation.y), cos(b.rotation.y)); var n: Vector2 = p + f * float(c.v) * dt
		for o in cats:      # обходят друг друга
			if o == c: continue
			var g: Vector2 = n - _p2(o); var r: float = k.r + o.k.r; if g.length() < r and c.with != o: n += g.normalized() * (r - g.length()) * minf(1.0, dt * 6.0)
		if WALL.has_point(n) : n = p
		b.position.x = n.x; b.position.z = n.y
	b.position.y = _gy(b.position.x, b.position.z) + c.h
	if c.do != "go" and c.do != "leap" and c.t <= 0.0:
		var a: String = c.get("after", ""); c.after = ""
		if a != "": _begin(c, a, rng.randf_range(40, 110))
		elif c.do == "curl" or c.do == "loaf": _begin(c, "stretch", 3.4)      # проснулась — потянулась
		else: _choose(c)
	for q: String in T: b.set(q, move_toward(b.get(q), T[q], dt * (2.6 if q in ["crouch", "stretch", "mouth", "wiggle"] else (0.55 if q == "curl" else 1.1))))
	b.alert = lerpf(b.alert, maxf(al, c.fear), dt * 3.0); b.swish = lerpf(b.swish, sw, dt * 2.0); b.ears_back = move_toward(b.ears_back, 0.8 * c.fear if c.do == "hide" else 0.0, dt * 1.5)
	c.wet = clampf(c.wet + dt * (WeatherFront.me.rain / 90.0 if WeatherFront.me and not (p.distance_to(HUT) < 0.4 or absf(p.y - 175.0) < 0.35) else 0.0) - dt / 400.0, 0.0, 1.0); if b.coat and b.coat.mat: b.coat.mat.set_shader_parameter("wet", c.wet)
	var day: float = clampf(G.world.env_ctrl.sun.light_energy, 0.0, 1.0) if G.world and G.world.get("env_ctrl") else 1.0; b.pupil = lerpf(0.95, 0.12, sqrt(day)); b.squint = 0.35 * day if c.do in ["loaf", "sit"] and al < 0.4 else 0.0
	b.step(dt)

# ---------- кормёжка ----------
func _feed_clock() -> void:
	if _feeding: return
	var h := G.hour_f(); var d := floorf(G.minutes / 1440.0) if G.get("minutes") != null else 0.0
	for f: float in FEED: if h >= f and h < f + 0.5 and _last_feed != d * 100.0 + f: _last_feed = d * 100.0 + f; _feed()
func _feed() -> void:
	_feeding = true; var pool: Array = G.staff.people.filter(func(q): return q.dept == "canteen" and str(q.name) != "Булбул"); if pool.is_empty(): food = [1.0, 1.0, 1.0]; _food_up(); _feeding = false; return
	var w = Warehouse.Worker.new(pool[rng.randi() % pool.size()], Color(0.96, 0.96, 0.97), Color(0.96, 0.96, 0.97)); add_child(w); w.position = Vector3(DOOR.x, _gy(DOOR.x, 174.6), 174.6); w.rotation.y = 0.0; _cook = w; w.hold(_pan())
	for c in cats: c.hunger = maxf(c.hunger, 0.45); c.do = "wait"; c.path = []; _go(c, Vector2(DOOR.x + [1.0, 1.9, 1.5][c.i], 176.3 + 0.25 * c.i), "wait", 90.0, 1.7)
	await w.walk_to(_v(DOOR.x + 0.4, 175.6)); await w.walk_to(_v(BOWLS[1].x, 175.25)); await w.turn_to(PI); await w.work(5.0)
	for i in 3: food[i] = rng.randf_range(0.8, 1.0)
	_food_up(); w.hold(null); for c in cats: _choose(c)
	await w.walk_to(_v(DOOR.x + 0.6, 176.2)); await w.turn_to(PI * 0.75); await get_tree().create_timer(rng.randf_range(12, 30), false).timeout; await w.walk_to(_v(DOOR.x, 174.7)); w.queue_free(); _cook = null; _feeding = false
static func _pan() -> Mesh: return (_lathe([[0.0, 0.0], [0.13, 0.0], [0.14, 0.01], [0.145, 0.10], [0.152, 0.105], [0.14, 0.105], [0.132, 0.012], [0.0, 0.010]], _mt(Color(0.62, 0.63, 0.64), 0.35, 0.9))).mesh

## Для съёмки: cat,имя,поза,x,z,курс рад
func pose(n: String, d: String, x: float, z: float, yaw: float) -> void:
	hold = true
	for c in cats:
		if c.n != n: continue
		_put(c, Vector2(x, z), yaw); var b: CatBody = c.b; for q: String in ["sit", "loaf", "curl", "eat", "groom", "stretch", "crouch", "tail_up", "air", "wiggle", "mouth"]: b.set(q, 0.0)
		b.speed = 0.0; c.do = d; b.free_look = false; b.look = Vector2(rng.randf_range(-0.25, 0.25), 0.05); b.pupil = 0.18
		match d:
			"walk": b.speed = 0.6 * sqrt(b.K); b.tail_up = 0.2
			"tailup": b.speed = 0.5 * sqrt(b.K); b.tail_up = 1.0
			"groom": b.sit = 1.0; b.groom = 1.0
			"eat": b.eat = 1.0; food = [0.9, 0.7, 0.8]; _food_up()
			"stand": pass
			_: b.set(d, 1.0)
		for i in 150: b._bl = 9.0; b.step(1.0 / 60.0)
func to_dict() -> Dictionary: return {"food": food, "last": _last_feed, "cats": cats.map(func(c): return [c.n, c.b.position.x, c.b.position.z, c.b.rotation.y, c.hunger, c.tired])}
func from_dict(d: Dictionary) -> void:
	food = d.get("food", food); _last_feed = d.get("last", -1.0); _food_up()
	for q: Array in d.get("cats", []): for c in cats: if c.n == q[0]: _put(c, Vector2(q[1], q[2]), q[3]); c.hunger = q[4]; c.tired = q[5]; _begin(c, "sit", 20.0)
