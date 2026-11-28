class_name Staff
extends RefCounted
## Штатное расписание: ФИО, должность, бригада (А/Б), закреплённая техника, индивидуальный характер.
## Все имена вымышленные. Характер определяет поведение: добросовестность, склонность хитрить, навык, выносливость.

const MALE_FIRST := ["Ерлан", "Асхат", "Нурлан", "Данияр", "Бауыржан", "Ержан", "Канат", "Марат", "Руслан", "Тимур", "Сергей", "Алексей", "Дмитрий", "Андрей", "Виктор", "Олег", "Игорь", "Максим", "Азамат", "Арман", "Санжар", "Жандос", "Галым", "Нуржан", "Евгений", "Павел", "Владимир", "Константин", "Ильяс", "Медет"]
const MALE_LAST := ["Ахметов", "Касымов", "Сулейменов", "Жумабаев", "Исмаилов", "Оспанов", "Тулегенов", "Нурпеисов", "Абдрахманов", "Сейтказин", "Иванов", "Петренко", "Ковалёв", "Смирнов", "Морозов", "Белов", "Кузнецов", "Шевченко", "Байжанов", "Есенов", "Мукашев", "Рахимжанов", "Ермеков", "Сагинтаев", "Литвинов", "Гончаренко", "Захаров", "Бекмуханов", "Ибраев", "Карибаев"]
const PATRON := ["Серикович", "Маратович", "Кайратович", "Нурланович", "Ерланович", "Сергеевич", "Александрович", "Викторович", "Болатович", "Асанович", "Петрович", "Олегович"]

var people: Array = []
var rng := RandomNumberGenerator.new()

func _init() -> void:
	rng.seed = 2026
	# ключевые постоянные персонажи
	_add("Сейткали Айгерим Нурлановна", "Горный диспетчер", "А", {"look": "Молодая девушка, шатенка, стрижка каре", "female": true}, "dispatch")
	_add("Ковальчук Анастасия Игоревна", "Горный диспетчер", "Б", {"look": "Молодая девушка, блондинка, длинные волосы", "female": true}, "dispatch")
	_add("Булбул", "Повар столовой", "day", {"look": "Женщина азиатской внешности, полного телосложения, бейдж «Булбул»", "female": true}, "canteen")
	_add("Омарова Гульнара Ахметовна", "Фельдшер медпункта", "А", {"female": true}, "med")
	_add("Лесная Ирина Павловна", "Фельдшер медпункта", "Б", {"female": true}, "med")
	# руководство и ИТР (дневной режим)
	_add(_name(), "Директор проекта", "day", {}, "admin")
	_add(_name(), "Главный механик", "day", {}, "rmb")
	_add(_name(), "Механик по вспомогательной технике", "day", {}, "rmb")
	_add(_name(), "Начальник отдела снабжения", "day", {}, "supply")
	_add(_name(), "Инженер по охране труда и промбезопасности", "day", {}, "hse")
	for crew in ["А", "Б"]:
		_add(_name(), "Электрик", crew, {}, "rmb")
		_add(_name(), "Горный мастер", crew, {}, "pit")
		_add(_name(), "Механик РМУ (мастер)", crew, {}, "rmb")
		for i in 2: _add(_name(), "Слесарь-ремонтник", crew, {}, "rmb")
		_add(_name(), "Электрогазосварщик", crew, {}, "rmb")
		_add(_name(), "Шиномонтажник", crew, {}, "tire")
		_add(_name(), "Кладовщик", crew, {}, "store")
		_add(_name(), "Водитель вахтового автобуса", crew, {}, "bus")
		_add(_name(), "Водитель ПРМ", crew, {"unit": "ПРМ"}, "rmb")
		_add(_name(), "Водитель УАЗ", crew, {"unit": "УАЗ-%d" % (1 if crew == "А" else 2)}, "rmb")
		_add(_name(), "Машинист погрузчика", crew, {"unit": "ZL50G-1"}, "rmb")
		for e in ["ЭКС-1", "ЭКС-2"]: _add(_name(), "Машинист экскаватора", crew, {"unit": e}, "pit")
		for t in ["715", "716", "717", "718", "719", "720", "721", "722", "723", "724"]: _add(_name(), "Водитель карьерного самосвала", crew, {"unit": t}, "pit")
		for d in ["SD32-1", "SD32-2"]: _add(_name(), "Машинист бульдозера", crew, {"unit": d}, "pit")

func _name() -> String:
	return "%s %s %s" % [MALE_LAST[rng.randi() % MALE_LAST.size()], MALE_FIRST[rng.randi() % MALE_FIRST.size()], PATRON[rng.randi() % PATRON.size()]]

func _add(name: String, pos: String, crew: String, extra: Dictionary, dept: String) -> void:
	var p := {
		"id": people.size() + 1, "name": name, "position": pos, "crew": crew, "dept": dept, "unit": extra.get("unit", ""),
		"female": extra.get("female", false), "look": extra.get("look", ""),
		# характер (0..1)
		"diligence": rng.randf_range(0.35, 1.0),   # добросовестность
		"cunning": rng.randf_range(0.0, 0.8),      # склонность хитрить и отлынивать
		"skill": rng.randf_range(0.4, 1.0),        # квалификация
		"stamina": rng.randf_range(0.5, 1.0),      # выносливость
		"sociable": rng.randf_range(0.0, 1.0),     # общительность
		# состояние
		"fatigue": rng.randf_range(0.05, 0.25), "sleep_h": 7.0, "admitted": true,
	}
	people.append(p)

func short(p: Dictionary) -> String:
	var parts: PackedStringArray = p.name.split(" ")
	if parts.size() >= 3: return "%s %s.%s." % [parts[0], parts[1].substr(0, 1), parts[2].substr(0, 1)]
	return p.name

func by_unit(unit: String, crew: String) -> Dictionary:
	for p in people: if p.unit == unit and p.crew == crew: return p
	return {}

func by_position(pos: String, crew: String) -> Dictionary:
	for p in people: if p.position == pos and (p.crew == crew or p.crew == "day"): return p
	return {}

## Ответственный за текущую смену по должности
func on_duty(pos: String) -> Dictionary:
	var si: Dictionary = G.shift_info()
	var crew: String = si.crew if si.crew != "" else G.day_crew_at(G.total_minutes())
	return by_position(pos, crew)
