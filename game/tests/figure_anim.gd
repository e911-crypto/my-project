extends Node3D
## СТЕНД АНИМАЦИИ: фигура со скелетом (FigureRig) под открытым небом — проверка движений и физики волос.
## Запись ролика: godot --path game --write-movie out.avi --fixed-fps 60 res://tests/figure_anim.tscn -- --anim=jump --view=front --secs=6
##   --anim=jump|bend|walk|run|idle   --view=front|back|side|face   --wind=x,y,z (м/с)   --seq=jump:5.4,bend:4,... (несколько движений подряд)
##   --shot=путь.png --at=1.1 — один кадр в заданный момент вместо ролика

var args := {}
var rig: FigureRig
var seq: Array = []
var t := 0.0
var follow: Camera3D = null

func _ready() -> void:
	for a in OS.get_cmdline_user_args():
		var kv := a.trim_prefix("--").split("="); args[kv[0]] = kv[1] if kv.size() > 1 else "1"
	var view := String(args.get("view", "front"))
	# солнце — со стороны камеры: спереди при виде спереди, сзади при виде сзади (освещена та сторона, на которую смотрим)
	var az := {"front": 22.0, "face": 22.0, "back": 202.0, "faceback": 202.0, "side": 70.0}
	FigureView.make_stage(self, float(args.get("sunaz", az.get(view, 22.0))), float(args.get("sunel", 44.0)))
	rig = FigureRig.new(); add_child(rig)
	if args.has("nohairwind"): rig.hair_on = false
	if args.has("ikdbg"): rig.contact_dbg = true
	if args.has("nocol"): rig.hair.cols.clear()
	if args.has("hairdbg"): rig.hair.dbg = true
	for kv2 in ["stiff_root", "stiff_tip", "damping", "limit_root", "limit_tip", "wind_gain"]:
		if args.has(kv2): rig.hair.set(kv2, float(args[kv2]))
	if args.has("wind"): var w := String(args["wind"]).split_floats(","); rig.wind = Vector3(w[0], w[1], w[2])
	if args.has("seq"):
		for part in String(args["seq"]).split(","): var pv := part.split(":"); seq.append([pv[0], float(pv[1])])
	else: seq.append([String(args.get("anim", "jump")), float(args.get("secs", 5.4))])
	rig.play(seq[0][0])
	if String(seq[0][0]).begins_with("sit"):
		if seq[0][0] == "sit_sign": rig.desk_z = 0.38
		var ch: Node3D = (load("res://assets/models/props/dispatch_chair.glb") as PackedScene).instantiate(); add_child(ch)
		var desk := MeshInstance3D.new(); var bm := BoxMesh.new(); bm.size = Vector3(2.4, 0.03, 0.85); desk.mesh = bm; add_child(desk); desk.position = Vector3(0, rig.desk_y - 0.015, rig.desk_z + 0.425)
		var dm := StandardMaterial3D.new(); dm.albedo_color = Color(0.05, 0.05, 0.06); dm.roughness = 0.5; desk.material_override = dm
		var pan := MeshInstance3D.new(); var pm := BoxMesh.new(); pm.size = Vector3(2.4, rig.desk_y - 0.03, 0.7); pan.mesh = pm; add_child(pan); pan.position = Vector3(0, (rig.desk_y - 0.03) * 0.5, rig.desk_z + 0.15 + 0.35)
		rig.add_seat_obstacles()
		if seq[0][0] == "sit_radio": var rd := HandProps.radio(); rd.transform = FigureRig.RADIO_IN_HAND; rig.hold("radio", rd)
		if seq[0][0] == "sit_sign":
			var pn := HandProps.pen(); pn.transform = FigureRig.pen_in_hand(); rig.hold("pen", pn)
			var sh := HandProps.sheet(); add_child(sh); sh.rotation.y = deg_to_rad(-8); sh.position = rig.sign_tip() - Vector3(0, 0.0005, 0) - sh.basis * HandProps.SIGN_AT
	var cam := Camera3D.new(); add_child(cam); cam.fov = float(args.get("fov", 30.0))
	match view:
		"back": cam.look_at_from_position(Vector3(-0.45, 1.3, -4.9), Vector3(0, 1.07, 0), Vector3.UP)
		"side": cam.look_at_from_position(Vector3(4.9, 1.3, 0.5), Vector3(0, 1.07, 0), Vector3.UP)
		"face": cam.fov = 26.0; cam.look_at_from_position(Vector3(0.6, 1.55, 2.4), Vector3(0, 1.45, 0), Vector3.UP); follow = cam
		"faceback": cam.fov = 26.0; cam.look_at_from_position(Vector3(-0.6, 1.55, -2.4), Vector3(0, 1.45, 0), Vector3.UP); follow = cam
		"sit": cam.fov = 28.0; cam.look_at_from_position(Vector3(-1.5, 1.35, 2.3), Vector3(0, 0.95, 0.2), Vector3.UP)
		"sitside": cam.fov = 28.0; cam.look_at_from_position(Vector3(-2.9, 1.1, 0.4), Vector3(0, 0.9, 0.2), Vector3.UP)
		"sitl": cam.fov = 28.0; cam.look_at_from_position(Vector3(1.6, 1.4, 2.2), Vector3(0, 0.95, 0.2), Vector3.UP)
		"hand": cam.fov = 13.0; cam.look_at_from_position(Vector3(-0.75, 1.25, 1.45), Vector3(-0.02, 0.80, 0.50), Vector3.UP)
		"handtop": cam.fov = 13.0; cam.look_at_from_position(Vector3(0.75, 1.35, -0.35), Vector3(0.0, 0.78, 0.50), Vector3.UP)
		"handr": cam.fov = 14.0; cam.look_at_from_position(Vector3(-1.0, 1.35, 1.5), Vector3(-0.03, 1.12, 0.12), Vector3.UP)
		"handf": cam.fov = 14.0; cam.look_at_from_position(Vector3(0.7, 1.25, 1.7), Vector3(-0.03, 1.10, 0.12), Vector3.UP)
		"armrest": cam.fov = 16.0; cam.look_at_from_position(Vector3(1.3, 1.25, 1.3), Vector3(0.22, 0.72, 0.15), Vector3.UP)
		_: cam.look_at_from_position(Vector3(0.45, 1.3, 4.9), Vector3(0, 1.07, 0), Vector3.UP)
	if args.has("camxyz"): var c := String(args["camxyz"]).split_floats(","); cam.look_at_from_position(Vector3(c[0], c[1], c[2]), Vector3(c[3], c[4], c[5]), Vector3.UP)
	cam.current = true
	if args.has("shot"):
		var at := float(args.get("at", 1.0)); var dt := 1.0 / 60.0
		while t < at: await get_tree().process_frame
		await RenderingServer.frame_post_draw
		get_viewport().get_texture().get_image().save_png(String(args["shot"])); print("Скриншот"); get_tree().quit()

