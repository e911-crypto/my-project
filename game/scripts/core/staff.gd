class_name Staff
extends RefCounted
## Штатное расписание: ФИО, должность, бригада (А/Б), закреплённая техника, индивидуальный характер.
## Все имена вымышленные. Характер определяет поведение: добросовестность, склонность хитрить, навык, выносливость.

const MALE_FIRST := ["Ерлан", "Асхат", "Нурлан", "Данияр", "Бауыржан", "Ержан", "Канат", "Марат", "Руслан", "Тимур", "Сергей", "Алексей", "Дмитрий", "Андрей", "Виктор", "Олег", "Игорь", "Максим", "Азамат", "Арман", "Санжар", "Жандос", "Галым", "Нуржан", "Евгений", "Павел", "Владимир", "Константин", "Ильяс", "Медет"]
const MALE_LAST := ["Ахметов", "Касымов", "Сулейменов", "Жумабаев", "Исмаилов", "Оспанов", "Тулегенов", "Нурпеисов", "Абдрахманов", "Сейтказин", "Иванов", "Петренко", "Ковалёв", "Смирнов", "Морозов", "Белов", "Кузнецов", "Шевченко", "Байжанов", "Есенов", "Мукашев", "Рахимжанов", "Ермеков", "Сагинтаев", "Литвинов", "Гончаренко", "Захаров", "Бекмуханов", "Ибраев", "Карибаев"]
## [ФИО, бригада, внешность, цвет волос, характер]
const COOKS := [
	["Нурланова Айгерим Ерлановна", "А", "Молодая девушка, тёмные волосы собраны в хвост, улыбчивая", Color(0.12, 0.08, 0.06), {"sociable": 0.9, "diligence": 0.85}],
	["Белова Кристина Сергеевна", "А", "Молодая девушка, светлые волосы в пучке, веснушки", Color(0.85, 0.72, 0.45), {"sociable": 0.75, "diligence": 0.8}],
	["Сапарова Дана Маратовна", "А", "Молодая девушка, каштановая коса, строгая к порядку на раздаче", Color(0.35, 0.2, 0.1), {"sociable": 0.5, "diligence": 0.95}],
	["Кенжебаева Асель Болатовна", "Б", "Молодая девушка, чёрные волосы до плеч, весёлая", Color(0.06, 0.05, 0.05), {"sociable": 0.95, "diligence": 0.75}],
	["Морозова Алина Викторовна", "Б", "Молодая девушка, русые волосы в хвосте, спокойная", Color(0.6, 0.45, 0.28), {"sociable": 0.6, "diligence": 0.85}],
	["Жумабаева Томирис Канатовна", "Б", "Молодая девушка, тёмно-каштановые волосы в пучке, энергичная", Color(0.25, 0.14, 0.08), {"sociable": 0.8, "diligence": 0.9}],
]
const PATRON := ["Серикович", "Маратович", "Кайратович", "Нурланович", "Ерланович", "Сергеевич", "Александрович", "Викторович", "Болатович", "Асанович", "Петрович", "Олегович"]

var people: Array = []
var vacancies: Array = []   # незакрытые штатные единицы
## [ФИО, профессия, бригада, примечание]; пустое ФИО — вакансия
const MECH_ROSTER := [
	["Опперман Владимир Владимирович", "Старший механик", "А", ""],
	["Еркабаев Азат Ермекович", "Инженер по планированию и учету", "А", ""],
	["Вохтомин Александр Павлович", "Механик 2-й категории", "А", ""],
	["Рассказов Игорь Игоревич", "Автоэлектрик 5 разряда", "А", ""],
	["Колодин Алексей Александрович", "Слесарь по обслуживанию и ремонту ГО", "А", ""],
	["Казаев Глеб Андреевич", "Слесарь (агрегатчик)", "А", ""],
	["Романько Андрей Геннадиевич", "Слесарь-ремонтник (ШМР) 5 разряда", "А", ""],
	["Томчук Максим Александрович", "Электрогазосварщик 6 разряда", "А", ""],
	["Петров Семён", "Электрогазосварщик 5 разряда", "А", "вместо Каразова; отчество требует уточнения"],
	["Сверчков Эдуард Алексеевич", "Старший механик", "Б", ""],
	["", "Инженер по планированию и учету", "Б", ""],
	["Калистратов Дмитрий Андреевич", "Механик 2-й категории", "Б", ""],
	["Серов Игорь Владимирович", "Слесарь по обслуживанию и ремонту ГО", "Б", ""],
	["Грищенко Андрей Валерьевич", "Слесарь по обслуживанию и ремонту ГО", "Б", ""],
	["Гайт Герман Сергеевич", "Слесарь по обслуживанию и ремонту ГО", "Б", ""],
	["Гусинский Александр Владимирович", "Автоэлектрик 5 разряда", "Б", "15.11.2026"],
	["Сидоров Василий Геннадьевич", "Электрогазосварщик 6 разряда", "Б", "15.11.2026"],
	["", "Электрогазосварщик 6 разряда", "Б", ""],
]
var rng := RandomNumberGenerator.new()

