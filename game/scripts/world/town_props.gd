class_name TownProps
extends Node3D
## Предметы благоустройства: фонари, лавки, урны, ограда, навесы, контейнеры, указатели — подробные модели (assets/models/town/props.glb),
## собранные в MultiMesh по участкам. Свет фонарей — прожекторы вниз, включаются в темноте вместе с группой night_lights.

static var me: TownProps = null
static var _mt := {}
var L := {}                 # сетки
var q := {}                 # id → [Transform3D]
var placed := {}            # то же после расстановки
var spots: Array = []       # [x, z, радиус] — занятые места (деревья рядом не сажаются)
var _led: Array = []; var _dark := false; var _t := 0.0
const TX := "res://assets/textures/props/"

static func ensure() -> TownProps:
	if me == null or not is_instance_valid(me): me = TownProps.new(); me.name = "TownProps"; G.world.add_child(me); me.L = TownGreen.lib("props.glb")
	return me

static func _p(c: Color, r: float, m := 0.0, gr := 0.5, tex := "", scl := 1.0, mode := 1, nk := 1.0) -> ShaderMaterial:
	var s := ShaderMaterial.new(); s.shader = load("res://shaders/prop.gdshader"); s.set_shader_parameter("col", c); s.set_shader_parameter("rough", r); s.set_shader_parameter("metal", m); s.set_shader_parameter("grime", gr); s.set_shader_parameter("mode", 0 if tex == "" else mode); s.set_shader_parameter("scl", scl); s.set_shader_parameter("nk", nk)
	if tex != "": for a: Array in [["tx_d", "diff"], ["tx_n", "nor"], ["tx_a", "arm"]]: s.set_shader_parameter(a[0], PBR.tex(tex, a[1]))
	if G.world != null: G.world.terrain.maps.bind(s)
	return s
static func _scan(n: String, m := 1.0, gr := 0.35, c := Color.WHITE) -> ShaderMaterial:
	var s := _p(c, 1.0, m, gr, "concrete_wall_003", 1.0, 2)
	for a: Array in [["tx_d", "_d"], ["tx_n", "_n"], ["tx_a", "_a"]]: s.set_shader_parameter(a[0], load(TX + n + a[1] + ".jpg"))
	return s
static func _em(c: Color, e: float) -> StandardMaterial3D:
	var s := StandardMaterial3D.new(); s.albedo_color = c * 0.8; s.roughness = 0.3; s.emission_enabled = true; s.emission = c; s.emission_energy_multiplier = 0.0; s.set_meta("e", e); return s
static func glass() -> Material:
	if not _mt.has("glass"): _mt.glass = TexLib.car_glass(Color(0.90, 0.95, 0.94), 0.45)
	return _mt.glass