var _pt := 0.0
var _csv: FileAccess = null
## --probe=1: числовая проверка физики волос — отклонение цепочек от укладки (градусы) и подъём кончиков относительно головы
func _probe() -> void:
	var s := ""
	for sb in rig.soft: s += " %s %.1f" % [rig.skel.get_bone_name(sb.i).trim_prefix("soft_"), ((rig.skel.get_bone_pose_position(sb.i) - (sb.rest as Vector3)).length() * 1000.0)]
	print("t=%.2f %s  пряди: ср %.1f°, макс %.1f°; мягкие ткани, ход кости мм:%s; таз y=%.3f" % [t, rig.anim, rig.hair.dev_avg, rig.hair.dev_max, s, rig.skel.get_bone_pose_position(rig.bone["pelvis"]).y])

var _fr := 0
func _process(dt: float) -> void:
	t += dt
	_fr += 1
	if follow != null: follow.position.y = 1.55 + rig.skel.get_bone_pose_position(rig.bone["pelvis"]).y - 0.872
	if args.has("ikdbg") and _fr == 2:
		print("КОНТАКТ: наибольшее заглубление руки/пальцев %.2f мм" % (rig.contact_depth * 1000.0))
		print("skel xf ", rig.skel.transform, " parent ", rig.skel.get_parent().transform)
		for nm in ["upperarm_L", "forearm_L", "hand_L", "middle3_L", "upperarm_R", "forearm_R", "hand_R", "head", "thigh_L", "shin_L", "foot_L"]:
			var g := rig.skel.get_bone_global_pose(rig.bone[nm]); print(nm, " ", g.origin.snapped(Vector3.ONE * 0.001), " x ", g.basis.x.snapped(Vector3.ONE * 0.01), " y ", g.basis.y.snapped(Vector3.ONE * 0.01))
	if args.has("pensolve") and _fr == 2: _pen_solve()
	if args.has("pendbg") and _fr == 2:
		# положение фаланг относительно ручки: s — вдоль ручки от острия, d — от оси, az — вокруг оси (0° — сверху, + к лучевой стороне)
		var hg: Transform3D = rig.skel.get_bone_global_pose(rig.bone["hand_R"]) * Transform3D(rig.hand_frame("R"), Vector3.ZERO)
		var tip: Vector3 = hg * FigureRig.PEN_TIP; var ax: Vector3 = (hg * FigureRig.PEN_REST - tip).normalized()
		var up := (Vector3.UP - ax * ax.dot(Vector3.UP)).normalized(); var side := ax.cross(up)
		print("ручка: остриё ", tip.snapped(Vector3.ONE * 0.001), " ось ", ax.snapped(Vector3.ONE * 0.01), " наклон к столу %.0f°" % rad_to_deg(asin(ax.y)))
		for fn in ["thumb", "index", "middle", "ring", "pinky"]:
			var s: String = String(fn) + ":"
			var pts := []
			for k in 3: pts.append(rig.skel.get_bone_global_pose(rig.bone["%s%d_R" % [fn, k + 1]]).origin)
			var g3: Transform3D = rig.skel.get_bone_global_pose(rig.bone["%s3_R" % fn])
			pts.append(g3 * ((rig._rp("%s3_R" % fn) - rig._rp("%s2_R" % fn)).normalized() * (0.026 if fn == "thumb" else 0.021)))
			for q in pts:
				var r: Vector3 = q - tip; var sa := r.dot(ax); var rr := r - ax * sa
				s += "  [s %.0f d %.0f az %.0f y %.0f]" % [sa * 1000, rr.length() * 1000, rad_to_deg(atan2(rr.dot(side), rr.dot(up))), (q.y - rig.desk_y) * 1000]
			print(s)
	if args.has("probecsv"):
		if _csv == null: _csv = FileAccess.open(String(args["probecsv"]), FileAccess.WRITE); _csv.store_line("t,pelvis," + ",".join(rig.soft.map(func(sb): return rig.skel.get_bone_name(sb.i))))
		var row := "%.4f,%.5f" % [t, rig.skel.get_bone_pose_position(rig.bone["pelvis"]).y]
		for sb in rig.soft: row += ",%.6f" % (rig.skel.get_bone_pose_position(sb.i) - (sb.rest as Vector3)).y
		_csv.store_line(row)
	if args.has("probe"):
		_pt -= dt
		if _pt <= 0.0: _pt = float(args.get("probe_dt", 0.1)); _probe()
	var acc := 0.0
	for i in seq.size():
		acc += float(seq[i][1])
		if t < acc:
			if rig.anim != seq[i][0]: rig.play(seq[i][0])
			return
	if not args.has("shot"): get_tree().quit()