func _init() -> void:
	rng.seed = 2026
	# ключевые постоянные персонажи
	_add("Соколова Алиса Андреевна", "Горный диспетчер", "А", {"look": "Молодая женщина, тёмно-русые волосы до плеч, среднего телосложения; серый свитер", "female": true, "hair": Color(0.24, 0.17, 0.12), "build": 1.0}, "dispatch")
	people.back().merge({"hair_style": "bob_long", "skin": Color(0.86, 0.71, 0.60), "casual": Color(0.38, 0.39, 0.42)}, true)
	_add("Орлова Виктория Сергеевна", "Горный диспетчер", "Б", {"look": "Молодая женщина, каштановое каре до плеч, среднего телосложения; тёмно-зелёная кофта", "female": true, "hair": Color(0.33, 0.20, 0.12), "build": 1.0}, "dispatch")
	people.back().merge({"hair_style": "bob_long", "skin": Color(0.88, 0.73, 0.63), "casual": Color(0.10, 0.22, 0.17)}, true)
	_add("Булбул", "Заведующая столовой", "day", {"look": "Женщина азиатской внешности, полного телосложения, бейдж «Булбул»", "female": true}, "canteen")
	# бригада поваров — молодые девушки (по 3 в каждой бригаде)
	for c in COOKS: _add(c[0], "Повар", c[1], {"look": c[2], "female": true, "hair": c[3]}, "canteen"); people.back().merge(c[4], true)
	_add("Омарова Гульнара Ахметовна", "Фельдшер медпункта", "А", {"female": true}, "med")
	_add("Лесная Ирина Павловна", "Фельдшер медпункта", "Б", {"female": true}, "med")
	# механическая служба — штатная расстановка двух вахт (1-я вахта = бригада А, 2-я вахта = бригада Б)
	for r in MECH_ROSTER:
		if r[0] == "": vacancies.append({"position": r[1], "crew": r[2], "dept": "rmb"}); continue
		_add(r[0], r[1], r[2], {"note": r[3]}, "rmb")
		if r[0] in ["Казаев Глеб Андреевич", "Вохтомин Александр Павлович"]: people.back().merge({"beard": true, "look": "С бородой"}, true)
		if r[0] == "Казаев Глеб Андреевич": people.back().merge({"beard_color": Color(0.03, 0.03, 0.035), "hair": Color(0.03, 0.03, 0.035)}, true)   # чёрная борода
		if r[0] == "Романько Андрей Геннадиевич": people.back().merge({"build": 1.35, "look": "Двухметровый, плотного телосложения"}, true)
		# внешность по фотографиям заказчика (признаки для фигуры: волосы, щетина, брови, телосложение, тон кожи, одежда вне смены)
		if r[0] == "Еркабаев Азат Ермекович": people.back().merge({"hair": Color(0.04, 0.04, 0.05), "hair_style": "short_textured", "stubble": true, "brows": true, "build": 1.1,
			"skin": Color(0.8, 0.64, 0.52), "casual": Color(0.06, 0.06, 0.07), "look": "Короткая чёрная стрижка, густые тёмные брови, щетина с усами, плотное телосложение, чёрная футболка"}, true)
		if r[0] == "Опперман Владимир Владимирович": people.back().merge({"hair": Color(0.42, 0.33, 0.24), "hair_style": "very_short_receding", "stubble": false, "build": 1.0,
			"skin": Color(0.86, 0.7, 0.6), "casual": Color(0.1, 0.13, 0.25), "look": "Очень короткая русая стрижка, высокий лоб, гладко выбрит, светлая кожа, среднее телосложение"}, true)
		if r[0] == "Рассказов Игорь Игоревич": people.back().merge({"hair": Color(0.33, 0.26, 0.18), "hair_style": "side_combed", "beard": true, "beard_color": Color(0.45, 0.38, 0.28), "build": 1.0,
			"skin": Color(0.87, 0.71, 0.62), "look": "Тёмно-русые волосы зачёсаны набок, окладистая борода с проседью, светлая кожа, крепкое телосложение"}, true)
		if r[0] == "Вохтомин Александр Павлович": people.back().merge({"hair": Color(0.2, 0.15, 0.11), "hair_style": "buzz", "beard": true, "beard_color": Color(0.5, 0.36, 0.24), "beard_short": true, "build": 1.15,
			"skin": Color(0.86, 0.7, 0.6), "casual": Color(0.07, 0.07, 0.08), "look": "Очень короткая тёмная стрижка, короткая русая борода, светлая кожа, плотное телосложение"}, true)
	# руководство и ИТР (дневной режим)
	_add("Рахимов Талгат Куатович", "Руководитель проекта", "day", {}, "admin")
	_add("Гузий Филипп Владиславович", "Начальник ГТУ", "day", {}, "pit")
	_add("Сиротина Анна", "Участковый маркшейдер", "day", {"female": true, "hair": Color(0.45, 0.3, 0.18), "look": "Полноватая девушка", "build": 1.25}, "pit")
	_add("Досбергенов Нурлат Танбатырович", "Электромеханик", "day", {"note": "сложный характер: обидчивый, вспыльчивый"}, "rmb")
	people.back().merge({"temper": 0.9, "touchy": 0.95, "sociable": 0.25, "diligence": 0.62, "cunning": 0.45, "mood": -0.2, "build": 0.85, "skin": Color(0.6, 0.43, 0.3), "hair": Color(0.04, 0.04, 0.05), "brows": true, "hair_style": "crew_cut", "stubble": true, "jacket": Color(0.14, 0.24, 0.27), "fur_collar": true, "look": "Худой, смуглый, похож на японца; короткий чёрный ёжик, лёгкая щетина; тёмная зимняя спецкуртка с чёрным меховым воротником и световозвращающими полосами", "phrases": ["Да наххх мне это надо.", "Ладно, хуй с ним.", "ШалаБа!", "Опять эти черты всё сломали.", "Черты, а не работники.", "Ладно, хуй с ним, сделаю.", "еБрей!"]}, true)   # вспыльчивость и обидчивость
	_add("Ткаченко Артём Сергеевич", "Главный механик", "day", {}, "rmb")
	_add(_name(), "Механик по вспомогательной технике", "day", {}, "rmb")
	_add(_name(), "Начальник отдела снабжения", "day", {}, "supply")
	_add("Куандыков Кайрат Ж.", "Инженер по охране труда и промбезопасности", "day", {}, "hse")
	for crew in ["А", "Б"]:
		_add("Ихласов Асылхан" if crew == "А" else _name(), "Горный мастер", crew, {}, "pit")
		_add(_name(), "Шиномонтажник", crew, {}, "tire")
		_add("Ермекова Аружан Серикказыевна" if crew == "А" else "Ковалёва Дарья Андреевна", "Кладовщица ГСМ", crew, {"female": true, "hair": Color(0.1, 0.07, 0.05) if crew == "А" else Color(0.8, 0.66, 0.4), "look": "Молодая девушка, аккуратная, внимательная к учёту"}, "store")
		_add(_name(), "Водитель вахтового автобуса", crew, {}, "bus")
		_add(_name(), "Водитель ПРМ", crew, {"unit": "ПРМ"}, "rmb")
		_add(_name(), "Водитель УАЗ", crew, {"unit": "УАЗ-%d" % (1 if crew == "А" else 2)}, "rmb")
		_add(_name(), "Машинист погрузчика", crew, {"unit": "ZL50G-1"}, "rmb")
		for e in ["ЭКС-1", "ЭКС-2"]: _add(_name(), "Машинист экскаватора", crew, {"unit": e}, "pit")
		for t in ["715", "716", "717", "718", "719", "720", "721", "722", "723", "724"]: _add(_name(), "Водитель карьерного самосвала", crew, {"unit": t}, "pit")
		for d in ["SD32-1", "SD32-2"]: _add(_name(), "Машинист бульдозера", crew, {"unit": d}, "pit")
	_add(_name(), "Инженер-диагност", "day", {}, "rmb")
	_add(_name(), "Мастер взрывных работ", "day", {}, "pit")
	_add(_name(), "Комендант вахтового городка", "day", {}, "camp")
	for i in 2: _add(_name(), "Взрывник", "day", {}, "pit")
	_add("Старкова Елена", "Кастелянша (заведующая прачечной)", "day", {"female": true, "look": "Полная женщина около 50 лет, короткая стрижка, каштановые волосы",
		"hair": Color(0.36, 0.22, 0.12), "build": 1.3, "age": 50}, "camp")   # прачечные городка
	people.back().merge({"hair_style": "short_bob", "sociable": 0.75, "diligence": 0.9, "temper": 0.35}, true)
	# уборщицы служебных и санитарных помещений (персонажи вымышленные)
	_add("Нурпеисова Айгерим Болатовна", "Уборщица служебных помещений", "day", {"female": true, "look": "Женщина около 45 лет, синий рабочий халат", "hair": Color(0.12, 0.09, 0.07), "age": 45}, "camp")
	_add("Ковалёва Татьяна Ивановна", "Уборщица служебных помещений", "day", {"female": true, "look": "Женщина около 55 лет, синий рабочий халат, косынка", "hair": Color(0.45, 0.38, 0.3), "age": 55}, "camp")
	# Нияра — горный диспетчер, детальная модель (NiyaraFigure). Добавляется последней: номера и характеры остальных не сдвигаются
	_add("Нияра", "Горный диспетчер", "А", {"female": true, "hair": Color(0.05, 0.04, 0.035), "build": 1.25,
		"look": "Молодая женщина, тёмные волосы гладко собраны в низкий пучок, веснушки; спецодежда с лаймовой кокеткой, рабочие ботинки, каска"}, "dispatch")
	people.back().merge({"figure": "niyara", "sociable": 0.8, "diligence": 0.9}, true)
	assign_heads()

