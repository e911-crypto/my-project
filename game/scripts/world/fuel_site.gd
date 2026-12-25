class_name FuelSite
extends Node3D
## АЗС карьерной техники (assets/models/town/fuel.glb, собирается tools/town/fuel.py): плиты со швами и лоток с решёткой, навес на двутаврах с кассетным фризом и рейкой,
## две скоростные колонки с табло, два резервуара РГС-50 в обваловании, площадка обслуживания, трубопроводы с задвижками, операторская. Табло показывает настоящую выдачу топлива.
const DIR := "fuel.glb"
var o := Vector3.ZERO; var y := 0.0; var lcd: Array = []; var _t := 0.0; var _sum := -1.0

static func build(par: Node3D, at: Vector3, gy: float) -> FuelSite:
	var f := FuelSite.new(); f.name = "FuelSite"; f.o = at; f.y = gy; par.add_child(f); f._make(); return f

func _put(L: Dictionary, id: String, p: Vector3, rot := 0.0, far := 900.0) -> MeshInstance3D:
	var ms: Mesh = L[id]
	if not ms.has_meta("tp"):
		ms.set_meta("tp", true)
		for i in ms.get_surface_count(): ms.surface_set_material(i, TownProps.mat(ms.surface_get_material(i).resource_name))
	var mi := MeshInstance3D.new(); mi.mesh = ms; mi.transform = Transform3D(Basis(Vector3.UP, rot), p); mi.visibility_range_end = far; add_child(mi); return mi

func _txt(s: String, p: Vector3, rot: float, h: float, c: Color, w := 0.0) -> Label3D:
	var l := WastePad._t(self, s, p, rot, h, c, w); l.visibility_range_end = 260.0; return l

func _box(c: Vector3, s: Vector3) -> void:
	var b := CollisionShape3D.new(); var sh := BoxShape3D.new(); sh.size = s; b.shape = sh; b.position = c; get_node("body").add_child(b)

