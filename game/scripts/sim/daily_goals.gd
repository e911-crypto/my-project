class_name DailyGoals
extends Node
## «Задание дня от директора»: каждые производственные сутки (08:00 → 08:00) — цели по руде, вскрыше и надёжности техники.
## Прогресс виден во вкладке «Производство» и в верхней строке; в 08:00 подводится итог: премия заказчика за каждую
## выполненную цель, бонус за все цели и серия дней подряд. Нормы подстраиваются под фактическую работу предприятия.

const DAY_START := 8
const PRIZE_GOAL := 2_000_000.0     # ₸ за каждую выполненную цель
const PRIZE_ALL := 3_000_000.0      # ₸ дополнительно, если выполнены все
const PRIZE_STREAK := 500_000.0     # ₸ за каждый день серии (до 10)
var ore_per_day := 0.0              # норма по руде (т/сутки) — уточняется по фактической добыче
var over_per_day := 0.0
var goals: Array = []               # [{key, text, target, base, done}]
var started_m := -1.0
var streak := 0
var history: Array = []             # итоги прошлых суток {date, ok, total, ore, over}

func _ready() -> void:
	G.hour_passed.connect(_on_hour)
	call_deferred("_first")

func _first() -> void:
	if goals.is_empty(): _issue(true)

func _ore() -> float: return float(G.world.mining.ore_t)
func _over() -> float: return float(G.world.mining.dumped_t)
func _count(t: String) -> int:
	var n := 0
	for d in G.docs.docs:
		if d.type == t and float(d.m) >= started_m: n += 1
	return n

## Новое задание; part — выдано не с начала суток (первый день): норма уменьшается пропорционально оставшимся часам
func _issue(part := false) -> void:
	var h := G.hour_f()
	var left := fmod(DAY_START + 24.0 - h, 24.0)
	if left < 0.5: left = 24.0
	var k := left / 24.0 if part else 1.0
	if ore_per_day <= 0.0: ore_per_day = 13000.0
	if over_per_day <= 0.0: over_per_day = 13000.0
	started_m = G.minutes
	goals = [
		{"key": "ore", "text": "Вывезти руды на склад", "target": _round(ore_per_day * k), "base": _ore(), "unit": "т"},
		{"key": "over", "text": "Вывезти вскрыши на отвал", "target": _round(over_per_day * k), "base": _over(), "unit": "т"},
		{"key": "fail", "text": "Отказов техники — не более", "target": 1 if k > 0.5 else 0, "base": 0, "unit": ""},
		{"key": "safe", "text": "Без происшествий по охране труда", "target": 0, "base": 0, "unit": ""},
	]
	var dir := G.staff.short(G.staff.on_duty("Руководитель проекта")) if G.staff else "Руководитель проекта"
	G.add_log(dir, "Задание на сутки: руда %s т, вскрыша %s т, отказов техники не более %d, без происшествий. Премия заказчика — за каждую цель." % [_fmt(goals[0].target), _fmt(goals[1].target), int(goals[2].target)], "info")

func _round(v: float) -> float: return maxf(500.0, round(v / 500.0) * 500.0)
func _fmt(v: float) -> String: return G.fmt_money(v).replace(" ₸", "")

## Текущее значение цели и выполнена ли она (для итога и интерфейса)
func value(g: Dictionary) -> float:
	match str(g.key):
		"ore": return _ore() - float(g.base)
		"over": return _over() - float(g.base)
		"fail": return float(_count("failure_act"))
		"safe": return float(_count("incident_report"))
	return 0.0
func ok(g: Dictionary) -> bool:
	var v := value(g)
	return v >= float(g.target) if g.key in ["ore", "over"] else v <= float(g.target)
func done_count() -> int:
	return goals.filter(func(g): return ok(g)).size()

func _on_hour(d: Dictionary) -> void:
	if int(d.hour) != DAY_START: return
	if not goals.is_empty() and G.minutes - started_m >= 120.0:
		_summary(); _issue()
	G.world.mining.day_ore = 0.0; G.world.mining.day_over = 0.0     # «за сутки» во вкладке «Производство» — с 08:00

