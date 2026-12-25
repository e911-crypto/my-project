class_name Birds
extends Node3D
## Птицы: случайные пролёты по одной и стаями — по сезону, времени суток и погоде. Модели — tools/town/birds.py, взмах — shaders/bird.gdshader.
## Полёт считается: скорость относительно воздуха, снос ветром, крен из ускорения в повороте, стая держится соседями (расстояние, общий курс, сближение), журавли идут клином, орёл набирает высоту кругами.
## Скорости и частоты взмахов — по полевым измерениям птиц (порядок величин); число пролётов и состав стай — ОЦЕНКА.
## размах м, плечи, скорость м/с, взмахов в с, размах взмаха рад, высота от…до м, месяцы (0 — январь), промежуток в стае м, подъём крыльев рад, блеск, машет с…с, планирует с…с, складывает крылья
const KIND := {
	"rook": [0.92, 0.045, 12.5, 4.0, 0.62, 16.0, 70.0, [0,1,2,3,4,5,6,7,8,9,10,11], 3.2, 0.10, 0.9, 2.5, 7.0, 0.5, 1.6, 0.0],
	"eagle": [2.05, 0.085, 13.0, 2.3, 0.52, 55.0, 160.0, [2,3,4,5,6,7,8,9], 40.0, 0.10, 0.25, 1.2, 2.6, 9.0, 24.0, 0.0],
	"crane": [2.15, 0.085, 16.5, 2.6, 0.46, 170.0, 380.0, [2,3,8,9], 3.4, 0.03, 0.2, 9.0, 25.0, 1.2, 3.0, 0.0],
	"swallow": [0.335, 0.014, 10.5, 7.5, 0.85, 3.0, 20.0, [4,5,6,7,8], 5.0, 0.04, 0.8, 0.5, 1.3, 0.3, 0.9, 0.35],
	"pigeon": [0.67, 0.040, 16.0, 6.0, 0.80, 14.0, 45.0, [0,1,2,3,4,5,6,7,8,9,10,11], 1.7, 0.16, 0.3, 4.0, 11.0, 0.3, 1.0, 0.0],
	"starling": [0.385, 0.022, 17.0, 10.0, 0.72, 10.0, 55.0, [2,3,4,5,6,7,8,9], 1.5, 0.02, 0.7, 0.6, 1.1, 0.10, 0.22, 0.85]}
const MAX := 60
static var me: Birds
var T; var rng := RandomNumberGenerator.new(); var groups: Array = []; var next := 6.0; var _mm := {}; var _fr := 0

func setup(t) -> void:
	me = self; T = t; name = "Birds"; rng.randomize(); set_meta("rt", false)
	var sh: Shader = load("res://shaders/bird.gdshader")
	for k: String in KIND:
		var K: Array = KIND[k]; var path := "res://assets/models/birds/%s.glb" % k
		if not ResourceLoader.exists(path): continue
		var sc: Node = (load(path) as PackedScene).instantiate(); var src: Mesh = (sc.find_children("*", "MeshInstance3D", true, false)[0] as MeshInstance3D).mesh; sc.free()
		var m := ShaderMaterial.new(); m.shader = sh; m.set_shader_parameter("half_span", K[0] * 0.5); m.set_shader_parameter("xs", K[1]); m.set_shader_parameter("gloss", K[10])
		var mm := MultiMesh.new(); mm.transform_format = MultiMesh.TRANSFORM_3D; mm.use_custom_data = true; mm.mesh = src; mm.instance_count = MAX * 2; mm.visible_instance_count = 0
		var mi := MultiMeshInstance3D.new(); mi.multimesh = mm; mi.material_override = m; mi.name = k; mi.custom_aabb = AABB(Vector3(-3000, -300, -3000), Vector3(6000, 1500, 6000)); mi.visible = false; add_child(mi); _mm[k] = mi

## Можно ли сейчас летать: днём, без ливня, метели, густого тумана и бури
func fair() -> bool: var W := WeatherFront.me; var e = G.world.env_ctrl; return e.daylight > 0.22 and W.rain < 1.5 and W.snow < 0.9 and W.fog < 0.003 and W.now.length() < 14.0