# ---------------------------------------------------------------- подбор хвата ручки тремя пальцами (--pensolve): печатает углы и положение ручки
## Ручка — отрезок в осях кисти (остриё T, точка опоры R). Условия: подушечка указательного — на корпусе в 26–34 мм от острия,
## подушечка большого — в 28–38 мм, боковая сторона конечной фаланги среднего — в 18–26 мм, корпус лежит на основании указательного,
## три касания разнесены вокруг оси, ни одна фаланга не входит в ручку, суставы — в удобных пределах.
const PS_LIM := {"index": [[12, 72], [15, 75], [5, 35], [-12, 16]], "middle": [[20, 85], [30, 95], [10, 55], [-12, 10]], "thumb": [[5, 85], [-12, 32], [0, 45], [0, 55], [-55, 45]]}
func _ps_pts(fn: String) -> Array:
	var g := []
	for k in 3: g.append(rig.skel.get_bone_global_pose(rig.bone["%s%d_R" % [fn, k + 1]]))
	var tip: Vector3 = (g[2] as Transform3D) * ((rig._rp("%s3_R" % fn) - rig._rp("%s2_R" % fn)).normalized() * (0.026 if fn == "thumb" else 0.021))
	return [g[0].origin, g[1].origin, g[2].origin, tip]
