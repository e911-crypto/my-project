p='world/warehouse.gd'; s=open(p).read()
def R(a,b):
    global s
    assert s.count(a)==1, a[:70]; s=s.replace(a,b)
R('''				_wr("hand." + sd, _e(-0.06 - 0.05 * maxf(0.0, sp_), 0.0, sgx * 0.05))
				_arm_side(sd,''','''				if carry != null: _carry_arm(sd, sgx, dt); continue_legs = true
				else:
					_wr("hand." + sd, _e(-0.06 - 0.05 * maxf(0.0, sp_), 0.0, sgx * 0.05))
					_arm_side(sd,''')
R('''				_fingers_to(sd, 0.34 + 0.06 * sp_, dt)                # при ходьбе пальцы полусогнуты, слегка «дышат» в такт''',
  '''					_fingers_to(sd, 0.34 + 0.06 * sp_, dt)                # при ходьбе пальцы полусогнуты, слегка «дышат» в такт''')
R('''					_wr("hand." + sd2, _e(0.0, 0.0, sgx2 * 0.12)); _fingers_to(sd2, 0.82, dt)    # охват рукояти инструмента
				else:''','''					_wr("hand." + sd2, _e(0.0, 0.0, sgx2 * 0.12)); _fingers_to(sd2, 0.82, dt)    # охват рукояти инструмента
				elif carry != null: _carry_arm(sd2, sgx2, dt)
				elif i == 1 and talking:   # жест при разговоре: правая рука поднимается, кисть раскрыта, движется в такт речи
					_wr("upperarm.R", _e(-0.35 + 0.08 * sin(t * 2.3), 0.0, -0.12)); _wr("forearm.R", _e(-1.2 + 0.25 * sin(t * 3.1)))
					_wr("hand.R", _e(0.2 * sin(t * 2.7), 0.0, 0.3)); _fingers_to("R", 0.18, dt)
				else:''')
R('''		_wr("pelvis", _e(0.0, pelv_y, 0.0)); _wr("spine", _e(spine_x * 0.5)); _wr("chest", _e(spine_x * 0.5, chest_y, chest_z))''',
  '''		_tool(working and not walking)
		_wr("pelvis", _e(0.0, pelv_y, 0.0)); _wr("spine", _e(spine_x * 0.5)); _wr("chest", _e(spine_x * 0.5, chest_y, chest_z))''')
R('''		if head_node != null: head_node.transform = skel.get_bone_global_pose(head_idx) * head_off
		_face_anim(dt)
	## Мимика''','''		if head_node != null: head_node.transform = skel.get_bone_global_pose(head_idx) * head_off
		if carry != null:   # груз держится между ладонями, а не висит в воздухе
			var ha: Vector3 = skel.global_transform * skel.get_bone_global_pose(bi["hand.L"]).origin
			var hb: Vector3 = skel.global_transform * skel.get_bone_global_pose(bi["hand.R"]).origin
			carry.global_position = (ha + hb) * 0.5 + Vector3(0, -0.06, 0)
		_face_anim(dt)
	## Ноша двумя руками перед собой: плечи чуть вперёд и в стороны, предплечья горизонтально, ладони обхватывают бока груза
	func _carry_arm(sd: String, sg: float, dt: float) -> void:
		_wr("upperarm." + sd, _e(-0.42, 0.0, sg * 0.20)); _wr("forearm." + sd, _e(-1.05))
		_wr("hand." + sd, _e(0.15, 0.0, -sg * 0.35)); _fingers_to(sd, 0.55, dt)
	## Гаечный ключ в правой руке при работе (крепится к кости кисти, рукоять поперёк ладони — под сжатые пальцы)
	var tool_node: Node3D = null
	func _tool(on: bool) -> void:
		if tool_node == null:
			if not on: return
			var ba := BoneAttachment3D.new(); ba.bone_name = "hand.R"; skel.add_child(ba)
			var inv := skel.get_bone_global_rest(bi["hand.R"]).basis.orthonormalized().inverse()
			var m := StandardMaterial3D.new(); m.albedo_color = Color(0.72, 0.73, 0.75); m.metallic = 0.85; m.roughness = 0.35
			var root := Node3D.new(); ba.add_child(root)
			root.transform = Transform3D(inv, inv * Vector3(0.018, -0.072, 0.0))
			var h := MeshInstance3D.new(); var hb := BoxMesh.new(); hb.size = Vector3(0.012, 0.024, 0.20); hb.material = m; h.mesh = hb; h.position = Vector3(0, 0, 0.03); root.add_child(h)
			var hd := MeshInstance3D.new(); var cm := CylinderMesh.new(); cm.top_radius = 0.024; cm.bottom_radius = 0.024; cm.height = 0.014; cm.material = m
			hd.mesh = cm; hd.rotation = Vector3(0, 0, PI / 2); hd.position = Vector3(0, 0, 0.145); root.add_child(hd)
			tool_node = ba
		tool_node.visible = on
	## Мимика''')
R('''		var g := gait; var k := minf(1.0, dt * 4.0)''','''		var g := gait; var k := minf(1.0, dt * 4.0)
		var talking := int(Staff.talk_until.get(G.staff.short(person), 0)) > Time.get_ticks_msec()
		var continue_legs := false''')
open(p,'w').write(s); print("OK")