static func mat(n: String) -> Material:
	if _mt.has(n): return _mt[n]
	var m: Material
	match n:
		"concrete": m = _p(Color(0.95, 0.95, 0.95), 0.9, 0.0, 0.5, "concrete_cast", 2.6)
		"steel": m = _p(Color(0.52, 0.535, 0.55), 0.46, 0.85, 0.40)
		"zinc": m = _p(Color(0.47, 0.485, 0.50), 0.55, 0.52, 0.25)
		"stainless": m = _p(Color(0.62, 0.61, 0.59), 0.24, 0.95, 0.2)
		"alu": m = _p(Color(0.40, 0.42, 0.44), 0.42, 0.55, 0.30)
		"dark": m = _p(Color(0.055, 0.058, 0.062), 0.5, 0.1, 0.45)
		"cast": m = _p(Color(0.035, 0.040, 0.038), 0.42, 0.35, 0.55)
		"bin_paint": m = _p(Color(0.045, 0.060, 0.055), 0.40, 0.2, 0.55)
		"frame": m = _p(Color(0.22, 0.24, 0.26), 0.42, 0.25, 0.40)
		"wood": m = _p(Color(0.92, 0.66, 0.44), 0.85, 0.0, 0.35, "oak_veneer_01", 1.0, 3, 1.6)
		"sheet_blue": m = _p(Color(0.055, 0.125, 0.265), 0.38, 0.1, 0.6)
		"sheet_green": m = _p(Color(0.060, 0.150, 0.095), 0.42, 0.1, 0.8)
		"waste_paint": m = _p(Color(0.055, 0.165, 0.085), 0.45, 0.1, 0.9)
		"waste_lid": m = _p(Color(0.050, 0.140, 0.080), 0.50, 0.0, 0.8)
		"rubber": m = _p(Color(0.035, 0.035, 0.035), 0.85, 0.0, 0.8)
		"soil": m = _p(Color(0.16, 0.115, 0.08), 0.95, 0.0, 0.0)
		"sand": m = _p(Color(0.62, 0.52, 0.38), 0.95, 0.0, 0.0)
		"white": m = _p(Color(0.80, 0.80, 0.78), 0.45, 0.0, 0.5)
		"yellow": m = _p(Color(0.80, 0.48, 0.02), 0.42, 0.0, 0.6)
		"sign_blue": m = _p(Color(0.018, 0.085, 0.27), 0.34, 0.0, 0.25)
		"red": m = _p(Color(0.58, 0.028, 0.020), 0.38, 0.0, 0.45)
		"shingle": m = _p(Color(0.62, 0.36, 0.27), 0.95, 0.0, 0.25, "asphalt_02", 0.7, 1, 1.6)
		"tank": m = _p(Color(0.74, 0.74, 0.71), 0.40, 0.0, 0.95)
		"sheet_roof": m = _p(Color(0.40, 0.42, 0.44), 0.42, 0.5, 0.5)
		"lcd": m = _p(Color(0.36, 0.42, 0.33), 0.25, 0.0, 0.1)
		"led": m = _em(Color(1.0, 0.95, 0.86), 9.0)
		"led_dim": m = _em(Color(1.0, 0.96, 0.90), 5.0)
		"led_green": m = _em(Color(0.1, 1.0, 0.3), 2.0); (m as StandardMaterial3D).emission_energy_multiplier = 2.0
		"lens": m = glass()
		"glass": m = glass()
		"security_camera_01", "industrial_wall_lamp", "utility_box_01", "utility_box_02", "water_manhole_cover", "concrete_road_barrier", "exterior_aircon_unit_01": m = _scan(n)
		"exterior_aircon_unit_02": m = _p(Color(0.10, 0.10, 0.11), 0.5, 0.4, 0.4)
		"wooden_picnic_table_bottom": m = _scan("picnic_bottom", 0.0)
		"wooden_picnic_table_table": m = _scan("picnic_top", 0.0)
		"security_camera_01_glass", "industrial_wall_lamp_glass": m = glass()
		_: m = _p(Color(0.5, 0.5, 0.5), 0.6)
	_mt[n] = m; return m

func _y(x: float, z: float) -> float: return G.world.terrain.height_at(x, z) + TownGround.top(x, z)
func put(id: String, xf: Transform3D) -> void:
	if not q.has(id): q[id] = []
	q[id].append(xf)
func add(id: String, x: float, z: float, rot := 0.0, r := 0.6, dy := 0.0) -> void: put(id, Transform3D(Basis(Vector3.UP, rot), Vector3(x, _y(x, z) + dy, z))); if r > 0.0: spots.append([x, z, r])
## Фонарь: консоль и свет направлены по +z, повёрнутому на rot
func lamp(x: float, z: float, rot: float, path := false) -> void:
	add("lamp_path" if path else "lamp_road", x, z, rot, 1.6 if path else 2.3); var y := _y(x, z); var b := Basis(Vector3.UP, rot)
	var s := SpotLight3D.new(); s.position = Vector3(x, y + (4.2 if path else 7.75), z) + b * Vector3(0, 0, 0.25 if path else 1.25); s.rotation = Vector3(-PI / 2, rot, 0); s.spot_angle = 74.0; s.spot_angle_attenuation = 0.7; s.spot_range = 13.0 if path else 24.0; s.spot_attenuation = 0.9
	s.light_energy = 5.0 if path else 14.0; s.light_color = Color(1.0, 0.93, 0.82); s.shadow_enabled = not path; s.distance_fade_enabled = true; s.distance_fade_begin = 160.0; s.distance_fade_shadow = 45.0; s.distance_fade_length = 40.0; s.add_to_group("night_lights"); s.visible = false; add_child(s)