func _ps_cost(pr: Dictionary, verbose := false) -> float:
	var hg: Transform3D = rig.skel.get_bone_global_pose(rig.bone["hand_R"]) * Transform3D(rig.hand_frame("R"), Vector3.ZERO)
	var T: Vector3 = hg * (pr["T"] as Vector3); var ax: Vector3 = (hg * (pr["R"] as Vector3) - T).normalized()
	var ref := ax.cross(hg.basis.y).normalized(); var ref2 := ax.cross(ref)
	var cost := 0.0; var az := {}; var info := ""
	for fn in ["index", "middle", "thumb"]:
		var c: Array = pr[fn]; rig._digit("R", fn, c)
		var lim: Array = PS_LIM[fn]
		for i in c.size():
			var lo := float(lim[i][0]); var hi := float(lim[i][1]); var mid := 0.5 * (lo + hi)
			cost += 0.0000015 * pow((float(c[i]) - mid) / (hi - lo), 2.0)
		var P := _ps_pts(fn); var rr: Array = FigureRig.DIGIT_R[fn]
		# проникновение: образцы вдоль фаланг против ручки (радиус 4,6 мм, длина 142 мм)
		for e in [[P[0].lerp(P[1], 0.5), rr[0]], [P[1], rr[1]], [P[1].lerp(P[2], 0.5), rr[1]], [P[2], rr[2]], [P[2].lerp(P[3], 0.5), rr[2]], [P[3], float(rr[2]) * 0.9]]:
			var q: Vector3 = e[0] - T; var s := clampf(q.dot(ax), 0.0, 0.142); var d := (q - ax * s).length() - 0.0046 - float(e[1])
			if d < 0.0: cost += 40.0 * d * d + 0.004 * -d
			var dy: float = (e[0] as Vector3).y - rig.desk_y - float(e[1]) - 0.0012        # лист на столе: фаланги — над ним
			if dy < 0.0: cost += 40.0 * dy * dy + 0.004 * -dy
		var pad: Vector3 = (P[2] as Vector3).lerp(P[3], 0.55); var q2 := pad - T; var s2 := q2.dot(ax); var rad := q2 - ax * s2
		var want_d := 0.0046 + float(rr[2]) + 0.0002
		var s_lo := 0.026; var s_hi := 0.034
		if fn == "thumb": s_lo = 0.028; s_hi = 0.038
		if fn == "middle": s_lo = 0.021; s_hi = 0.031
		cost += pow(rad.length() - want_d, 2.0) + pow(maxf(0.0, s_lo - s2) + maxf(0.0, s2 - s_hi), 2.0)
		az[fn] = atan2(rad.dot(ref2), rad.dot(ref))
		if verbose: info += "  %s: s %.1f мм, от оси %.1f (нужно %.1f), азимут %.0f°" % [fn, s2 * 1000, rad.length() * 1000, want_d * 1000, rad_to_deg(az[fn])]
	# три касания разнесены вокруг оси не меньше чем на 95°
	for pair in [["index", "thumb"], ["index", "middle"], ["thumb", "middle"]]:
		var da := absf(angle_difference(az[pair[0]], az[pair[1]]))
		cost += 0.0000008 * pow(maxf(0.0, deg_to_rad(95.0) - da) / deg_to_rad(10.0), 2.0)
	# корпус лежит на основании указательного (отрезок сустав–сустав основной фаланги), в 65–105 мм от острия
	var Pi := _ps_pts("index"); var best := 1.0; var bs := 0.0
	for k in 9:
		var q3: Vector3 = (Pi[0] as Vector3).lerp(Pi[1], k / 16.0) - T; var s3 := q3.dot(ax); var d3 := (q3 - ax * s3).length()
		if d3 < best: best = d3; bs = s3
	cost += pow(best - (0.0046 + 0.0088), 2.0) + pow(maxf(0.0, 0.065 - bs) + maxf(0.0, bs - 0.105), 2.0)
	# остриё — дальше кончиков пальцев; ручка идёт от острия к запястью и к лучевой стороне
	var Tl: Vector3 = pr["T"]; var Rl: Vector3 = pr["R"]
	cost += 0.0005 * (Tl - FigureRig.PEN_TIP).length_squared()
	cost += 4.0 * pow(T.y - rig.desk_y - 0.0015, 2.0)                                # остриё — на листе
	cost += 0.00002 * pow(maxf(0.0, sin(deg_to_rad(48.0)) - ax.y) + maxf(0.0, ax.y - sin(deg_to_rad(62.0))), 2.0) * 100.0   # наклон ручки 48–62°
	if verbose: print(info, "  опора на основании указательного: от оси %.1f мм (нужно 13.4), s %.0f мм" % [best * 1000, bs * 1000])
	return cost
