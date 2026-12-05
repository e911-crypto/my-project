p='world/warehouse.gd'; s=open(p).read()
def R(a,b,c=1):
    global s
    assert s.count(a)==c, (a[:60], s.count(a)); s=s.replace(a,b)
R('''	func _veh_to_skel(p: Vector3) -> Vector3:
		return skel.global_transform.affine_inverse() * (get_parent().global_transform * p)''','''	## Система координат посадки: машина-родитель (за рулём) или стул (за столом: «frame» — положение и курс стула)
	func _frame() -> Transform3D:
		return get_parent().global_transform * (seat.get("frame", Transform3D.IDENTITY) as Transform3D)
	func _veh_to_skel(p: Vector3) -> Vector3:
		return skel.global_transform.affine_inverse() * (_frame() * p)''')
R('''		var bus: bool = seat.get("bus", false)
		_wr("pelvis", _e()); _wr("spine", _e(-0.10 if bus else -0.24)); _wr("chest", _e(-0.06 if bus else -0.12, 0.0, sin(t * 0.7) * 0.01))''',
'''		var bus: bool = seat.get("bus", false); var tbl: bool = seat.get("table", false)
		if tbl: _wr("pelvis", _e()); _wr("spine", _e(0.10)); _wr("chest", _e(0.08 + 0.03 * maxf(0.0, sin(t * 1.3)), 0.0, 0.0))   # за столом — наклон к тарелке
		else: _wr("pelvis", _e()); _wr("spine", _e(-0.10 if bus else -0.24)); _wr("chest", _e(-0.06 if bus else -0.12, 0.0, sin(t * 0.7) * 0.01))''')
R('''			global_position += get_parent().global_transform * (seat.hip as Vector3) - pel''','''			global_position += _frame() * (seat.hip as Vector3) - pel''')
R('''			var foot_v: Vector3 = get_parent().global_transform.affine_inverse() * hv''','''			var foot_v: Vector3 = _frame().affine_inverse() * hv''')
R('''			# руки на ободе руля «на 10 и 2 часа»; запястье чуть ближе к водителю, чем точка хвата
			var grip: Vector3''','''			if tbl:
				_table_arm(sd, sg, dt); continue
			# руки на ободе руля «на 10 и 2 часа»; запястье чуть ближе к водителю, чем точка хвата
			var grip: Vector3''')
R('''		_wr("neck", _e(0.12 if bus else 0.22)); _wr("head", _e(0.06 if bus else 0.12, sin(t * 0.25) * 0.12, 0.0))''','''		if tbl: _wr("neck", _e(0.05)); _wr("head", _e(0.12 - 0.1 * maxf(0.0, sin(t * 1.3)), 0.0, 0.0))
		else: _wr("neck", _e(0.12 if bus else 0.22)); _wr("head", _e(0.06 if bus else 0.12, sin(t * 0.25) * 0.12, 0.0))''')
R('''	## Отладочная поза (--lineuppose=elegant)''','''	## Обед за столом: левая рука держит хлеб у тарелки, правая с ложкой — от тарелки ко рту и обратно (цикл ~5 с)
	func _table_arm(sd: String, sg: float, dt: float) -> void:
		var ty: float = seat.table_y; var pz: float = seat.plate_z
		var w: Vector3
		if sd == "L":
			w = Vector3(0.20, ty + 0.06, pz - 0.05)
			var D := _ik2("upperarm.L", "forearm.L", "hand.L", _veh_to_skel(w), Vector3(0.8, -1.0, -0.4))
			_wr("hand.L", D.inverse() * D * _e(0.3, 0.0, -0.6)); _fingers_to("L", 0.55, dt)
		else:
			var ph := fmod(t, 5.0) / 5.0                                 # 0..1: зачерпнуть → поднести → вернуть
			var up := smoothstep(0.25, 0.45, ph) * (1.0 - smoothstep(0.6, 0.8, ph))
			var plate := Vector3(-0.08, ty + 0.10, pz)
			var mouth := Vector3(-0.03, float(seat.hip.y) + 0.58, 0.16)
			w = plate.lerp(mouth, up) + Vector3(0, 0.02 * sin(ph * TAU * 3.0) * (1.0 - up), 0)
			var D2 := _ik2("upperarm.R", "forearm.R", "hand.R", _veh_to_skel(w), Vector3(-0.8, -1.0, -0.3))
			_wr("hand.R", D2.inverse() * D2 * _e(-0.2 - 0.5 * up, 0.0, 0.5)); _fingers_to("R", 0.7, dt)
			_spoon(true)
	var spoon_node: Node3D = null
	func _spoon(on: bool) -> void:
		if spoon_node == null and on:
			var ba := BoneAttachment3D.new(); ba.bone_name = "hand.R"; skel.add_child(ba)
			var inv := skel.get_bone_global_rest(bi["hand.R"]).basis.orthonormalized().inverse()
			var m := StandardMaterial3D.new(); m.albedo_color = Color(0.8, 0.8, 0.82); m.metallic = 0.9; m.roughness = 0.25
			var root := Node3D.new(); ba.add_child(root); root.transform = Transform3D(inv, inv * Vector3(0.012, -0.07, 0.0))
			var h := MeshInstance3D.new(); var hb := BoxMesh.new(); hb.size = Vector3(0.006, 0.012, 0.15); hb.material = m; h.mesh = hb; h.position = Vector3(0, 0, 0.02); root.add_child(h)
			var b := MeshInstance3D.new(); var sp := SphereMesh.new(); sp.radius = 0.022; sp.height = 0.014; sp.material = m; b.mesh = sp; b.position = Vector3(0, 0, 0.105); b.scale = Vector3(1.0, 1.0, 1.4); root.add_child(b)
			spoon_node = ba
		if spoon_node != null: spoon_node.visible = on
	## Посадить за стол: стул в точке chair (мировые координаты, высота сиденья), лицом по курсу yaw; стол — table_y над полом
	func sit_table(chair: Vector3, yaw: float, floor_y: float, table_y: float) -> void:
		seat = {"table": true, "frame": Transform3D(Basis(Vector3.UP, yaw), chair), "hip": Vector3(0, 0.07, -0.02), "floor": floor_y - chair.y,
			"pedal_z": 0.42, "table_y": table_y - chair.y, "plate_z": 0.5}
		_seat_placed = false
	## Отладочная поза (--lineuppose=elegant)''')
open(p,'w').write(s); print("OK")