func pick() -> Array:      # вид и число птиц — по месяцу и часу
	var m: int = G.date().month; var h := G.hour_f(); var L: Array = []; var w := 0.0
	for k: String in KIND:
		if not (KIND[k][7] as Array).has(m) or not _mm.has(k): continue
		var q := 1.0
		match k:
			"eagle": q = 0.8 if h > 9.5 and h < 18.0 else 0.0      # тёплые потоки есть только днём
			"crane": q = 1.6
			"rook": q = 2.4 if m < 2 or m > 9 else 1.2
			"swallow": q = 2.2
			"starling": q = 1.0
		L.append([k, q]); w += q
	var r := rng.randf() * w; var s: String = "rook"
	for q in L: r -= q[1]; if r <= 0.0: s = q[0]; break
	var one := rng.randf(); var n := 1
	match s:
		"rook": n = 1 if one < 0.35 else (rng.randi_range(2, 5) if one < 0.7 else rng.randi_range(8, 24)); if (m < 2 or m > 9) and h > 15.0 and one > 0.6: n = rng.randi_range(18, 45)      # зимой к вечеру летят на ночёвку
		"crane": n = rng.randi_range(11, 33)
		"swallow": n = rng.randi_range(1, 6)
		"pigeon": n = 1 if one < 0.2 else rng.randi_range(3, 14)
		"starling": n = 1 if one < 0.12 else rng.randi_range(14, 48)
		"eagle": n = 1 if one < 0.85 else 2
	return [s, n]

func _focus() -> Vector3:
	var c := get_viewport().get_camera_3d(); if c == null: return Vector3.ZERO
	var f := -c.global_basis.z; f.y = 0.0; return c.global_position + (f.normalized() if f.length() > 0.05 else Vector3.FORWARD) * rng.randf_range(25.0, 110.0)

## Новая стая: пройдёт над точкой at (примерно) курсом a (рад, по x к z)
func spawn(k: String, n: int, at: Vector3, a: float, back := 650.0) -> Dictionary:
	var K: Array = KIND[k]; var d := Vector3(cos(a), 0, sin(a)); var alt := rng.randf_range(K[5], K[6]); var o := at - d * back; var g := {"k": k, "n": n, "a": a, "a0": a, "alt": alt, "s": rng.randf() * 100.0, "t": 0.0, "at": at, "soar": 0, "ts": rng.randf_range(45.0, 110.0), "sgn": 1.0 if rng.randf() < 0.5 else -1.0, "P": PackedVector3Array(), "V": PackedVector3Array(), "F": PackedVector3Array(), "C": PackedFloat32Array(), "B": []}
	o.y = _gy(o) + alt; g.o = o; var sp: float = K[8]; var vee := k == "crane"; var arm := rng.randf_range(0.35, 0.65)
	for i in n:
		var q := Vector3.ZERO; var slot := Vector3.ZERO
		if vee and i > 0: var side := 1.0 if float(i) * arm - floorf(float(i) * arm) < arm else -1.0; var c := 0; for j in range(1, i): c += 1 if (1.0 if float(j) * arm - floorf(float(j) * arm) < arm else -1.0) == side else 0; slot = Vector3(-(c + 1) * sp * 0.95, rng.randf_range(-0.25, 0.25), side * (c + 1) * sp * 0.62); q = Vector3(d.x * slot.x - d.z * slot.z, slot.y, d.z * slot.x + d.x * slot.z)
		elif i > 0: var r := sp * 0.75 * pow(float(n), 0.42); q = Vector3(rng.randfn(0.0, r * 1.5), rng.randfn(0.0, r * 0.4), rng.randfn(0.0, r * 1.5))
		g.P.append(o + q); g.V.append(d * K[2]); g.F.append(Vector3.ZERO); g.C.append(0.0)
		g.B.append({"ph": rng.randf(), "f": K[3] * rng.randf_range(0.94, 1.06), "on": true, "tm": rng.randf_range(0.2, K[12]), "g": 1.0, "z": 0.0, "y": rng.randfn(0.0, 0.5) * sp, "slot": slot, "s": rng.randf() * 50.0, "sz": rng.randf_range(0.94, 1.05)})
	groups.append(g); return g

func _gy(p: Vector3) -> float: return T.height_at(clampf(p.x, -995.0, 995.0), clampf(p.z, -995.0, 995.0))
static func _town(p: Vector3) -> bool: return p.x > 95.0 and p.x < 425.0 and p.z > 50.0 and p.z < 265.0

func _process(dt: float) -> void:
	if T == null or G.world == null: return
	if G.fixed_dt > 0.0: dt = G.fixed_dt
	if G.paused: dt = 0.0
	dt = minf(dt, 0.1); next -= dt
	if next <= 0.0:
		next = 8.0 - log(maxf(rng.randf(), 0.001)) * 38.0
		if groups.size() < 3 and fair(): var q := pick(); spawn(q[0], q[1], _focus(), _course(q[0]))
	step(dt); _draw_all()