func _summary() -> void:
	var n := done_count(); var total := goals.size()
	var ore := _ore() - float(goals[0].base); var over := _over() - float(goals[1].base)
	var prize := n * PRIZE_GOAL
	if n == total:
		streak += 1
		prize += PRIZE_ALL + PRIZE_STREAK * mini(streak, 10)
	else:
		streak = 0
	if prize > 0.0: G.add_money("customer_bonus", prize, "Премия заказчика за суточное задание (%d из %d)" % [n, total])
	var lines: Array = []
	for g in goals: lines.append(("✔ " if ok(g) else "✘ ") + str(g.text))
	G.add_log("Руководитель проекта", "Итог суток: выполнено %d из %d (%s)%s%s" % [n, total, "; ".join(lines),
		(" · премия %s" % G.fmt_money(prize)) if prize > 0.0 else "", (" · серия %d дн." % streak) if streak > 1 else ""], "good" if n == total else ("info" if n > 0 else "bad"))
	var hrs := (G.minutes - started_m) / 60.0
	history.append({"date": G.format_time(), "ok": n, "total": total, "ore": int(ore), "over": int(over), "full": hrs > 22.0})
	if history.size() > 30: history.pop_front()
	# норма на следующие сутки: чуть выше средней фактической за последние дни (не ниже 85 % прежней) — есть к чему стремиться
	var full: Array = history.filter(func(hh): return hh.get("full", true))      # неполные сутки (первый день) норму не снижают
	full = full.slice(maxi(0, full.size() - 3))
	if full.is_empty(): return
	var ao := 0.0; var av := 0.0
	for hh in full: ao += float(hh.ore); av += float(hh.over)
	ao /= full.size(); av /= full.size()
	if ao > 0.0: ore_per_day = maxf(ore_per_day * 0.85, ao * 1.05)
	if av > 0.0: over_per_day = maxf(over_per_day * 0.85, av * 1.05)

## Текст для вкладки «Производство»
func render() -> String:
	if goals.is_empty(): return ""
	var s := "[b][color=#f4b400]Задание дня[/color][/b]  (до 08:00, выполнено %d из %d%s)\n" % [done_count(), goals.size(), (", серия %d дн." % streak) if streak > 0 else ""]
	for g in goals:
		var v := value(g)
		var mark := "[color=#5fd38d]✔[/color]" if ok(g) else "[color=#f0a040]…[/color]"
		if g.key in ["ore", "over"]:
			var f := clampf(v / maxf(1.0, float(g.target)), 0.0, 1.0)
			s += "%s %s: %s / %s т  %s\n" % [mark, g.text, _fmt(v), _fmt(g.target), _bar(f)]
		else:
			if not ok(g): mark = "[color=#ff6b6b]✘[/color]"
			s += "%s %s%s (сейчас %d)\n" % [mark, g.text, (" %d" % int(g.target)) if g.key == "fail" else "", int(v)]
	s += "[color=#8a9]Премия заказчика: %s за цель, %s за все цели + за серию.[/color]\n" % [G.fmt_money(PRIZE_GOAL), G.fmt_money(PRIZE_ALL)]
	if not history.is_empty():
		var hh: Dictionary = history.back()
		s += "[color=#8a9]Прошлые сутки: %d из %d, руда %s т, вскрыша %s т[/color]\n" % [hh.ok, hh.total, _fmt(hh.ore), _fmt(hh.over)]
	return s + "\n"

func _bar(f: float) -> String:
	var n := int(round(f * 12.0))
	return "[color=#5fd38d]%s[/color][color=#445]%s[/color]" % ["█".repeat(n), "█".repeat(12 - n)]

func to_dict() -> Dictionary:
	return {"ore_per_day": ore_per_day, "over_per_day": over_per_day, "goals": goals, "started_m": started_m, "streak": streak, "history": history}
func from_dict(d: Dictionary) -> void:
	ore_per_day = float(d.get("ore_per_day", 0.0)); over_per_day = float(d.get("over_per_day", 0.0))
	goals = d.get("goals", []); started_m = float(d.get("started_m", -1.0)); streak = int(d.get("streak", 0)); history = d.get("history", [])
