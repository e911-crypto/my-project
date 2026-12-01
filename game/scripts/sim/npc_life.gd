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
	# повара работают внутри столовой (CanteenLife) — снаружи не дублируются
	var pool: Array = G.staff.people.filter(func(p): return p.crew in ["А", "Б"] and p.dept != "canteen")
	pool.shuffle()
	for p in pool.slice(0, 18):
		var w := Warehouse.Worker.new(p, Color(0.15, 0.17, 0.2), Color(0.25, 0.25, 0.3))
		w.visible = false; add_child(w)
		var n := {"person": p, "w": w, "smoker": p.get("cunning", 0.3) > 0.45 or randf() < 0.3}
		npcs.append(n)
		_life(n)
	if G.world.args.has("chatdemo"): _chat_demo()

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
		var dest: Vector3; var stay := 600.0; var social := true
		if _meal_time(): dest = _y(CANTEEN + Vector3(randf_range(-3, 3), 0, randf_range(-1, 1))); stay = 1500.0
		elif n.smoker and randf() < 0.4: dest = _y(_pick("smoke")); stay = 420.0
		elif p.get("sociable", 0.5) > 0.6 and randf() < 0.5: dest = _y(_pick("gazebo")); stay = 1200.0
		elif p.get("stamina", 0.6) > 0.75 and randf() < 0.3: dest = _y(_pick("sport")); stay = 900.0; social = false
		else: dest = _y(_pick("yard")); stay = 300.0
		await w.walk_to(dest)
		if _meal_time() and dest.distance_to(CANTEEN) < 6.0: w.visible = false   # зашёл в столовую
		if w.visible and social: await _chat(w, p, stay * randf_range(0.6, 1.4))
		else: await get_tree().create_timer(stay * randf_range(0.6, 1.4), false).timeout
		if not w.visible: w.position = _y(CANTEEN); w.visible = true

## Беседа (курилка, беседка, дворик): стоящие рядом (до 3 м) поворачиваются друг к другу — двое лицом к лицу, трое и
## больше по кругу к его центру; говорят по очереди (реплика 1,8–5,2 с, без записей в журнале), слушающие кивают и
## стоят в своей манере (руки скрещены, рука на поясе) — жесты задаёт Warehouse.Worker. Подходя, держит дистанцию ~1 м.
func _chat(w, p: Dictionary, dur: float) -> void:
	var me: String = G.staff.short(p)
	var nb = _near(w, 0.8)
	if nb != null:                                                    # не вплотную к соседу — отойти на ~1 м
		var away: Vector3 = w.global_position - nb.global_position; away.y = 0.0
		if away.length() < 0.05: away = Vector3(randf_range(-1, 1), 0, randf_range(-1, 1))
		await w.walk_to(_y(nb.global_position + away.normalized() * 1.05))
	var left := dur
	while left > 0.0 and is_instance_valid(w) and w.visible:
		var grp := _group(w, 3.0)
		if not grp.is_empty():
			var c: Vector3 = w.global_position
			for o in grp: c += o.global_position
			c /= float(grp.size() + 1)
			var to: Vector3 = c - w.global_position
			if Vector2(to.x, to.z).length() > 0.15 and absf(angle_difference(w.rotation.y, atan2(to.x, to.z))) > 0.25: w.face(atan2(to.x, to.z))
			var now := Staff.now_ms(); var busy := false
			for o in grp:
				if int(Staff.talk_until.get(G.staff.short(o.person), 0)) > now: busy = true; break
			if not busy and int(Staff.talk_until.get(me, 0)) <= now and randf() < 0.45:
				Staff.talk_until[me] = now + randi_range(1800, 5200)
		var stp := randf_range(1.5, 3.5)
		await get_tree().create_timer(stp, false).timeout
		left -= stp

func _group(w, r: float) -> Array:
	var out: Array = []
	for n in npcs:
		var o = n.w
		if o == w or not is_instance_valid(o) or not o.visible or o.walking: continue
		if (o.global_position as Vector3).distance_to(w.global_position) < r: out.append(o)
	return out

func _near(w, r: float):
	var best = null; var bd := r
	for o in _group(w, r):
		var d: float = (o.global_position as Vector3).distance_to(w.global_position)
		if d < bd: bd = d; best = o
	return best

## Отладка (--chatdemo): четверо в беседке сразу беседуют по кругу (для кадров жестов и кивков)
func _chat_demo() -> void:
	var tip := 165.47 + 22 * 2.44
	var c := Vector3(287 - 13, 0, tip + 15)
	var pool: Array = G.staff.people.filter(func(p): return p.crew in ["А", "Б"] and p.dept != "canteen")
	for i in 4:
		var p: Dictionary = pool[(i * 7 + 3) % pool.size()]
		var w := Warehouse.Worker.new(p, Color(0.15, 0.17, 0.2), Color(0.25, 0.25, 0.3)); add_child(w)
		var a := TAU * float(i) / 4.0 + 0.3
		w.position = _y(c + Vector3(cos(a), 0, sin(a)) * randf_range(0.95, 1.15)); w.rotation.y = a + PI * 0.5
		npcs.append({"person": p, "w": w, "smoker": false})
		print("CHATDEMO ", G.staff.short(p), " ", w.position)
		_chat(w, p, 3600.0)
