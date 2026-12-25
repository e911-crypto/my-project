class_name StoneField
extends Node3D
## Россыпь камня вокруг камеры: щебень 4–17 см вблизи, камень 16–62 см до 125 м, глыбы 0,45–1,9 м до 420 м. Место, размер и поворот считает шейдер
## (stone_scatter.gdshader), густоту — карта VegMap: в карьере густо и гнёздами, у подошвы уступов осыпью, на отвале по рыхлости, в степи — на гребнях и проплешинах.
const LAYERS := [      # участок м, штук на участок, появление/исчезновение, размер, тень
	{"cell": 8.0, "n": 640, "ring": Vector4(-1.0, 0.0, 28.0, 38.0), "size": Vector2(0.04, 0.17), "shadow": true},
	{"cell": 24.0, "n": 560, "ring": Vector4(-1.0, 0.0, 95.0, 125.0), "size": Vector2(0.16, 0.62), "shadow": true},
	{"cell": 72.0, "n": 620, "ring": Vector4(-1.0, 0.0, 330.0, 420.0), "size": Vector2(0.45, 1.90), "shadow": true},
	{"cell": 3.0, "n": 620, "ring": Vector4(-1.0, 0.0, 11.0, 16.0), "size": Vector2(0.012, 0.055), "shadow": true}]      # дресва под ногами и на дороге
const COPY := ["lf_hgt", "lf_col", "lf_aux", "lf_geo", "lf_sdf", "dg_rub_a", "ca_a", "cb_a", "nr_hole"]
var T: Terrain
var _l: Array[ScatterLayer] = []

func setup(t: Terrain) -> void:
	T = t; name = "StoneField"; var src := RockMat.ground_stone(); var tris := 0
	for q in LAYERS.size():
		var A: Dictionary = LAYERS[q]; var m := ShaderMaterial.new(); m.shader = load("res://shaders/stone_scatter.gdshader"); T.maps.mats.append(m)
		for s: String in ["rk_d", "rk_n", "rk_a"]: m.set_shader_parameter(s, src.get_shader_parameter(s))
		for s: String in COPY: m.set_shader_parameter(s, T.material.get_shader_parameter(s))
		m.set_shader_parameter("size_m", A.size); m.set_shader_parameter("jitter", A.cell / sqrt(float(A.n)) * 0.9); var L := ScatterLayer.new(self, A, [0, 1, 2].map(func(w: int) -> Mesh: return RockShapes.hull(w * 3 + 1) if q == 1 else RockShapes.small(w + q)), m, 6, A.shadow)
		if q == 0: L.extra = 7; L.extra_k = 0.55; m.set_shader_parameter("bare_k", 0.55)
		if q == 3: L.extra = 7; L.extra_k = 0.8; L.base = 0.75; m.set_shader_parameter("bare_k", 0.8); m.set_shader_parameter("road_k", 0.7)
		_l.append(L); tris += L.tris
	if VegMap.get_me() != null: VegMap.me.baked.connect(func() -> void: for L in _l: L.mat.set_shader_parameter("vm_b", VegMap.me.b))
	var S := StoneSense.new(); add_child(S); S.setup(self, T)      # те же камни — для колёс
	print("россыпь: граней вокруг камеры до ", tris)

func _process(_dt: float) -> void:
	var cam := get_viewport().get_camera_3d(); if cam == null: return
	var c := cam.global_position; var q := 2 if G.world == null or G.world.get("hud") == null else int(G.world.hud.settings.gfx); var alt := c.y - T.height_at(c.x, c.z); var nr: Variant = T.material.get_shader_parameter("nr_area")
	for k in _l.size(): _l[k].mat.set_shader_parameter("nr_area", nr); _l[k].tick(T, c, alt < _l[k].rad * 0.9 and (q == 2 or (q == 1 and k != 0)))
