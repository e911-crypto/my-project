class_name InspectionService
extends Node
## Внезапная проверка Комитета промышленной безопасности МЧС РК: инспектор приезжает без предупреждения
## (в среднем раз в две недели, не чаще раза в 5 суток) и проверяет то, что игрок действительно ведёт в игре:
## предсменные медосмотры, наряды-допуски, путевые листы, сроки устранения замечаний ТБ, затянувшиеся простои.
## Итог — акт проверки; при нарушениях — предписание со сроками и штраф (100 МРП за пункт), без нарушений — благодарность.
## Инспектор и его фамилия вымышлены.

const MRP := 4325.0                  # месячный расчётный показатель, ₸ (2026)
const FINE_MRP := 100.0
const INSPECTOR := "Главный государственный инспектор Сарсенов Д. К."
const BODY := "Департамент Комитета промышленной безопасности МЧС РК по области"
var last_m := -1.0e9
var force := false                   # отладка (--inspect): проверка в ближайший час
var count := 0
var fines_total := 0.0

func _ready() -> void:
	G.hour_passed.connect(_on_hour)

func _on_hour(d: Dictionary) -> void:
	if G.world == null or G.world.get("mining") == null: return
	if force:
		force = false; run(); return
	if int(d.hour) < 9 or int(d.hour) > 15: return             # приезжают в рабочее время дневной смены
	if G.minutes - last_m < 5.0 * 1440.0 or G.minutes < 1440.0: return
	if randf() < 1.0 / (14.0 * 7.0): run()                     # ≈ раз в 14 суток (7 подходящих часов в сутки)

func _recent(t: String, hours: float) -> int:
	var n := 0
	for dd in G.docs.docs:
		if dd.type == t and float(dd.m) >= G.minutes - hours * 60.0: n += 1
	return n

func run() -> void:
	last_m = G.minutes; count += 1
	var dir: Dictionary = G.staff.on_duty("Руководитель проекта")
	var hse: Dictionary = G.staff.on_duty("Инженер по охране труда и промбезопасности")
	G.add_log("КПП", "Прибыл %s (%s) — внеплановая проверка промышленной безопасности. Сопровождает %s." % [INSPECTOR, BODY, G.staff.short(hse)], "warn")
	var rows: Array = []; var viol: Array = []
	var ck := func(name: String, ok: bool, note_ok: String, note_bad: String, fix_days: int) -> void:
		rows.append([str(rows.size() + 1), name, "Соответствует" if ok else "Нарушение", note_ok if ok else note_bad])
		if not ok: viol.append([name, note_bad, fix_days])
	var span := minf(24.0, G.minutes / 60.0)
	ck.call("Предсменный медицинский осмотр водителей и машинистов", _recent("med_pre", span) > 0, "журнал ведётся", "за последние сутки записи в журнале отсутствуют", 1)
	ck.call("Наряды-допуски и сменные задания", _recent("work_permit", span) > 0, "выдаются под роспись", "работы ведутся без оформленного наряда-допуска", 1)
	ck.call("Путевые листы карьерных самосвалов", _recent("waybill", span) > 0, "оформляются на каждую смену", "путевые листы за смену не оформлены", 1)
	var overdue := 0
	if G.world.get("safety"):
		for it in G.world.safety.items:
			if it.status != "Устранено" and G.minutes > float(it.deadline_m): overdue += 1
	ck.call("Устранение замечаний обходов ТБ в установленный срок", overdue == 0, "замечания устраняются в срок", "просрочено замечаний: %d" % overdue, 3)
	var stuck := 0
	if G.world.get("faults"):
		for c in G.world.faults.cases:
			if c.status != "Закрыт" and G.minutes - float(c.t0) > 3.0 * 1440.0: stuck += 1
	ck.call("Организация ремонта неисправной техники", stuck == 0, "неисправности устраняются", "техника в неисправном состоянии более 3 суток: %d ед." % stuck, 5)
	var fine := viol.size() * FINE_MRP * MRP
	var act: Dictionary = G.docs.create("inspection_act", {"fields": {"Орган": BODY, "Проверяющий": INSPECTOR, "Вид проверки": "внеплановая, без предварительного уведомления",
		"Объект": "%s, %s" % [Documents.ORG, Documents.PROJECT], "Присутствовали": "%s, %s" % [G.staff.short(dir), G.staff.short(hse)],
		"Результат": "нарушений не выявлено" if viol.is_empty() else "выявлено нарушений: %d" % viol.size(),
		"Административное взыскание": "—" if viol.is_empty() else "штраф %d МРП × %d = %s" % [int(FINE_MRP), viol.size(), G.fmt_money(fine)]},
		"columns": ["№", "Проверяемое требование", "Оценка", "Примечание"], "rows": rows})
	G.docs.sign(act, hse, "Сопровождал"); G.docs.sign(act, dir, "Ознакомлен")
	if viol.is_empty():
		G.add_log("Руководитель проекта", "Проверка промбезопасности завершена без замечаний (%s). Инспектор отметил порядок в документах — благодарность коллективу." % act.no, "good")
		return
	var prows: Array = []
	for v in viol: prows.append([str(prows.size() + 1), "%s: %s" % [v[0], v[1]], "%d сут." % v[2], G.staff.short(hse)])
	var pr: Dictionary = G.docs.create("prescription", {"fields": {"Орган": BODY, "Выдал": INSPECTOR, "Основание": "акт проверки %s" % act.no, "Кому": "Руководителю проекта %s" % G.staff.short(dir),
		"Требование": "устранить нарушения в указанные сроки, письменно сообщить об устранении"}, "columns": ["№", "Нарушение", "Срок устранения", "Ответственный"], "rows": prows, "links": [act.no]})
	G.docs.sign(pr, dir, "Получил")
	fines_total += fine
	G.add_money("penalty", -fine, "Штраф по акту проверки %s" % act.no)
	G.add_log("Руководитель проекта", "Проверка промбезопасности: нарушений %d, предписание %s, штраф %s. Ответственный — %s" % [viol.size(), pr.no, G.fmt_money(fine), G.staff.short(hse)], "bad")
