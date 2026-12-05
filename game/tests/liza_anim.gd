extends Node3D
## СТЕНД АНИМАЦИИ: Лиза со скелетом (LizaRig) под открытым небом — проверка движений и физики волос.
## Запись ролика: godot --path game --write-movie out.avi --fixed-fps 60 res://tests/liza_anim.tscn -- --anim=jump --view=front --secs=6
##   --anim=jump|bend|walk|run|idle   --view=front|back|side|face   --wind=x,y,z (м/с)   --seq=jump:5.4,bend:4,... (несколько движений подряд)
##   --shot=путь.png --at=1.1 — один кадр в заданный момент вместо ролика

var args := {}
var rig: LizaRig
var seq: Array = []
var t := 0.0
var follow: Camera3D = null

func _ready() -> void:
	for a in OS.get_cmdline_user_args():
		var kv := a.trim_prefix("--").split("="); args[kv[0]] = kv[1] if kv.size() > 1 else "1"
	var view := String(args.get("view", "front"))
	# солнце — со стороны камеры: спереди при виде спереди, сзади при виде сзади (освещена та сторона, на которую смотрим)
	var az := {"front": 22.0, "face": 22.0, "back": 202.0, "faceback": 202.0, "side": 70.0}
	LizaView.make_stage(self, float(args.get("sunaz", az.get(view, 22.0))), float(args.get("sunel", 44.0)))
	rig = LizaRig.new(); add_child(rig)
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
		var ch: Node3D = (load("res://assets/models/props/dispatch_chair_liza.glb") as PackedScene).instantiate(); add_child(ch)
		var desk := MeshInstance3D.new(); var bm := BoxMesh.new(); bm.size = Vector3(2.4, 0.03, 0.85); desk.mesh = bm; add_child(desk); desk.position = Vector3(0, rig.desk_y - 0.015, rig.desk_z + 0.425)
		var dm := StandardMaterial3D.new(); dm.albedo_color = Color(0.05, 0.05, 0.06); dm.roughness = 0.5; desk.material_override = dm
		var pan := MeshInstance3D.new(); var pm := BoxMesh.new(); pm.size = Vector3(2.4, rig.desk_y - 0.03, 0.7); pan.mesh = pm; add_child(pan); pan.position = Vector3(0, (rig.desk_y - 0.03) * 0.5, rig.desk_z + 0.15 + 0.35)
		rig.add_seat_obstacles()
		if seq[0][0] == "sit_radio": var rd := LizaProps.radio(); rd.transform = LizaRig.RADIO_IN_HAND; rig.hold("radio", rd)
		if seq[0][0] == "sit_sign":
			rig.hold("pen", LizaProps.pen())
			var sh := LizaProps.sheet(); add_child(sh); sh.position = Vector3(-0.02, rig.desk_y + 0.001, rig.desk_z + 0.19); sh.rotation.y = deg_to_rad(12)
	var cam := Camera3D.new(); add_child(cam); cam.fov = float(args.get("fov", 30.0))
	match view:
		"back": cam.look_at_from_position(Vector3(-0.45, 1.3, -4.9), Vector3(0, 1.07, 0), Vector3.UP)
		"side": cam.look_at_from_position(Vector3(4.9, 1.3, 0.5), Vector3(0, 1.07, 0), Vector3.UP)
		"face": cam.fov = 26.0; cam.look_at_from_position(Vector3(0.6, 1.55, 2.4), Vector3(0, 1.45, 0), Vector3.UP); follow = cam
		"faceback": cam.fov = 26.0; cam.look_at_from_position(Vector3(-0.6, 1.55, -2.4), Vector3(0, 1.45, 0), Vector3.UP); follow = cam
		"sit": cam.fov = 28.0; cam.look_at_from_position(Vector3(-1.5, 1.35, 2.3), Vector3(0, 0.95, 0.2), Vector3.UP)
		"sitside": cam.fov = 28.0; cam.look_at_from_position(Vector3(-2.9, 1.1, 0.4), Vector3(0, 0.9, 0.2), Vector3.UP)
		"sitl": cam.fov = 28.0; cam.look_at_from_position(Vector3(1.6, 1.4, 2.2), Vector3(0, 0.95, 0.2), Vector3.UP)
		"hand": cam.fov = 16.0; cam.look_at_from_position(Vector3(-0.9, 1.45, 1.6), Vector3(-0.05, 1.0, 0.45), Vector3.UP)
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

func _process(dt: float) -> void:
	t += dt
	if follow != null: follow.position.y = 1.55 + rig.skel.get_bone_pose_position(rig.bone["pelvis"]).y - 0.872
	if args.has("ikdbg") and Engine.get_process_frames() == 5:
		print("КОНТАКТ: наибольшее заглубление руки/пальцев %.2f мм" % (rig.contact_depth * 1000.0))
		print("skel xf ", rig.skel.transform, " parent ", rig.skel.get_parent().transform)
		for nm in ["upperarm_L", "forearm_L", "hand_L", "middle3_L", "upperarm_R", "forearm_R", "hand_R", "head", "thigh_L", "shin_L", "foot_L"]:
			var g := rig.skel.get_bone_global_pose(rig.bone[nm]); print(nm, " ", g.origin.snapped(Vector3.ONE * 0.001), " x ", g.basis.x.snapped(Vector3.ONE * 0.01), " y ", g.basis.y.snapped(Vector3.ONE * 0.01))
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
