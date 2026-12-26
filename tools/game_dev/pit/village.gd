extends RefCounted
## run pit/village.gd — место Урала по эталону 25.12.2026: грунтовый двор с дорогой, сарай, заборы, молодые деревья, трава; перенос Урала
const U := Vector2(60.0, 240.0)
const TURN := 39.0      # разворот площадки: солнце 9 часов приходит справа от камеры, как на эталоне
const F := Vector2(-0.017, -0.9999)
const Rr := Vector2(0.9999, -0.017)

static func at(cam: Vector2, d: float, az: float) -> Vector2:
	var a := deg_to_rad(az); return cam + F * (d * cos(a)) + Rr * (d * sin(a))

static func run(m, _a: PackedStringArray) -> void:
	var T = m.terrain
	for n in m.find_children("VillageSet", "Node3D", true, false): n.name = "old"; n.queue_free()
	var W := Node3D.new(); W.name = "VillageSet"; m.add_child(W)
	var u: Node3D = DemoFleet.unit(m, "6"); u.global_position = Vector3(U.x, T.height_at(U.x, U.y), U.y); u.global_rotation = Vector3(0.0, deg_to_rad(-TURN), 0.0)
	var cam := Vector2(U.x - 1.5, U.y + 7.9)
	var road: PackedVector2Array = PackedVector2Array([at(cam, 6.0, -36.0), at(cam, 14.0, -21.0), at(cam, 33.0, -16.0), at(cam, 50.0, -7.0), at(cam, 75.0, -3.0), at(cam, 110.0, -6.0), at(cam, 170.0, -5.0), at(cam, 260.0, -8.0)])
	# ---- земля: бурый двор и дорога в самом рельефе ----
	var C := U + F * 26.0; var tm_ := T.material as ShaderMaterial
	tm_.set_shader_parameter("vg", Vector4(C.x, C.y, 74.0, 0.0)); tm_.set_shader_parameter("vg_road", road); tm_.set_shader_parameter("vg_n", road.size())
	tm_.set_shader_parameter("vg_d", PBR.tex("gravel_road", "diff")); tm_.set_shader_parameter("vg_nt", PBR.tex("gravel_road", "nor")); tm_.set_shader_parameter("vg_p", PBR.tex("rock_ground", "diff"))
	for n: Node in m.find_children("SteppeGrass", "Node3D", true, false):
		for L in n._l: (L.mat as ShaderMaterial).set_shader_parameter("vg_clear", Vector4(C.x, C.y, 70.0, 0.06))
	# ---- облачная тень уходит с площадки: солнце на машине, как на эталоне ----
	var WF := WeatherFront.me; var sd := Vector3(0.728, 0.676, 0.115).normalized(); var best := -1.0; var bo := WF.off
	for k_ in 400:
		var o := WF.off + Vector2((k_ % 20 - 10) * 90.0, (k_ / 20 - 10) * 90.0); var v_ := 0.0
		for q_: Vector2 in [U, cam, at(cam, 14.0, 0.0), at(cam, 30.0, -12.0), at(cam, 58.0, -15.0)]: v_ += CloudField.shade(Vector3(q_.x, T.height_at(q_.x, q_.y) + 1.0, q_.y), sd, o, WF.v[0], WF.v[3], WF.v[4])
		v_ -= Vector2(k_ % 20 - 10, k_ / 20 - 10).length() * 0.001
		if v_ > best: best = v_; bo = o
	WF.off = bo; print("СОЛНЦЕ НА ПЛОЩАДКЕ ", best / 5.0)
	# ---- трава пучками и камни ----
	var wild: GDScript = GDScript.new(); wild.source_code = FileAccess.get_file_as_string("res://scripts/world/town_wild.gd").replace("class_name TownWild", ""); wild.reload()
	var tufts: Array = []; for i in 4: tufts.append(TownGreen._blades(30 + i * 8, 0.008, 0.07, 0.16 + 0.05 * i, 0.08 + 0.025 * i, 171 + i, 3))
	var stones: Array = []; for i in 5: stones.append(wild._stone(311 + i))
	var tm := ShaderMaterial.new(); tm.shader = load("res://shaders/town_leaf.gdshader"); tm.set_shader_parameter("kind", 1); tm.set_shader_parameter("ring", Vector2(-9.0, 130.0)); tm.set_shader_parameter("green_k", 0.82); T.maps.bind(tm)
	var sm := StandardMaterial3D.new(); sm.albedo_texture = PBR.tex("gray_rocks", "diff"); sm.uv1_triplanar = true; sm.uv1_scale = Vector3.ONE * 3.0; sm.roughness = 0.92; sm.vertex_color_use_as_albedo = true
	var rn := RandomNumberGenerator.new(); rn.seed = 4177; var nz := FastNoiseLite.new(); nz.seed = 91; nz.frequency = 1.0
	var G: Array = [[], [], [], []]; var S: Array = [[], [], [], [], []]
	var rd := func(p: Vector2) -> float:
		var d := 1e5
		for i in road.size() - 1: d = minf(d, Geometry2D.get_closest_point_to_segment(p, road[i], road[i + 1]).distance_to(p))
		return d
	for i in 90000:
		var p := cam + Vector2(rn.randf_range(-70, 70), rn.randf_range(-70, 70)); var dc := p.distance_to(cam); if dc > 70.0 or (p - cam).dot(F) < -2.0: continue
		var d: float = rd.call(p); if d < 2.7: continue
		var patch := nz.get_noise_2d(p.x * 0.16, p.y * 0.16) + 0.5 * nz.get_noise_2d(p.x * 0.7, p.y * 0.7)
		var verge := 1.0 - smoothstep(2.8, 5.0, d)      # вдоль дороги гуще и выше
		var pr := 0.004 + smoothstep(0.30, 0.70, patch) * 0.30 + verge * 0.30
		if p.distance_to(U) < 8.0: pr *= 0.12
		if rn.randf() > pr * clampf(30.0 / maxf(dc, 1.0), 0.45, 1.0): continue
		var s := rn.randf_range(0.5, 1.15) * (1.0 + 0.7 * verge * rn.randf()) * (1.0 + 0.6 * smoothstep(14.0, 45.0, dc))
		G[rn.randi() % 4].append([Transform3D(Basis(Vector3.UP, rn.randf() * TAU).scaled(Vector3(s, s * rn.randf_range(0.8, 1.35), s)), Vector3(p.x, T.height_at(p.x, p.y) - 0.01, p.y)), Color(rn.randf(), rn.randf(), rn.randf(), rn.randf())])
	for i in 60000:
		var p := cam + Vector2(rn.randf_range(-28, 28), rn.randf_range(-28, 28)); var dc := p.distance_to(cam); if dc > 28.0 or (p - cam).dot(F) < -2.0: continue
		var d: float = rd.call(p); var big := rn.randf()
		var s := 0.010 + 0.030 * pow(rn.randf(), 2.2) + (0.07 * rn.randf() if big > 0.988 else 0.0)
		if d < 2.4 and rn.randf() < 0.55: continue
		if rn.randf() > 0.25 + smoothstep(-0.1, 0.5, nz.get_noise_2d(p.x * 0.5, p.y * 0.5)) * 0.6: continue
		var b := Basis.from_euler(Vector3(rn.randf_range(-0.35, 0.35), rn.randf() * TAU, rn.randf_range(-0.35, 0.35))).scaled(Vector3.ONE * s)
		var t := rn.randf_range(0.6, 1.05); S[rn.randi() % 5].append([Transform3D(b, Vector3(p.x, T.height_at(p.x, p.y) + 0.018 + s * 0.06, p.y)), Color(t, t * 0.90, t * 0.76).lerp(Color(t, t * 0.99, t * 0.95), rn.randf() * 0.5)])
	var mm := func(L: Array, mesh: Mesh, mat: Material, custom: bool, shadow: bool) -> void:
		if L.is_empty(): return
		var M := MultiMesh.new(); M.transform_format = MultiMesh.TRANSFORM_3D; M.use_custom_data = custom; M.use_colors = not custom; M.mesh = mesh; M.instance_count = L.size()
		for i in L.size():
			M.set_instance_transform(i, L[i][0])
			if custom: M.set_instance_custom_data(i, L[i][1])
			else: M.set_instance_color(i, L[i][1])
		var mi := MultiMeshInstance3D.new(); mi.multimesh = M; mi.material_override = mat; mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON if shadow else GeometryInstance3D.SHADOW_CASTING_SETTING_OFF; mi.set_meta("part_boxes", []); W.add_child(mi)
	for i in 4: mm.call(G[i], tufts[i], tm, true, false)
	for i in 5: mm.call(S[i], stones[i], sm, false, true)
	# ---- сарай из профлиста ----
	var wall: Material = TexLib.facade(Color(0.46, 0.49, 0.50), 1); var roof: Material = TexLib.facade(Color(0.36, 0.37, 0.37), 1)
	var dark := StandardMaterial3D.new(); dark.albedo_color = Color(0.09, 0.075, 0.06); dark.roughness = 0.85
	var wood := StandardMaterial3D.new(); wood.albedo_color = Color(0.26, 0.20, 0.14); wood.roughness = 0.9
	var rust := StandardMaterial3D.new(); rust.albedo_color = Color(0.30, 0.19, 0.12); rust.roughness = 0.7; rust.metallic = 0.3
	var box := func(at_: Transform3D, size: Vector3, mat: Material, pos: Vector3, rot := Vector3.ZERO) -> void:
		var b := BoxMesh.new(); b.size = size; var mi := MeshInstance3D.new(); mi.mesh = b; mi.material_override = mat; mi.transform = at_ * Transform3D(Basis.from_euler(rot), pos); W.add_child(mi)
	var sp := at(cam, 58.0, -15.5); var face := atan2(cam.x - sp.x, cam.y - sp.y) + 0.45
	var X := Transform3D(Basis(Vector3.UP, face), Vector3(sp.x, T.height_at(sp.x, sp.y), sp.y))
	box.call(X, Vector3(6.2, 2.5, 3.8), wall, Vector3(0, 1.25, 0))
	box.call(X, Vector3(6.5, 0.07, 2.25), roof, Vector3(0, 2.78, 1.02), Vector3(0.27, 0, 0)); box.call(X, Vector3(6.5, 0.07, 2.25), roof, Vector3(0, 2.78, -1.02), Vector3(-0.27, 0, 0))
	for sx: float in [-3.1, 3.1]:
		for i in 6: box.call(X, Vector3(0.04, 0.10, 3.6 - i * 0.6), wall, Vector3(sx, 2.55 + i * 0.095, 0))
	box.call(X, Vector3(1.1, 2.0, 0.06), dark, Vector3(1.4, 1.0, 1.93)); box.call(X, Vector3(0.9, 0.7, 0.05), dark, Vector3(-1.3, 1.5, 1.93)); box.call(X, Vector3(1.0, 0.06, 0.08), wood, Vector3(-1.3, 1.12, 1.95))
	# ---- заборы: профлист, дощатые и столбы с проволокой ----
	var sheet_line := func(a: Vector2, b: Vector2, h: float, mat: Material) -> void:
		var n := maxi(1, int(a.distance_to(b) / 2.4)); var yaw := atan2(-(b.y - a.y), b.x - a.x)
		for i in n:
			var p := a.lerp(b, (i + 0.5) / n); var y: float = T.height_at(p.x, p.y)
			box.call(Transform3D(Basis(Vector3.UP, yaw), Vector3(p.x, y, p.y)), Vector3(a.distance_to(b) / n - 0.08, h * rn.randf_range(0.94, 1.04), 0.035), mat, Vector3(0, h * 0.5 + 0.08, 0), Vector3(rn.randf_range(-0.03, 0.03), 0, rn.randf_range(-0.012, 0.012)))
			box.call(Transform3D(Basis(Vector3.UP, yaw), Vector3(p.x, y, p.y)), Vector3(0.09, h + 0.25, 0.09), rust, Vector3(a.distance_to(b) / n * 0.5, (h + 0.25) * 0.5, 0))
	sheet_line.call(at(cam, 56.0, -27.0), at(cam, 57.0, -20.5), 1.7, wall); sheet_line.call(at(cam, 62.0, -10.5), at(cam, 70.0, -8.0), 1.5, roof)
	sheet_line.call(at(cam, 46.0, 24.0), at(cam, 52.0, 34.0), 1.9, wall)
	var post_line := func(a: Vector2, b: Vector2, step: float) -> void:
		var n := int(a.distance_to(b) / step)
		for i in n + 1:
			var p := a.lerp(b, float(i) / n); var y: float = T.height_at(p.x, p.y)
			box.call(Transform3D(Basis(), Vector3(p.x, y, p.y)), Vector3(0.11, rn.randf_range(1.1, 1.45), 0.11), wood, Vector3(0, 0.6, 0), Vector3(rn.randf_range(-0.09, 0.09), rn.randf(), rn.randf_range(-0.09, 0.09)))
			if i < n:
				var q := a.lerp(b, float(i + 1) / n); var y2: float = T.height_at(q.x, q.y)
				for h: float in [0.55, 0.95]:
					var A := Vector3(p.x, y + h, p.y); var B := Vector3(q.x, y2 + h, q.y)
					box.call(Transform3D(Basis.looking_at(B - A), (A + B) * 0.5), Vector3(0.012, 0.012, A.distance_to(B)), dark, Vector3.ZERO)
	post_line.call(at(cam, 40.0, -29.0), at(cam, 56.0, -13.0), 2.3); post_line.call(at(cam, 60.0, -1.0), at(cam, 90.0, 4.0), 2.6)
	# ---- деревья: молодые у дороги и лес на горизонте ----
	var TG := TownGreen.me
	var tree := func(p: Vector2, hgt: float, sp_: int, lod: int) -> void:
		var s: String = "ab"[sp_]; var L := TownGreen.lib("tree_%s.glb" % s); var mesh: Mesh = L["lod%d" % lod]; var g_: float = hgt / maxf(mesh.get_aabb().end.y, 1.0)
		var mi := MeshInstance3D.new(); mi.mesh = mesh; mi.transform = Transform3D(Basis(Vector3.UP, rn.randf() * TAU).scaled(Vector3(g_ * rn.randf_range(0.9, 1.15), g_, g_ * rn.randf_range(0.9, 1.15))), Vector3(p.x, T.height_at(p.x, p.y) - 0.05, p.y)); mi.lod_bias = 128.0
		for i in mesh.get_surface_count(): mi.set_surface_override_material(i, TG.mats["%s_%s" % [["leaf", "branch", "trunk"][TG._kind(mesh, i)], s]])
		W.add_child(mi)
	tree.call(at(cam, 52.0, -23.0), 5.4, 0, 1); tree.call(at(cam, 55.0, -26.0), 3.6, 1, 1); tree.call(at(cam, 74.0, -12.5), 4.8, 0, 1); tree.call(at(cam, 78.0, -11.0), 3.9, 1, 1)
	tree.call(at(cam, 88.0, -7.0), 4.2, 0, 1); tree.call(at(cam, 66.0, -19.0), 3.4, 1, 1); tree.call(at(cam, 60.0, 28.0), 6.0, 0, 1); tree.call(at(cam, 72.0, 31.0), 5.0, 1, 1); tree.call(at(cam, 95.0, 20.0), 5.5, 0, 2)
	for i in 34: tree.call(at(cam, rn.randf_range(40.0, 75.0), rn.randf_range(-34.0, -9.0)), rn.randf_range(0.7, 1.7), 1, 1)      # кусты
	for i in 150: tree.call(at(cam, rn.randf_range(330.0, 480.0), rn.randf_range(-36.0, 36.0)), rn.randf_range(5.0, 9.0), rn.randi() % 2, 2)
	# ---- краска Урала по эталону: песочная кабина, приглушённая синяя будка, сколы и ржавчина ----
	var n_ := 0
	for mi: MeshInstance3D in u.find_children("*", "MeshInstance3D", true, false):
		if mi.mesh == null: continue
		for i in mi.mesh.get_surface_count():
			var sm_ := mi.get_active_material(i) as ShaderMaterial; if sm_ == null or not sm_.resource_name in ["body", "van", "crane", "dark", "rubber"]: continue
			n_ += 1
			match sm_.resource_name:
				"body": sm_.set_shader_parameter("albedo", Color(0.80, 0.705, 0.50)); sm_.set_shader_parameter("chip", 0.52); sm_.set_shader_parameter("rust", 0.45); sm_.set_shader_parameter("fade", 0.3)
				"van", "crane": sm_.set_shader_parameter("albedo", Color(0.275, 0.475, 0.655)); sm_.set_shader_parameter("chip", 0.45); sm_.set_shader_parameter("rust", 0.45); sm_.set_shader_parameter("fade", 0.35)
				"dark": sm_.set_shader_parameter("chip", 0.5); sm_.set_shader_parameter("rust", 0.35)
				"rubber": sm_.set_shader_parameter("dusty", 1.35); sm_.set_shader_parameter("fade", 0.55)
	print("ДВОР: пучков ", G[0].size() + G[1].size() + G[2].size() + G[3].size(), " камней ", S[0].size() + S[1].size() + S[2].size() + S[3].size() + S[4].size(), " поверхностей краски ", n_)
