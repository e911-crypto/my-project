extends Node
## Глобальное состояние предприятия (автозагрузка «G»): игровое время, экономика (₸),
## журнал событий, шина сигналов. Все подсистемы общаются через сигналы и заявки.

signal hour_passed(d: Dictionary)
signal day_passed(d: Dictionary)
signal month_passed(d: Dictionary)
signal log_added(entry: Dictionary)
signal money_changed(cat: String, amount: float)

const MONTHS := ["января","февраля","марта","апреля","мая","июня","июля","августа","сентября","октября","ноября","декабря"]
const DIM := [31,28,31,30,31,30,31,31,30,31,30,31]
## 1 секунда симуляции = 10 игровых секунд при скорости 1×
const GAME_SEC_PER_SIM_SEC := 1.0   # реальный масштаб: движение и часы согласованы; ускорение — кнопками 1×…50×

## Кадры сейчас не рисуются (прогон без графики или быстрый отладочный прогон --fastsim) — фото для актов откладываются
func no_render() -> bool: return DisplayServer.get_name() == "headless" or not RenderingServer.render_loop_enabled
var photo_queue: Array = []   # отложенные снимки для актов (прогон без графики)
var minutes := 0.0            # игровые минуты с начала
var start_year := 2026
var start_month := 11         # декабрь (0..11)
var start_day := 1
var start_hour := 9
var speed := 1.0
var fixed_dt := 0.0             # пошаговая съёмка анимаций: каждый кадр продвигает анимацию на это время (0 — обычный режим)
var paused := false
var _last_hour := -1
var _last_day := -1
var _last_month := -1

# --- экономика ---
const CATEGORY := {
	"ore": "Реализация руды", "fuel": "Топливо (ДТ)", "salary": "Заработная плата", "parts": "Запасные части и материалы",
	"oil": "Масла и техжидкости", "repair": "Ремонт и сервис", "scrap": "Сдача металлолома", "used_oil": "Сдача отработанного масла",
	"waste": "Вывоз ТБО", "penalty": "Штрафы и ущерб", "build": "Строительство", "bonus": "Премии", "customer_bonus": "Премии заказчика за суточное задание", "power": "Электроэнергия", "blast": "Буровзрывные работы", "other": "Прочее",
}
## Цены, ₸. Помеченные «условно» — не предоставлены заказчиком, подлежат уточнению.
const PRICES := {
	"ore": 14000.0,       # условно, ₸/т отгруженной руды
	"diesel": 310.0,      # условно, ₸/л
	"scrap": 95000.0,     # условно, ₸/т
	"used_oil": 60.0,     # условно, ₸/л
	"wage_day": 26000.0,  # условно, ₸ на работника в сутки
}
var balance := 4_000_000_000.0
var ledger: Array = []
var month_totals := {}
var fuel_liters := 0.0
var log_entries: Array = []

var schedule := {}     # график ТО/ППР (data/schedule_2026_12.json)
var staff := Staff.new()          # штатное расписание
var docs := Documents.new()       # документооборот
var inv := Inventory.new()        # складской учёт ТМЦ и ГСМ
var world: Node = null # ссылка на корневую сцену мира

func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	schedule = load_json("res://data/schedule_2026_12.json")

static func load_json(path: String) -> Variant:
	var f := FileAccess.open(path, FileAccess.READ)
	if f == null:
		push_warning("Нет файла данных: " + path)
		return {}
	return JSON.parse_string(f.get_as_text())

func total_minutes() -> float:
	return minutes + start_hour * 60.0

func date() -> Dictionary:
	var t := total_minutes()
	var d := int(floor(t / 1440.0))
	var y := start_year
	var m := start_month
	var day := start_day - 1 + d
	while day >= DIM[m]:
		day -= DIM[m]
		m += 1
		if m > 11:
			m = 0
			y += 1
	var mod := fmod(t, 1440.0)
	return {"year": y, "month": m, "day": day + 1, "hour": int(mod / 60.0), "minute": int(fmod(mod, 60.0)), "day_index": d}

