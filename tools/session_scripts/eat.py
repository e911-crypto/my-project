p='world/warehouse.gd'; s=open(p).read()
def R(a,b,c=1):
    global s
    assert s.count(a)==c, (a[:60], s.count(a)); s=s.replace(a,b)
# мимика: жевание и открывание рта навстречу ложке
R('''		jaw_v = lerpf(jaw_v, jt, minf(1.0, dt * 16.0))''','''		if mouth_open > 0.0: jt = maxf(jt, mouth_open)                                            # рот навстречу ложке, стакану, хлебу
		elif chew_t > 0.0:                                                                         # жевание: рот почти закрыт, ритм ~1,6 Гц
			chew_t -= dt; jt = maxf(jt, 0.04 + 0.10 * absf(sin(face_clock * 5.0)))
		jaw_v = lerpf(jaw_v, jt, minf(1.0, dt * 16.0))''')
R('''	var face_bs: Array = []''','''	var face_bs: Array = []
	var mouth_open := 0.0       # 0..1 — насколько открыт рот (еда, питьё); задаёт поза за столом
	var chew_t := 0.0           # сколько ещё секунд жевать''')
# переписать руку за столом: полный цикл обеда
i0 = s.index('	## Обед за столом: левая рука держит хлеб')
i1 = s.index('	var spoon_node: Node3D = null')
s = s[:i0] + '''	## Обед за столом, цикл 26 с: три ложки супа (зачерпнуть → ко рту → прожевать), откусить хлеб левой рукой,
	## отпить чай из стакана (голова чуть назад), поставить стакан. Точка рта — по текущему положению головы.
	var _eat_phase := ""
	func _mouth_skel() -> Vector3:
		var hb := skel.get_bone_global_pose(bi["head"])
		return hb.origin + hb.basis.orthonormalized() * Vector3(0.0, 0.035, 0.115)
	func _table_arm(sd: String, sg: float, dt: float) -> void:
		var ty: float = seat.table_y; var pz: float = seat.plate_z
		var T := fmod(t, 26.0)
		var mouth := _mouth_skel()
		if sd == "R":
			# правая рука: ложка; суп 0–15 с (три захода по 5 с), дальше ложка лежит у тарелки
			var w: Vector3
			var up := 0.0
			if T < 15.0:
				var ph := fmod(T, 5.0) / 5.0
				up = smoothstep(0.18, 0.38, ph) * (1.0 - smoothstep(0.52, 0.72, ph))
				var bowl := _veh_to_skel(Vector3(-0.10, ty + 0.10 + 0.015 * sin(ph * TAU * 2.0) * (1.0 - up), pz - 0.05))
				w = bowl.lerp(mouth + Vector3(-0.03, -0.09, 0.05), up)
				mouth_open = 0.35 * smoothstep(0.28, 0.4, ph) * (1.0 - smoothstep(0.45, 0.55, ph))
				if ph > 0.5 and ph < 0.52: chew_t = 1.8
			else:
				w = _veh_to_skel(Vector3(-0.16, ty + 0.08, pz - 0.12)); mouth_open = 0.0 if T < 22.0 else mouth_open
			var D2 := _ik2("upperarm.R", "forearm.R", "hand.R", w, Vector3(-0.8, -1.0, -0.3))
			_wr("hand.R", _e(-0.15 - 0.55 * up, 0.0, 0.5)); _fingers_to("R", 0.7, dt); _spoon(true)
		else:
			# левая рука: держит хлеб у тарелки; 15–18 с откусывает; 19–25 с пьёт чай
			var w2: Vector3; var wrot := _e(0.3, 0.0, -0.6); var grip := 0.55
			var rest := _veh_to_skel(Vector3(0.20, ty + 0.06, pz - 0.05))
			var glass := _veh_to_skel(Vector3(0.20, ty + 0.10, pz + 0.08))
			_hold_left("")
			if T >= 15.0 and T < 18.0:
				var b := sin(clampf((T - 15.0) / 3.0, 0.0, 1.0) * PI)
				w2 = rest.lerp(mouth + Vector3(0.03, -0.08, 0.06), smoothstep(0.0, 0.7, b)); _hold_left("bread")
				mouth_open = 0.3 * smoothstep(0.85, 1.0, b)
				if T > 16.4 and T < 16.6: chew_t = 2.4
			elif T >= 19.0 and T < 25.0:
				var u := (T - 19.0) / 6.0
				var reach := smoothstep(0.0, 0.15, u) * (1.0 - smoothstep(0.85, 1.0, u))      # дотянуться до стакана и вернуть
				var lift := smoothstep(0.2, 0.4, u) * (1.0 - smoothstep(0.65, 0.85, u))       # поднести ко рту
				w2 = rest.lerp(glass, reach).lerp(mouth + Vector3(0.0, -0.10, 0.07), lift)
				wrot = _e(0.1 - 0.5 * lift, 0.0, -1.2); grip = 0.45
				if reach > 0.5: _hold_left("glass")
				mouth_open = 0.15 * lift
			else:
				w2 = rest; _hold_left("bread")
			var D := _ik2("upperarm.L", "forearm.L", "hand.L", w2, Vector3(0.8, -1.0, -0.4))
			_wr("hand.L", wrot); _fingers_to("L", grip, dt)
	## Предмет в левой руке: «bread» — кусок хлеба, «glass» — стакан чая в подстаканнике (со стола он в это время «поднят»)
	var _left_items := {}
	func _hold_left(kind: String) -> void:
		if _left_items.is_empty():
			var ba := BoneAttachment3D.new(); ba.bone_name = "hand.L"; skel.add_child(ba)
			var inv := skel.get_bone_global_rest(bi["hand.L"]).basis.orthonormalized().inverse()
			var root := Node3D.new(); ba.add_child(root); root.transform = Transform3D(inv, inv * Vector3(-0.02, -0.075, 0.0))
			var mb := StandardMaterial3D.new(); mb.albedo_color = Color(0.82, 0.62, 0.36); mb.roughness = 0.9
			var br := MeshInstance3D.new(); var bb := BoxMesh.new(); bb.size = Vector3(0.012, 0.08, 0.07); bb.material = mb; br.mesh = bb; root.add_child(br)
			var mg := StandardMaterial3D.new(); mg.albedo_color = Color(0.55, 0.3, 0.08); mg.roughness = 0.1
			var mh := StandardMaterial3D.new(); mh.albedo_color = Color(0.7, 0.7, 0.72); mh.metallic = 0.8; mh.roughness = 0.3
			var gl := Node3D.new(); root.add_child(gl); gl.position = Vector3(-0.035, 0.0, 0.02)
			var g1 := MeshInstance3D.new(); var c1 := CylinderMesh.new(); c1.top_radius = 0.035; c1.bottom_radius = 0.03; c1.height = 0.1; c1.material = mg; g1.mesh = c1; gl.add_child(g1)
			var g2 := MeshInstance3D.new(); var c2 := CylinderMesh.new(); c2.top_radius = 0.04; c2.bottom_radius = 0.034; c2.height = 0.07; c2.material = mh; g2.mesh = c2; g2.position.y = -0.015; gl.add_child(g2)
			_left_items = {"bread": br, "glass": gl}
		_left_items.bread.visible = kind == "bread"; _left_items.glass.visible = kind == "glass"
		var tg = seat.get("glass_node")
		if tg != null and is_instance_valid(tg): tg.visible = kind != "glass"
''' + s[i1:]
open(p,'w').write(s); print("OK")