func _name() -> String:
	return "%s %s %s" % [MALE_LAST[rng.randi() % MALE_LAST.size()], MALE_FIRST[rng.randi() % MALE_FIRST.size()], PATRON[rng.randi() % PATRON.size()]]

func _add(name: String, pos: String, crew: String, extra: Dictionary, dept: String) -> void:
	var p := {
		"id": people.size() + 1, "name": name, "position": pos, "crew": crew, "dept": dept, "unit": extra.get("unit", ""),
		"female": extra.get("female", false), "look": extra.get("look", ""), "build": extra.get("build", 1.0), "legs": extra.get("legs", -1.0), "hair": extra.get("hair", Color(0.15, 0.1, 0.07)), "note": extra.get("note", ""),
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

## Вид спецодежды по должности: "itr" — ИТР (диспетчеры, механики, инженеры, руководство, мастера): тёмно-зелёный костюм
## с жёлтыми вставками; "work" — рабочие (водители, машинисты, слесари, сварщики и др.): тёмно-синий с оранжевой кокеткой.
## Пустая строка — без спецодежды (столовая, медпункт, бухгалтерия).
static func uniform_kind(p: Dictionary) -> String:
	var pos: String = str(p.get("position", "")).to_lower(); var dept: String = str(p.get("dept", ""))
	if dept in ["canteen", "med", "accounting"]: return ""
	for w in ["диспетчер", "механик", "инженер", "руководитель", "начальник", "мастер", "маркшейдер", "комендант"]:
		if pos.contains(w): return "itr"
	return "work"

## Идентификатор модели головы по фотографии (game/assets/heads/<id>.glb); пусто — у человека простая голова-шар
const HEADS := {"Еркабаев": "erkabaev", "Опперман": "opperman", "Рассказов": "rasskazov", "Вохтомин": "vokhtomin",
	"Досбергенов": "dosbergenov", "Чепелева": "chepeleva",
	"Колодин": "kolodin", "Томчук": "tomchuk", "Петров": "petrov", "Казаев": "kazaev", "Романько": "romanko"}
## Лица остальных сотрудников — сгенерированные (несуществующие люди): npc_m01…npc_mNN, npc_f01…npc_fNN (tools/blender/heads_game.py --allnpc)
const NPC_HEADS := {"Рахимов": "npc_m01", "Куандыков": "npc_m02", "Ихласов": "npc_m03",
	"Булбул": "npc_f01", "Омарова": "npc_f02", "Нурланова": "npc_f03", "Сапарова": "npc_f04", "Кенжебаева": "npc_f05", "Жумабаева": "npc_f06", "Ермекова": "npc_f07",
	"Лесная": "npc_f08", "Сиротина": "npc_f09", "Белова": "npc_f10", "Морозова": "npc_f11", "Ковалёва": "npc_f12"}
const NPC_MEN := 65
const NPC_WOMEN := 12
static func head_id(p: Dictionary) -> String:
	var nm: String = str(p.get("name", ""))
	for k in HEADS: if nm.begins_with(k): return HEADS[k]
	for k in NPC_HEADS: if nm.begins_with(k): return NPC_HEADS[k]
	return str(p.get("head", ""))
## Каждому сотруднику без фотографии — своё лицо по порядку (водители, машинисты, слесари и остальные)
func assign_heads() -> void:
	var used := {}
	for p in people:
		if head_id(p) != "": used[head_id(p)] = true
	var im := 3; var jf := 0
	for p in people:
		if head_id(p) != "": continue
		var fem: bool = p.get("female", false); var total := NPC_WOMEN if fem else NPC_MEN
		var id := ""
		for k in total:                       # первое свободное лицо; если свободных нет — по кругу
			var cand := ("npc_f%02d" if fem else "npc_m%02d") % (1 + ((jf if fem else im) + k) % total)
			if not used.has(cand): id = cand; break
		if id == "": id = ("npc_f%02d" if fem else "npc_m%02d") % (1 + (jf if fem else im) % total)
		if fem: jf += 1
		else: im += 1
		p["head"] = id; used[id] = true

## Масштаб головы (вместе с каской): по просьбе заказчика у Еркабаева голова крупнее
const HEAD_SCALE := {"Еркабаев": 1.32}
## Кто сейчас говорит: короткое имя → момент времени (мс), до которого у фигуры двигается рот (ставится при появлении реплики в журнале)
static var talk_until := {}
## Часы реплик (мс игрового времени): идут вместе с миром — при ускорении игры рот и жесты ускоряются тоже,
## при покадровой съёмке (G.fixed_dt) — ровно на шаг кадра
static var clock_ms := 0.0
static func now_ms() -> int: return int(clock_ms)
static func say(who: String, text: String) -> void:
	talk_until[who] = now_ms() + int(clampf(1200.0 + 70.0 * text.length(), 1500.0, 6000.0))
const HEAD_DROP := {"Еркабаев": 0.0}   # на сколько метров ещё опущена голова сверх общего NECK_DROP (шея короче)
static func head_drop(p: Dictionary) -> float:
	var nm: String = str(p.get("name", ""))
	for k in HEAD_DROP: if nm.begins_with(k): return float(HEAD_DROP[k])
	return 0.0
static func head_k(p: Dictionary) -> float:
	var nm: String = str(p.get("name", ""))
	for k in HEAD_SCALE: if nm.begins_with(k): return float(HEAD_SCALE[k])
	return 1.0

## Рост сотрудников, см (по данным заказчика); остальным — детерминированно 168–184 см по имени
const HEIGHTS := {"Еркабаев": 173, "Опперман": 180, "Досбергенов": 173, "Петров": 172, "Томчук": 177, "Колодин": 185, "Казаев": 177,
	"Романько": 200, "Рассказов": 177, "Вохтомин": 175, "Соколова": 168, "Орлова": 171, "Сиротина": 175}
static func height_cm(p: Dictionary) -> int:
	var nm: String = str(p.get("name", ""))
	for k in HEIGHTS: if nm.begins_with(k): return HEIGHTS[k]
	return 168 + absi(nm.hash()) % 17

## Индивидуальная осанка, поза и походка: детерминированно по имени (у каждого свои); у женщин — свои пропорции движений.
## lean — наклон корпуса вперёд, slouch — сутулость (плечи вперёд), sh_tilt — перекос плеч, head_pitch/head_roll — наклон и поворот головы,
## arms_out — разведение рук в покое, elbow — сгиб локтей, cadence — темп (0…1), stride — размах бедра, knee — сгиб колена при выносе,
## swing — размах рук, twist — скручивание корпуса, sway — переваливание с боку на бок, bounce — пружинистость, foot_turn — разворот стоп наружу,
## asym — разница длины шагов правой и левой ноги, stance — какая нога в покое выставлена вперёд.
static func pose(p: Dictionary) -> Dictionary:
	var h: int = absi(str(p.get("name", "")).hash()); var fem: bool = p.get("female", false)
	var r := func(i: int, a: float, b: float) -> float: return lerpf(a, b, float((h >> (i * 5)) & 31) / 31.0)
	var pos: String = str(p.get("position", ""))
	var heavy: float = float(p.get("build", 1.0))
	return {"lean": r.call(0, -0.01, 0.09), "slouch": r.call(1, 0.0, 0.2), "sh_tilt": r.call(2, -0.04, 0.04), "head_pitch": r.call(3, -0.03, 0.1),
		"head_roll": r.call(4, -0.05, 0.05), "arms_out": r.call(5, 0.03, 0.13) * (0.8 if fem else 1.0), "elbow": r.call(6, 0.1, 0.3),
		"cadence": r.call(7, 0.0, 1.0), "stride": r.call(8, 0.4, 0.62) * (0.88 if fem else 1.0) * (0.92 if heavy > 1.2 else 1.0), "knee": r.call(9, 0.8, 1.15),
		"swing": r.call(10, 0.25, 0.55) * (0.85 if fem else 1.0), "twist": r.call(11, 0.04, 0.1) * (1.35 if fem else 1.0),
		"sway": r.call(12, 0.01, 0.035) * (1.3 if heavy > 1.2 else 1.0) * (1.25 if fem else 1.0), "bounce": r.call(13, 0.012, 0.035) * (0.85 if fem else 1.0),
		"foot_turn": r.call(14, 0.03, 0.2), "asym": r.call(15, 0.9, 1.1), "stance": r.call(16, -1.0, 1.0)}

func short(p: Dictionary) -> String:
	var parts: PackedStringArray = p.name.split(" ")
	if parts.size() >= 3: return "%s %s.%s." % [parts[0], parts[1].substr(0, 1), parts[2].substr(0, 1)]
	return p.name

func by_unit(unit: String, crew: String) -> Dictionary:
	for p in people: if p.unit == unit and p.crew == crew: return p
	return {}

## Заселение городка: по двое, женщины отдельно от мужчин, соседи — из одной смены и близких должностей.
## Комнаты: крыло 1 — 101…144, крыло 2 — 201…244, крыло 3 — 301…344. Возвращает {номер: [сотрудники]}; номер — в p.room
func room_residents() -> Dictionary:
	var out := {}
	var key := func(p: Dictionary) -> String: return "%s|%s|%s" % [str(p.get("crew", "")), str(p.get("position", "")), str(p.get("name", ""))]
	var women: Array = people.filter(func(p): return bool(p.get("female", false)))
	var men: Array = people.filter(func(p): return not bool(p.get("female", false)))
	women.sort_custom(func(a, b): return key.call(a) < key.call(b)); men.sort_custom(func(a, b): return key.call(a) < key.call(b))
	var rooms := []          # по очереди во всех трёх крыльях — заселены все крылья, свободные комнаты в дальних концах
	for i in 44:
		for wi in 3: rooms.append((wi + 1) * 100 + i + 1)
	var ri := 0
	for grp in [women, men]:
		for j in range(0, grp.size(), 2):
			if ri >= rooms.size(): break
			var n: int = rooms[ri]; ri += 1
			out[n] = grp.slice(j, j + 2)
			for p in out[n]: p["room"] = n
	return out

func by_position(pos: String, crew: String) -> Dictionary:
	for p in people: if p.position == pos and (p.crew == crew or p.crew == "day"): return p
	return {}

## Ответственный за текущую смену по должности
func on_duty(pos: String) -> Dictionary:
	var si: Dictionary = G.shift_info()
	var crew: String = si.crew if si.crew != "" else G.day_crew_at(G.total_minutes())
	return by_position(pos, crew)