func hour_f() -> float:
	return fmod(total_minutes(), 1440.0) / 60.0

func season() -> String:
	var m: int = date().month
	if m == 11 or m <= 1: return "winter"
	if m <= 4: return "spring"
	if m <= 7: return "summer"
	return "autumn"

func shift() -> int:
	var h := hour_f()
	return 1 if (h >= 8.0 and h < 20.0) else 2

# ---------- Сменный график ----------
# Две бригады (А и Б). Дневная смена 08:00–19:30, ночная 20:00–07:30, пересменки 07:30–08:00 и 19:30–20:00.
# Каждое 15-е число в 14:00 — «горбатая»: бригады меняются графиками
# (08:00–14:00 работает бывшая дневная, с 14:00 — бывшая ночная уже как дневная, с 20:00 бывшая дневная — как ночная).
const CREWS := ["А", "Б"]
const DAY_START := 8.0
const DAY_END := 19.5
const NIGHT_START := 20.0
const NIGHT_END := 7.5
const HUMP_DAY := 15
const HUMP_HOUR := 14.0

## дата по абсолютным игровым минутам
func date_at(total_min: float) -> Dictionary:
	var d := int(floor(total_min / 1440.0)); var y := start_year; var m := start_month; var day := start_day - 1 + d
	while day >= DIM[m]:
		day -= DIM[m]; m += 1
		if m > 11: m = 0; y += 1
	return {"year": y, "month": m, "day": day + 1, "hour_f": fmod(total_min, 1440.0) / 60.0}

## число «горбатых», прошедших к моменту total_min (от начала игры)
func humps_before(total_min: float) -> int:
	var d := date_at(total_min)
	var months: int = (d.year - start_year) * 12 + d.month - start_month
	var n: int = months
	if start_day > HUMP_DAY: n -= 1
	if d.day > HUMP_DAY or (d.day == HUMP_DAY and d.hour_f >= HUMP_HOUR): n += 1
	return maxi(0, n)

func day_crew_at(total_min: float) -> String:
	return CREWS[humps_before(total_min) % 2]

func other_crew(c: String) -> String:
	return "Б" if c == "А" else "А"

## Текущее состояние сменного графика
func shift_info(total_min := -1.0) -> Dictionary:
	var t: float = total_minutes() if total_min < 0.0 else total_min
	var h: float = fmod(t, 1440.0) / 60.0
	var d: Dictionary = date_at(t)
	if h >= DAY_START and h < DAY_END:
		var hump: bool = d.day == HUMP_DAY and h < HUMP_HOUR
		var label: String = "Дневная смена" + (" («горбатая», до 14:00)" if hump else (" («горбатая», с 14:00)" if d.day == HUMP_DAY else ""))
		return {"kind": "day", "crew": day_crew_at(t), "label": label}
	if h >= NIGHT_START or h < NIGHT_END:
		# ночную смену определяет момент её начала (20:00)
		var start: float = t if h >= NIGHT_START else t - 1440.0
		start = floor(start / 1440.0) * 1440.0 + NIGHT_START * 60.0
		return {"kind": "night", "crew": other_crew(day_crew_at(start)), "label": "Ночная смена"}
	var nxt := "дневная" if h >= NIGHT_END and h < DAY_START else "ночная"
	return {"kind": "handover", "crew": "", "label": "Пересменка (заступает %s смена)" % nxt}

## Дежурит ли бригада сейчас
func crew_on_duty(crew: String) -> bool:
	var s: Dictionary = shift_info()
	return s.crew == crew

## Ближайшая «горбатая»
func next_hump_text() -> String:
	var d: Dictionary = date()
	var m: int = d.month; var y: int = d.year
	if d.day > HUMP_DAY or (d.day == HUMP_DAY and hour_f() >= HUMP_HOUR):
		m += 1
		if m > 11: m = 0; y += 1
	return "%d %s %d, 14:00" % [HUMP_DAY, MONTHS[m], y]

