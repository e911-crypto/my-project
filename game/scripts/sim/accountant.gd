class_name AccountantVisit
extends Node
## В конце каждой вахты на проект приезжает бухгалтер Чепелева Татьяна (деловая молодая особа): въезд через КПП,
## АБК — приём всей пачки актов списания за отчётный период по реестру, отъезд обратно (покидает проект).

const DAYS := [14, 29]
const WRITE_OFF_TYPES := ["write_off_act", "tire_act", "component_swap_act", "teeth_act"]
var person := {"id": 9001, "name": "Чепелева Татьяна", "position": "Бухгалтер", "crew": "day", "dept": "accounting", "female": true,
	"hair": Color(0.2, 0.12, 0.08), "hair_style": "long_wavy", "look": "Деловая молодая особа, длинные тёмно-каштановые волнистые волосы, тёмное пальто, папка-планшет", "diligence": 0.95}
var done := {}
var last_s := ""       # конец предыдущего отчётного периода
var collected := {}    # номера уже переданных актов

func _ready() -> void:
	G.hour_passed.connect(_on_hour)

func _on_hour(d: Dictionary) -> void:
	var key := "%d|%d" % [d.month, d.day]
	if d.day in DAYS and d.hour == 10 and not done.has(key):
		done[key] = true; visit()

func visit() -> void:
	var fs: FieldService = G.world.get("field")
	# служебный автомобиль из города: въезд через КПП к АБК
	var car := AuxVehicle.create(Fleet.spec({"number": "БУХ", "kind": "hilux", "model": "Служебный автомобиль бухгалтерии"}))
	G.world.add_child(car); car._setup_driver(); car.place(Vector3(560, 0, 112), -PI / 2.0); car.parked = false
	car.status_text = "Бухгалтерия: въезд на проект"
	G.add_log("КПП", "На проект прибыла бухгалтер Чепелева Т. — приём актов списания за отчётный период", "info")
	await car.drive_to("DISP", [Vector3(196, 0, 150)], 10.0)
	car.status_text = "Бухгалтерия: стоянка у АБК"
	var w := Warehouse.Worker.new(person, Color(0.12, 0.12, 0.16), Color(0.12, 0.12, 0.16)); G.world.add_child(w)
	w.global_position = car.global_position + car.global_transform.basis.x * 1.4
	var clip := MeshInstance3D.new(); var bm := BoxMesh.new(); bm.size = Vector3(0.24, 0.32, 0.02); var cm := StandardMaterial3D.new(); cm.albedo_color = Color(0.2, 0.25, 0.4); bm.material = cm
	clip.mesh = bm; clip.position = Vector3(0.12, 1.0, 0.18); clip.rotation.x = -0.5; w.add_child(clip)   # папка-планшет
	await w.walk_to(Vector3(170, G.world.terrain.height_at(170, 160), 159.5))
	w.visible = false
	await get_tree().create_timer(2400.0, false).timeout   # приём документов в АБК (~40 мин)
	var acts: Array = G.docs.docs.filter(func(d): return d.type in WRITE_OFF_TYPES and not collected.has(d.no))
	var rows := []
	for a in acts:
		rows.append([a.no, a.title, a.t, a.get("unit", ""), "подписи: %d" % a.signatures.size() + ("" if G.docs.is_valid(a) else " — НЕДЕЙСТВИТЕЛЕН")])
		collected[a.no] = true
	var reg: Dictionary = G.docs.create("writeoff_handover", {"responsible": {"name": person.name, "position": "Бухгалтер"}, "columns": ["№ акта", "Документ", "Дата", "Ед. техники", "Примечание"], "rows": rows,
		"fields": {"Отчётный период": "%s — %s" % [last_s if last_s != "" else "начало вахты", G.format_time()], "Передано актов": str(acts.size()),
			"Недействительных (без подписей)": str(acts.filter(func(a): return not G.docs.is_valid(a)).size()), "Место": "АБК проекта «Ёшлик-1»"}})
	G.docs.sign(reg, G.staff.on_duty("Старший механик"), "Передал"); G.docs.sign(reg, G.staff.on_duty("Кладовщица ГСМ"), "Передала")
	G.docs.sign(reg, person, "Приняла (бухгалтерия)")
	last_s = G.format_time()
	G.add_log("Бухгалтерия", "Чепелева Т. приняла %d актов списания по реестру %s" % [acts.size(), reg.no], "good")
	w.visible = true
	await w.walk_to(car.global_position + car.global_transform.basis.x * 1.4)
	w.queue_free()
	car.status_text = "Бухгалтерия: отъезд"
	await car.drive_to("OUT", [], 12.0)
	G.add_log("КПП", "Бухгалтер Чепелева Т. покинула проект", "info")
	car.queue_free()
