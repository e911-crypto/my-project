class_name FuelBoxes
extends RefCounted
## Мелочи у пожарных ящиков АЗС (кадр 127: гладкие коробки без деталей): уголки, рёбра, накладка с замком, лопата на крюках,
## просыпанный песок, пазы под вилы погрузчика и подписи с обеих сторон.

## p — середина низа ящика с песком, q — ящика с сорбентом; размеры коробов — из tools/town/fuel.py
static func dress(site: FuelSite, p: Vector3, q: Vector3) -> void:
	var k: Kit = Kit.new()
	var M: Dictionary = Kit.mats()
	var red: StandardMaterial3D = StandardMaterial3D.new()
	red.albedo_color = Color(0.42, 0.025, 0.02)
	red.roughness = 0.48
	var sand: StandardMaterial3D = StandardMaterial3D.new()
	sand.albedo_color = Color(0.58, 0.46, 0.30)
	sand.roughness = 0.95
	for sx: float in [-1.0, 1.0]:
		for sz: float in [-1.0, 1.0]:                      # уголок по рёбрам короба
			k.box(red, Vector3(0.045, 0.62, 0.005), p + Vector3(sx * 0.6045, 0.37, sz * 0.3775))
			k.box(red, Vector3(0.005, 0.62, 0.045), p + Vector3(sx * 0.6275, 0.37, sz * 0.3545))
			for y: float in [0.12, 0.37, 0.62]:
				k.cyl(M.steel, 0.007, 0.007, 0.006, p + Vector3(sx * 0.604, y, sz * 0.383), Vector3(PI / 2, 0, 0), 8)
	for sz: float in [-1.0, 1.0]:                           # два ребра жёсткости по длинной стороне и отбортовка дна
		k.box(red, Vector3(1.16, 0.035, 0.016), p + Vector3(0, 0.20, sz * 0.382))
		k.box(red, Vector3(1.16, 0.035, 0.016), p + Vector3(0, 0.55, sz * 0.382))
		k.box(M.dark_grey, Vector3(1.25, 0.03, 0.02), p + Vector3(0, 0.075, sz * 0.380))
	k.tube(M.steel, [p + Vector3(-0.50, 0.695, -0.392), p + Vector3(0.50, 0.695, -0.392)], 0.007, 8)      # ось петель крышки
	k.box(M.steel, Vector3(0.05, 0.12, 0.004), p + Vector3(0.30, 0.655, 0.392))                          # накладка и навесной замок
	k.tube(M.chrome, [p + Vector3(0.288, 0.612, 0.402), p + Vector3(0.288, 0.640, 0.404), p + Vector3(0.300, 0.650, 0.404), p + Vector3(0.312, 0.640, 0.404), p + Vector3(0.312, 0.612, 0.402)], 0.0035, 6)
	k.box(M.steel, Vector3(0.042, 0.036, 0.016), p + Vector3(0.30, 0.594, 0.402))
	# совковая лопата на крюках правого торца: черенок, тулейка, лоток с бортами
	var h: Vector3 = p + Vector3(0.665, 0.42, 0.0)
	var wood: StandardMaterial3D = StandardMaterial3D.new()
	wood.albedo_color = Color(0.55, 0.40, 0.24)
	wood.roughness = 0.75
	k.tube(wood, [h + Vector3(0, 0.02, -0.42), h + Vector3(0, 0.0, 0.0), h + Vector3(0, -0.02, 0.36)], 0.016, 10)
	k.tube(M.dark_grey, [h + Vector3(0, -0.018, 0.30), h + Vector3(0, -0.026, 0.46)], 0.021, 10)
	k.box(red, Vector3(0.006, 0.235, 0.30), h + Vector3(0.012, -0.03, 0.60), Vector3(0, 0.06, 0))
	for s: float in [-1.0, 1.0]:
		k.box(red, Vector3(0.035, 0.005, 0.27), h + Vector3(0.026, -0.03 + s * 0.116, 0.59), Vector3(0, 0.06, 0))
	for z: float in [-0.26, 0.20]:
		k.tube(M.steel, [h + Vector3(-0.036, -0.035, z), h + Vector3(0.0, -0.035, z), h + Vector3(0.024, -0.015, z), h + Vector3(0.024, 0.02, z)], 0.005, 6)
	k.ellipsoid(sand, 0.16, p + Vector3(0.34, 0.0, 0.52), Vector3(1.5, 0.10, 0.8), Vector3(0, 0.4, 0), 18)      # просыпь у переднего края
	k.ellipsoid(sand, 0.07, p + Vector3(0.08, 0.0, 0.50), Vector3(1.4, 0.12, 0.9), Vector3(0, -0.5, 0), 14)
	# ящик с сорбентом: цоколь с пазами под вилы, рёбра стенок, рёбра крышки, ручки
	k.box(M.dark_grey, Vector3(0.96, 0.05, 0.66), q + Vector3(0, 0.022, 0))
	for sx: float in [-1.0, 1.0]:
		for sz: float in [-1.0, 1.0]:
			k.box(M.black_paint, Vector3(0.20, 0.055, 0.012), q + Vector3(sx * 0.24, 0.082, sz * 0.3475))
		k.box(M.black_paint, Vector3(0.016, 0.03, 0.16), q + Vector3(sx * 0.508, 0.56, 0.0))
		k.tube(M.steel, [q + Vector3(sx * 0.505, 0.50, -0.08), q + Vector3(sx * 0.545, 0.47, -0.08), q + Vector3(sx * 0.545, 0.47, 0.08), q + Vector3(sx * 0.505, 0.50, 0.08)], 0.006, 8)
	for x: float in [-0.36, -0.12, 0.12, 0.36]:
		k.box(M.black_paint, Vector3(0.05, 0.012, 0.60), q + Vector3(x, 0.779, 0))
	for sz: float in [-1.0, 1.0]:
		for x: float in [-0.44, -0.02, 0.02, 0.44]:
			k.box(M.yellow, Vector3(0.024, 0.46, 0.014), q + Vector3(x, 0.40, sz * 0.353))
	k.build(site).name = "ящики"
	site._txt("ПЕСОК", p + Vector3(0, 0.40, -0.392), PI, 0.17, Color(0.95, 0.95, 0.95))
	site._txt("0,5 м³ · ПК-3", p + Vector3(0, 0.27, -0.392), PI, 0.07, Color(0.95, 0.95, 0.95))
	site._txt("СОРБЕНТ · ЛАРН", q + Vector3(0, 0.36, -0.362), PI, 0.09, Color(0.08, 0.08, 0.08))
