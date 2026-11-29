class_name NpcLife
extends Node
## П.92 — жизнь вахтового городка: свободные от смены работники по распорядку и характеру.
## Сон по своему графику (дневная бригада — ночью, ночная — днём до 14:00), приём пищи в столовой,
## курилки (курящие), спортплощадка и беседка (общительные), остановка перед сменой, прогулки по дворикам.

const CANTEEN := Vector3(228, 0, 160)
const STOP := Vector3(248, 0, 152)
var npcs: Array = []    # {person, w, busy}
var spots := {}

func setup() -> void:
	var o := Vector3(287, 0, 160)
	var tip := 165.47 + 22 * 2.44
	spots = {"exit": [Vector3(o.x - 26.8, 0, tip + 4), Vector3(o.x, 0, tip + 4), Vector3(o.x + 26.8, 0, tip + 4), Vector3(o.x - 38, 0, 161), Vector3(o.x + 38, 0, 161)],
		"smoke": [Vector3(o.x - 40, 0, tip + 13), Vector3(o.x + 40, 0, tip + 13)], "gazebo": [Vector3(o.x - 13, 0, tip + 15)], "sport": [Vector3(o.x + 13, 0, tip + 14)],
		"yard": [Vector3(o.x - 13.4, 0, 185), Vector3(o.x - 13.4, 0, 205), Vector3(o.x + 13.4, 0, 190), Vector3(o.x + 13.4, 0, 210)]}
	for p in G.staff.people.filter(func(x): return x.dept == "canteen" and x.position == "Повар"):
		var cw := Warehouse.Worker.new(p, Color(0.96, 0.96, 0.97), Color(0.96, 0.96, 0.97)); cw.visible = false; add_child(cw)
		_cook(p, cw)
	var pool: Array = G.staff.people.filter(func(p): return p.crew in ["А", "Б"] and p.dept != "canteen")
	pool.shuffle()
	for p in pool.slice(0, 18):
		var w := Warehouse.Worker.new(p, Color(0.15, 0.17, 0.2), Color(0.25, 0.25, 0.3))
		w.visible = false; add_child(w)
		var n := {"person": p, "w": w, "smoker": p.get("cunning", 0.3) > 0.45 or randf() < 0.3}
		npcs.append(n)
		_life(n)

## Повар дежурной бригады: продукты от заднего входа, встреча у входа в часы приёма пищи, перерыв на крыльце
func _cook(p: Dictionary, w) -> void:
	var back_door := Vector3(234, 0, 178); var door := Vector3(226, 0, 160); var porch := Vector3(222, 0, 159)
	await get_tree().create_timer(randf_range(5.0, 90.0), false).timeout
	while is_instance_valid(w):
		if _off_duty(p) or _asleep(p):
			w.visible = false; await get_tree().create_timer(600.0, false).timeout; continue
		if not w.visible: w.position = _y(door); w.visible = true
		if _meal_time():
			await w.walk_to(_y(door + Vector3(randf_range(-1.5, 1.5), 0, -1.0))); await w.work(600.0)
		elif randf() < 0.6:
			await w.walk_to(_y(back_door)); w.hold(_box_mesh()); await w.walk_to(_y(door + Vector3(2, 0, 8))); w.hold(null); w.visible = false
			await get_tree().create_timer(randf_range(600.0, 1500.0), false).timeout; w.visible = true
		else:
			await w.walk_to(_y(porch)); await get_tree().create_timer(420.0, false).timeout   # перерыв на крыльце

var _bm: Mesh
func _box_mesh() -> Mesh:
	if _bm == null:
		var b := BoxMesh.new(); b.size = Vector3(0.45, 0.3, 0.35); var m := StandardMaterial3D.new(); m.albedo_color = Color(0.7, 0.55, 0.35); b.material = m; _bm = b
	return _bm

func _off_duty(p: Dictionary) -> bool:
	var si: Dictionary = G.shift_info()
	return si.crew != p.crew

func _asleep(p: Dictionary) -> bool:
	var h: float = G.hour_f()
	var day_crew: bool = G.day_crew_at(G.total_minutes()) == p.crew
	return (h >= 22.5 or h < 6.3) if day_crew else (h >= 8.3 and h < 14.0)

func _meal_time() -> bool:
	var h: float = G.hour_f()
	return (h >= 6.75 and h < 7.25) or (h >= 12.0 and h < 13.0) or (h >= 19.75 and h < 20.5) or (h >= 0.0 and h < 0.5)

func _pick(key: String) -> Vector3:
	var a: Array = spots[key]
	return a[randi() % a.size()] + Vector3(randf_range(-2.0, 2.0), 0, randf_range(-2.0, 2.0))

func _y(p: Vector3) -> Vector3: return Vector3(p.x, G.world.terrain.height_at(p.x, p.z), p.z)

func _life(n: Dictionary) -> void:
	var w: Warehouse.Worker = n.w; var p: Dictionary = n.person
	await get_tree().create_timer(randf_range(1.0, 120.0), false).timeout
	while is_instance_valid(w):
		# на смене или спит — внутри городка/на объекте (не виден)
		if not _off_duty(p) or _asleep(p):
			if w.visible:
				await w.walk_to(_y(_pick("exit"))); w.visible = false
			await get_tree().create_timer(300.0, false).timeout
			continue
		if not w.visible:
			w.position = _y(_pick("exit")); w.visible = true
		var dest: Vector3; var stay := 600.0
		if _meal_time(): dest = _y(CANTEEN + Vector3(randf_range(-3, 3), 0, randf_range(-1, 1))); stay = 1500.0
		elif n.smoker and randf() < 0.4: dest = _y(_pick("smoke")); stay = 420.0
		elif p.get("sociable", 0.5) > 0.6 and randf() < 0.5: dest = _y(_pick("gazebo")); stay = 1200.0
		elif p.get("stamina", 0.6) > 0.75 and randf() < 0.3: dest = _y(_pick("sport")); stay = 900.0
		else: dest = _y(_pick("yard")); stay = 300.0
		await w.walk_to(dest)
		if _meal_time() and dest.distance_to(CANTEEN) < 6.0: w.visible = false   # зашёл в столовую
		await get_tree().create_timer(stay * randf_range(0.6, 1.4), false).timeout
		if not w.visible: w.position = _y(CANTEEN); w.visible = true