## Ограда из рабицы с колючей проволокой по ломаной; gaps — разрывы [x, z, полуширина]
static var panels: Array = []      ## пролёты оград [a, b] — о них цепляется перекати-поле
func fence(pts: Array, gaps: Array = []) -> void:
	for i in pts.size() - 1:
		var a: Vector2 = pts[i]; var b: Vector2 = pts[i + 1]; var D := a.distance_to(b); var n := maxi(1, int(round(D / 2.5))); var d := (b - a) / D; var rot := -atan2(d.y, d.x)
		for j in n + 1:
			var p := a.lerp(b, float(j) / n); var cut := false
			for g: Array in gaps: if p.distance_to(Vector2(g[0], g[1])) < g[2] - 0.05: cut = true
			if not cut and (j < n or i == pts.size() - 2): put("fence_post", Transform3D(Basis(Vector3.UP, rot), Vector3(p.x, _y(p.x, p.y), p.y))); spots.append([p.x, p.y, 1.1])
			if j == n: continue
			var e := a.lerp(b, float(j + 1) / n); var c := (p + e) * 0.5; cut = false
			for g: Array in gaps: if c.distance_to(Vector2(g[0], g[1])) < g[2]: cut = true
			if cut: continue
			panels.append([p, e])
			var ya := _y(p.x, p.y); var yb := _y(e.x, e.y); var L2 := p.distance_to(e); var xa := Vector3(d.x * L2, yb - ya, d.y * L2) / 2.5; put("fence_rail", Transform3D(Basis(xa, Vector3.UP, Vector3(-d.y, 0, d.x)), Vector3(c.x, (ya + yb) * 0.5, c.y))); _wire.append([p, e, ya, yb])
var _wire := []
## Щиток-указатель на стойке: стрелки к объектам; arms — [текст, угол на объект]
func signpost(x: float, z: float, arms: Array) -> void:
	add("post_sign", x, z, 0.0, 1.6); var y := _y(x, z)
	for i in arms.size():
		var a: float = arms[i][1]; var dir := Vector3(sin(a), 0, cos(a)); var h := y + 2.52 - i * 0.24; var w: float = 0.42 + str(arms[i][0]).length() * 0.062
		var bs := Basis(dir, Vector3.UP, dir.cross(Vector3.UP)); var pm := ArrayMesh.new(); var st := SurfaceTool.new(); st.begin(Mesh.PRIMITIVE_TRIANGLES); var P := [Vector2(0.0, -0.095), Vector2(w - 0.09, -0.095), Vector2(w, 0.0), Vector2(w - 0.09, 0.095), Vector2(0.0, 0.095)]
		for s: float in [-0.012, 0.012]:
			for t in 3: for v: int in ([0, t + 1, t + 2] if s < 0.0 else [0, t + 2, t + 1]): st.set_normal(Vector3(0, 0, signf(s))); st.add_vertex(Vector3(P[v].x, P[v].y, s))
		for t in 5: var u: Vector2 = P[t]; var v: Vector2 = P[(t + 1) % 5]; var n := Vector3(v.y - u.y, u.x - v.x, 0).normalized(); for c: Array in [[u, -0.012], [v, 0.012], [v, -0.012], [u, -0.012], [u, 0.012], [v, 0.012]]: st.set_normal(n); st.add_vertex(Vector3(c[0].x, c[0].y, c[1]))
		st.commit(pm); var mi := MeshInstance3D.new(); mi.mesh = pm; mi.material_override = mat("sign_blue"); mi.transform = Transform3D(bs, Vector3(x, h, z) + dir * 0.035); add_child(mi)
		for s: float in [-1.0, 1.0]:
			var l := Label3D.new(); l.text = arms[i][0]; l.font_size = 64; l.pixel_size = 0.105 / 64.0; l.outline_size = 0; l.double_sided = false; l.modulate = Color(0.95, 0.95, 0.95); l.visibility_range_end = 45.0; l.transform = Transform3D(Basis(dir * s, Vector3.UP, (dir * s).cross(Vector3.UP)), Vector3(x, h, z) + dir * (0.035 + (w - 0.09) * 0.5) + (dir * s).cross(Vector3.UP) * 0.0135); add_child(l)