func _make() -> void:
	TownProps.ensure(); var L := TownGreen.lib(DIR); var c := Vector3(o.x, y, o.z); var red := Color(0.62, 0.03, 0.025); var top := y + 0.30
	var body := StaticBody3D.new(); body.name = "body"; add_child(body)
	for id: String in ["slab", "drain", "columns", "canopy", "island", "pipes"]: _put(L, id, c)
	for dx: float in [-2.2, 2.2]:
		_put(L, "pump", Vector3(o.x + dx, top + 0.18, o.z), 0.0, 300.0); _box(Vector3(o.x + dx, top + 1.2, o.z), Vector3(1.3, 2.05, 0.7))
		for s: float in [-1.0, 1.0]:
			var r := 0.0 if s > 0.0 else PI; var q := Vector3(o.x + dx, top + 0.18, o.z)
			for i in 3: lcd.append(_txt("0.00", q + Vector3(-0.17 * s + 0.0, [1.655, 1.555, 1.455][i], 0.2735 * s), r, 0.058, Color(0.03, 0.05, 0.03)))
			_txt("ДТ-З-К5", q + Vector3(0, 1.95, 0.317 * s), r, 0.11, Color(0.95, 0.95, 0.95)); _txt("КОЛОНКА № %d" % (1 if dx < 0.0 else 2), q + Vector3(0, 1.02, 0.3015 * s), r, 0.055, Color(0.1, 0.1, 0.1))
	for dx: float in [-4.55, 4.55]:
		for s: float in [-0.62, 0.62]: _put(L, "bollard", Vector3(o.x + dx, top + 0.18, o.z + s), 0.0, 220.0)
	for dx: float in [-3.75, -3.45, 3.6]: _put(L, "extin", Vector3(o.x + dx, top + 0.18, o.z + 0.25), dx, 120.0)
	_put(L, "ground_reel", Vector3(o.x, top + 0.18, o.z), 0.0, 160.0)
	for x: float in [-16.0, 16.0]:
		for z: float in [-10.5, 10.5]:
			_box(Vector3(o.x + x, y + 4.7, o.z + z), Vector3(1.05, 9.0, 1.05))
			for d: Vector2 in [Vector2(-0.95, -0.95), Vector2(0.95, -0.95), Vector2(-0.95, 0.95), Vector2(0.95, 0.95)]: _put(L, "bollard", Vector3(o.x + x + d.x, top, o.z + z + d.y), 0.0, 220.0)
	for s: float in [-1.0, 1.0]:
		_txt("АЗС КАРЬЕРНОЙ ТЕХНИКИ", Vector3(o.x, y + 9.33, o.z + s * 11.076), 0.0 if s > 0.0 else PI, 0.46, red); _txt("ДИЗЕЛЬНОЕ ТОПЛИВО", Vector3(o.x + s * 17.076, y + 9.33, o.z), s * PI / 2, 0.42, red)
	SunBounce.canopy(self, c, Vector2(34, 22), top, y + 8.92)
	for lx: float in [-10.0, 0.0, 10.0]:
		for lz: float in [-5.0, 5.0]:
			var sp := SpotLight3D.new(); sp.position = Vector3(o.x + lx, y + 8.95, o.z + lz); sp.rotation.x = -PI / 2; sp.spot_angle = 68.0; sp.spot_angle_attenuation = 0.8; sp.spot_range = 20.0; sp.spot_attenuation = 0.9; sp.light_energy = 12.0; sp.light_color = Color(1.0, 0.96, 0.90)
			sp.shadow_enabled = lx == 0.0; sp.distance_fade_enabled = true; sp.distance_fade_begin = 220.0; sp.distance_fade_shadow = 60.0; sp.distance_fade_length = 40.0; sp.add_to_group("night_lights"); sp.visible = false; add_child(sp)
	# резервуарный парк
	var tz := o.z + 19.0; var g := y + 0.02; _put(L, "bund", Vector3(o.x, g, tz)); _put(L, "walk", Vector3(o.x, g, tz + 1.78))
	for s: float in [-1.0, 1.0]: _box(Vector3(o.x, y + 0.45, tz + s * 3.6), Vector3(35.4, 0.9, 0.2)); _box(Vector3(o.x + s * 17.6, y + 0.45, tz), Vector3(0.2, 0.9, 7.0))
	for i in 2:
		var tx := o.x - 7.0 + i * 14.0; _put(L, "tank", Vector3(tx, g, tz)); _box(Vector3(tx, g + 2.05, tz), Vector3(11.0, 2.4, 2.4))
		var by := g + 2.05
		_txt("ДТ-З-К5 · 50 м³", Vector3(tx + 2.1, by + 0.36, tz - 1.170), PI, 0.30, Color(0.08, 0.08, 0.08)); _txt("ОГНЕОПАСНО", Vector3(tx - 2.2, by + 0.36, tz - 1.170), PI, 0.34, red); _txt("РГС-50 № %d" % (i + 1), Vector3(tx, by - 0.14, tz - 1.216), PI, 0.20, Color(0.08, 0.08, 0.08))
	# операторская и пожарный пост
	var ox := o.x - 18.2; var oz := o.z - 12.2; _put(L, "booth", Vector3(ox, top, oz), 0.0, 700.0); _box(Vector3(ox, top + 1.45, oz), Vector3(3.3, 2.9, 2.5)); _txt("ОПЕРАТОРСКАЯ", Vector3(ox - 0.4, top + 2.50, oz + 1.192), 0.0, 0.17, red)
	_put(L, "sandbox", Vector3(ox + 5.6, top, oz + 0.2), 0.0, 260.0); _txt("ПЕСОК", Vector3(ox + 5.6, top + 0.40, oz + 0.582), 0.0, 0.17, Color(0.95, 0.95, 0.95)); _put(L, "spillbox", Vector3(ox + 7.3, top, oz + 0.2), 0.0, 260.0); _txt("СОРБЕНТ · ЛАРН", Vector3(ox + 7.3, top + 0.36, oz + 0.556), 0.0, 0.09, Color(0.06, 0.06, 0.06))
	FuelBoxes.dress(self, Vector3(ox + 5.6, top, oz + 0.2), Vector3(ox + 7.3, top, oz + 0.2))

func _process(dt: float) -> void:
	_t -= dt; if _t > 0.0: return
	_t = 0.5; var fs = G.world.fuel_station; if fs == null: return
	var v: float = fs.last_l if "last_l" in fs else 0.0
	if v == _sum: return
	_sum = v
	for i in lcd.size(): (lcd[i] as Label3D).text = ("%.2f" % v) if i % 3 == 0 else (("%.0f" % (v * 0.84)) if i % 3 == 1 else "%04.0f" % fmod(v * 7.0, 9999.0))