func format_time() -> String:
	var d := date()
	return "%d %s %d, %02d:%02d" % [d.day, MONTHS[d.month], d.year, d.hour, d.minute]

func advance(sim_sec: float) -> void:
	minutes += sim_sec * GAME_SEC_PER_SIM_SEC / 60.0
	var d := date()
	var hk: int = d.day_index * 24 + d.hour
	if hk != _last_hour:
		_last_hour = hk
		hour_passed.emit(d)
	if d.day_index != _last_day:
		if _last_day >= 0: day_passed.emit(d)
		_last_day = d.day_index
	var mk: int = d.year * 12 + d.month
	if mk != _last_month:
		if _last_month >= 0: month_passed.emit(d)
		_last_month = mk

## sim-секунды → игровые часы
static func sim_to_hours(sim_sec: float) -> float:
	return sim_sec * GAME_SEC_PER_SIM_SEC / 3600.0

func add_money(cat: String, amount: float, note := "") -> void:
	if amount == 0.0: return
	balance += amount
	month_totals[cat] = month_totals.get(cat, 0.0) + amount
	var last: Dictionary = ledger.back() if ledger.size() > 0 else {}
	if not last.is_empty() and last.cat == cat and cat == "ore" and minutes - last.m < 60.0:
		last.amount += amount
		last.note = "Реализация руды (сводно)"
	else:
		ledger.append({"t": format_time(), "m": minutes, "cat": cat, "amount": amount, "note": note})
	if ledger.size() > 400: ledger = ledger.slice(ledger.size() - 400)
	money_changed.emit(cat, amount)

func add_log(who: String, text: String, kind := "info") -> void:
	if text.begins_with("«"): Staff.say(who, text)      # реплика сотрудника: у его фигуры двигается рот
	var e := {"t": format_time(), "who": who, "text": text, "kind": kind}
	log_entries.append(e)
	if log_entries.size() > 300: log_entries.pop_front()
	log_added.emit(e)

static func fmt_money(n: float) -> String:
	var neg := n < 0.0
	var s := str(int(round(absf(n))))
	var out := ""
	var c := 0
	for i in range(s.length() - 1, -1, -1):
		out = s[i] + out
		c += 1
		if c % 3 == 0 and i > 0: out = " " + out
	return ("−" if neg else "") + out + " ₸"

## Сохранение учётных данных между сессиями (склад, документы, ТО, отходы, время)
const SAVE_PATH := "user://save_v1.json"
func save_game() -> void:
	if world == null or not world.get("maintenance"): return
	var d := {"spill": world.spill.to_dict() if world.get("spill") else {}, "minutes": minutes, "balance": balance, "inv": inv.to_dict(), "docs": docs.to_dict(), "maint": world.maintenance.to_dict(), "faults": world.faults.to_dict() if world.get("faults") else {}, "shifts": world.shifts.to_dict() if world.get("shifts") else {}, "components": world.components.to_dict() if world.get("components") else {}, "wear": world.wear.to_dict() if world.get("wear") else {}, "development": world.development.to_dict() if world.get("development") else {}, "safety": world.safety.to_dict() if world.get("safety") else {}, "goals": world.goals.to_dict() if world.get("goals") else {}, "mining": {"ore_t": world.mining.ore_t, "dumped_t": world.mining.dumped_t, "day_ore": world.mining.day_ore, "day_over": world.mining.day_over, "rom_t": world.mining.rom_t, "dump_count": world.mining.dump_count, "trips": world.dispatcher.trips if world.get("dispatcher") else 0}, "month_totals": month_totals, "photo_queue": photo_queue}
	var f := FileAccess.open(SAVE_PATH, FileAccess.WRITE)
	if f: f.store_string(JSON.stringify(d)); f.close()
	WorldState.save_all()      # рельеф, следы, погода, машины, колеи

func load_save() -> Dictionary:
	if not FileAccess.file_exists(SAVE_PATH): return {}
	var f := FileAccess.open(SAVE_PATH, FileAccess.READ)
	var v = JSON.parse_string(f.get_as_text())
	return v if v is Dictionary else {}