func _course(k: String) -> float:
	if k != "crane": return rng.randf() * TAU
	return (-PI / 2 + 0.35 if G.date().month < 6 else PI / 2 + 0.45) + rng.randfn(0.0, 0.18)      # весной на север, осенью на юго-запад

func step(dt: float) -> void:
	if dt <= 0.0: return
	_fr += 1; var c := get_viewport().get_camera_3d(); var eye := c.global_position if c != null else Vector3.ZERO; var wind: Vector3 = WeatherFront.me.now * 1.25
	for g: Dictionary in groups.duplicate():
		var K: Array = KIND[g.k]; var v: float = K[2]; g.t += dt; var n: int = g.n; var t: float = g.t
		# ведущая точка: куда стая хочет
		if g.k == "eagle":
			var R := 30.0; var to: Vector3 = g.at - g.o; to.y = 0.0
			if g.soar == 0:      # подлёт к потоку по касательной
				g.a = lerp_angle(g.a, atan2(to.z, to.x) - g.sgn * asin(clampf(R / maxf(to.length(), R), 0.0, 1.0)), minf(1.0, dt * 0.9))
				if to.length() < R * 1.15: g.soar = 1
			elif g.soar == 1:      # круги с набором высоты, поток сносит ветром
				g.a += g.sgn * v / R * dt * (1.0 + 0.08 * sin(t * 0.7)); g.alt += 1.5 * dt; g.at += wind * dt * 0.8; g.ts -= dt
				if g.ts <= 0.0: g.soar = 2; g.a0 = g.a
			else:
				g.a = g.a0 + 0.2 * sin(t * 0.09); g.alt = maxf(g.alt - 0.7 * dt, 45.0)
		elif g.k == "swallow": g.a = g.a0 + 1.5 * sin(t * 0.55 + g.s) + 0.8 * sin(t * 1.31 + g.s * 2.0)
		elif g.k == "crane": g.a = g.a0 + 0.06 * sin(t * 0.07 + g.s)
		else: g.a = g.a0 + 0.30 * sin(t * 0.21 + g.s) + 0.16 * sin(t * 0.53 + g.s * 1.7)
		var d := Vector3(cos(g.a), 0, sin(g.a)); g.o += (d * v + wind) * dt; var lift: float = g.alt * (1.0 + (0.45 * sin(t * 0.8 + g.s) if g.k == "swallow" else 0.12 * sin(t * 0.23 + g.s)))
		if _town(g.o): lift = maxf(lift, 15.0)
		g.o.y = lerpf(g.o.y, maxf(_gy(g.o), _gy(g.o + d * v * 3.0)) + lift, 1.0 - exp(-dt * 0.55)); var P: PackedVector3Array = g.P; var V: PackedVector3Array = g.V; var F: PackedVector3Array = g.F; var C: PackedFloat32Array = g.C; var sp: float = K[8]
		var mid := Vector3.ZERO; for p in P: mid += p
		mid /= n
		for i in n:
			var b: Dictionary = g.B[i]; var p := P[i]; var a := Vector3.ZERO
			if g.k == "crane": var s: Vector3 = b.slot; var w := Vector3(d.x * s.x - d.z * s.z, s.y + 0.35 * sin(t * 0.5 + b.s), d.z * s.x + d.x * s.z) + Vector3(sin(t * 0.31 + b.s), 0.0, cos(t * 0.27 + b.s)) * 0.45; a = (g.o + w - p) * 0.9 + (d * v + wind - V[i]) * 1.6
			else:
				if n > 1 and (i + _fr) % 3 == 0:      # соседи: каждая птица смотрит на ближайших раз в три кадра
					var f := Vector3.ZERO; var al := Vector3.ZERO; var na := 0
					for j in n:
						if j == i: continue
						var e := p - P[j]; var l := e.length_squared()
						if l < sp * sp: var q := sqrt(maxf(l, 0.01)); f += e / q * (sp - q) / sp * 9.0
						if l < sp * sp * 16.0: al += V[j]; na += 1
					if na > 0: f += (al / na - V[i]) * 0.9
					F[i] = f
				var own := Vector3(sin(t * 0.9 + b.s), 0.5 * sin(t * 1.1 + b.s * 1.3), cos(t * 0.8 + b.s * 0.7)) * (1.1 if g.k != "swallow" else 5.0)
				a = F[i] + (d * v + wind - V[i]) * 1.1 + (mid - p) * 0.10 * clampf(6.0 / v, 0.2, 1.0) + (g.o - p) * 0.16 + own; a.y += (g.o.y + b.y - p.y) * 0.5 - V[i].y * 0.6
			var low := _gy(p) + (13.0 if _town(p) else 1.6); if p.y < low + 3.0: a.y += (low + 3.0 - p.y) * 5.0
			a = a.limit_length(11.0 if K[0] < 1.0 else 5.0); V[i] += a * dt; var va := V[i] - wind; var sv := va.length(); if sv > 0.1: V[i] = wind + va / sv * clampf(sv, v * 0.72, v * 1.35)
			P[i] = p + V[i] * dt; va = V[i] - wind; var rh := Vector3(-va.z, 0, va.x).normalized(); C[i] = lerpf(C[i], clampf(atan(a.dot(rh) / 9.8), -1.05, 1.05), 1.0 - exp(-dt * 5.0))      # крен: подъёмная сила держит и вес, и поворот
			if g.k == "eagle" and g.soar == 1: C[i] = lerpf(C[i], g.sgn * atan(v * v / 30.0 / 9.8), 1.0 - exp(-dt * 2.0))
			b.tm -= dt
			if b.tm <= 0.0: b.on = not b.on; b.tm = rng.randf_range(K[11], K[12]) if b.on else rng.randf_range(K[13], K[14]) * (2.2 if g.k == "eagle" and g.soar == 1 else 1.0)
			var climb := clampf(V[i].y * 0.12, -0.25, 0.35); b.g = move_toward(b.g, 1.0 if b.on else 0.0, dt * (K[3] * 0.9)); b.z = move_toward(b.z, 0.0 if b.on else K[15], dt * K[3] * 1.4); b.ph = fposmod(b.ph + b.f * (1.0 + climb * 0.5) * dt * lerpf(0.35, 1.0, b.g), 1.0)
		g.P = P; g.V = V; g.F = F; g.C = C
		if (P[0] - eye).length() > 900.0 + g.alt and (P[0] - eye).dot(V[0]) > 0.0: groups.erase(g)