func flush() -> void:
	var n := 0; var t0 := Time.get_ticks_msec()
	for id: String in q:
		var by := {}
		for x: Transform3D in q[id]: var k := Vector2i(floori(x.origin.x / 48.0), floori(x.origin.z / 48.0)); if not by.has(k): by[k] = []
		for x: Transform3D in q[id]: by[Vector2i(floori(x.origin.x / 48.0), floori(x.origin.z / 48.0))].append(x)
		var ms: Mesh = L[id]
		if not ms.has_meta("tp"): ms.set_meta("tp", true); for i in ms.get_surface_count(): ms.surface_set_material(i, mat(ms.surface_get_material(i).resource_name))
		for k: Vector2i in by:
			var o := Vector3((k.x + 0.5) * 48.0, 0, (k.y + 0.5) * 48.0); var mm := MultiMesh.new(); mm.transform_format = MultiMesh.TRANSFORM_3D; mm.mesh = ms; mm.instance_count = by[k].size()
			for i in by[k].size(): var x: Transform3D = by[k][i]; x.origin -= o; mm.set_instance_transform(i, x)
			var mi := MultiMeshInstance3D.new(); mi.multimesh = mm; mi.position = o; mi.visibility_range_end = 420.0 if id.begins_with("lamp") or id in ["shelter", "smoke", "gazebo", "fence_post", "fence_rail"] else 190.0; add_child(mi); n += by[k].size()
	if not _wire.is_empty():
		var v := PackedVector3Array(); var uv := PackedVector2Array(); var nr := PackedVector3Array(); var tg := PackedFloat32Array(); var u := 0.0
		for w: Array in _wire:
			var a: Vector2 = w[0]; var b: Vector2 = w[1]; var d := (b - a).normalized(); var o := Vector3(-d.y, 0, d.x); var ln := a.distance_to(b)
			var P := [[a, w[2], 0.05, u], [b, w[3], 0.05, u + ln], [b, w[3], 2.19, u + ln], [a, w[2], 2.19, u]]
			for i: int in [0, 1, 2, 0, 2, 3]: var c: Array = P[i]; v.append(Vector3(c[0].x, c[1] + c[2], c[0].y) + o * 0.022); uv.append(Vector2(c[3], c[2])); nr.append(o); tg.append_array([d.x, 0.0, d.y, 1.0])
			u = fposmod(u + ln, 0.7071)
		var A := []; A.resize(Mesh.ARRAY_MAX); A[Mesh.ARRAY_VERTEX] = v; A[Mesh.ARRAY_TEX_UV] = uv; A[Mesh.ARRAY_NORMAL] = nr; A[Mesh.ARRAY_TANGENT] = tg; var am := ArrayMesh.new(); am.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, A)
		var m := ShaderMaterial.new(); m.shader = load("res://shaders/chainlink.gdshader"); var mi := MeshInstance3D.new(); mi.mesh = am; mi.material_override = m; mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF; add_child(mi)
	placed = q.duplicate(); q.clear(); _wire.clear(); print("благоустройство: предметов ", n, ", ", Time.get_ticks_msec() - t0, " мс")

func _process(dt: float) -> void:
	_t -= dt; if _t > 0.0: return
	_t = 1.0; var h: float = G.hour_f(); var dk := h >= 17.5 or h < 8.4
	if G.world.env_ctrl and G.world.env_ctrl.get("daylight") != null: dk = float(G.world.env_ctrl.daylight) * (1.0 - 0.6 * WeatherFront.me.st) < 0.22      # фотореле: под тучей темнеет раньше
	if dk == _dark: return
	_dark = dk
	for k: String in ["led", "led_dim"]: if _mt.has(k): _mt[k].emission_energy_multiplier = float(_mt[k].get_meta("e")) if dk else 0.0