func _pen_solve() -> void:
	var rng := RandomNumberGenerator.new(); rng.seed = 7
	var best := {}; var best_c := 1e9
	for trial in 12:
		var k := 0.0 if trial == 0 else 1.0
		var pr := {"T": FigureRig.PEN_TIP + k * Vector3(rng.randf_range(-0.008, 0.008), rng.randf_range(-0.008, 0.008), rng.randf_range(-0.008, 0.008)),
			"R": FigureRig.PEN_REST + k * Vector3(rng.randf_range(-0.010, 0.010), rng.randf_range(-0.010, 0.010), rng.randf_range(-0.010, 0.010))}
		var start := {"index": [20.0, 52.4, 23.4, 16.0], "middle": [25.0, 35.0, 50.0, -10.0], "thumb": [11.1, 1.0, 0.0, 21.2, -30.8]}
		for fn in PS_LIM:
			var a := []
			for i in PS_LIM[fn].size(): a.append(clampf(float(start[fn][i]) + k * rng.randf_range(-14.0, 14.0), float(PS_LIM[fn][i][0]), float(PS_LIM[fn][i][1])))
			pr[fn] = a
		var c := _ps_cost(pr); var step := 8.0; var pstep := 0.006
		while step > 0.05:
			var improved := false
			for fn in PS_LIM:
				var a: Array = pr[fn]
				for i in a.size():
					for sgn in [-1.0, 1.0]:
						var old: float = a[i]; a[i] = clampf(old + sgn * step, float(PS_LIM[fn][i][0]), float(PS_LIM[fn][i][1]))
						var c2 := _ps_cost(pr)
						if c2 < c - 1e-12: c = c2; improved = true
						else: a[i] = old
			for key in ["T", "R"]:
				for axis in 3:
					for sgn in [-1.0, 1.0]:
						var old_v: Vector3 = pr[key]; var nv := old_v; nv[axis] += sgn * pstep; pr[key] = nv
						var c3 := _ps_cost(pr)
						if c3 < c - 1e-12: c = c3; improved = true
						else: pr[key] = old_v
			if not improved: step *= 0.5; pstep *= 0.5
		print("попытка %d: цена %.3f" % [trial, c * 1e6])
		if c < best_c: best_c = c; best = pr.duplicate(true)
	print("ЛУЧШЕЕ: цена %.3f" % (best_c * 1e6)); _ps_cost(best, true)
	print("PEN_TIP ", best["T"], " PEN_REST ", best["R"])
	for fn in PS_LIM: print(fn, " ", (best[fn] as Array).map(func(v): return snappedf(v, 0.1)))