func _draw_all() -> void:
	var cnt := {}
	for g: Dictionary in groups:
		var mi: MultiMeshInstance3D = _mm.get(g.k); if mi == null: continue
		var K: Array = KIND[g.k]; var wind: Vector3 = WeatherFront.me.now * 1.25; var o: int = cnt.get(g.k, 0); var gr := clampf(g.t * 0.7, 0.01, 1.0)
		for i in g.n:
			if o >= MAX * 2: break
			var b: Dictionary = g.B[i]; var f: Vector3 = ((g.V[i] as Vector3) - wind).normalized(); if f.length_squared() < 0.5: f = Vector3.FORWARD
			var z := -f; var x := Vector3.UP.cross(z).normalized(); var y := z.cross(x); var bs := Basis(x, y, z).rotated(f, g.C[i]).scaled_local(Vector3.ONE * (b.sz * gr))
			mi.multimesh.set_instance_transform(o, Transform3D(bs, g.P[i])); mi.multimesh.set_instance_custom_data(o, Color(b.ph, K[4] * b.g * (0.85 + 0.15 * sin(g.t * 0.7 + b.s)), b.z, K[9] * (1.0 + 0.8 * (1.0 - b.g)))); o += 1
		cnt[g.k] = o
	for k: String in _mm: var mi: MultiMeshInstance3D = _mm[k]; var c: int = cnt.get(k, 0); mi.visible = c > 0; mi.multimesh.visible_instance_count = c

## Съёмка: стая вида k из n птиц над точкой p курсом a, уже летящая t секунд
func stage(k: String, n: int, p: Vector3, a: float, alt: float, t := 12.0) -> Dictionary:
	var g := spawn(k, n, p, a, KIND[k][2] * t); g.alt = alt; g.a0 = a; g.o.y = _gy(p) + alt; for i in n: var q: Vector3 = g.P[i]; q.y += g.o.y - q.y + g.B[i].y; g.P[i] = q
	for i in int(t * 30.0): step(1.0 / 30.0)
	var mid := Vector3.ZERO; for q: Vector3 in g.P: mid += q / float(n)
	var sh := Vector3(p.x, _gy(p) + alt, p.z) - mid; for i in n: g.P[i] = (g.P[i] as Vector3) + sh      # за время разгона стаю сносит ветром — возвращаем её в заданную точку
	g.o += sh; g.at += sh; _draw_all(); print("СТАЯ ", k, " ", n, " центр ", p, " высота ", _gy(p) + alt); return g
