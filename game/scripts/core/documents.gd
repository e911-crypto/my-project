class_name Documents
extends RefCounted
## Документооборот предприятия. Документы создаются только по фактическим игровым событиям,
## получают регистрационный номер, дату/время, смену, ответственных, табличную часть и подписи,
## связываются между собой и с единицей техники, хранятся в архиве с поиском.

const ORG := "ТОО «Горно-рудные технологии»"
const PROJECT := "Проект «Ёшлик-1»"

## вид документа → [префикс номера, подразделение, наименование]
const TYPES := {
	"waybill": ["ПЛ", "Транспорт", "Путевой лист карьерного самосвала"],
	"excavator_log": ["ЖЭ", "Диспетчерская", "Журнал учёта работы экскаватора"],
	"fuel_log": ["ЖЗ", "Топливно-заправочный комплекс", "Журнал заправок"],
	"shift_report": ["СР", "Диспетчерская", "Сменный рапорт"],
	"shift_handover": ["ПСС", "Диспетчерская", "Журнал приёма и сдачи смены"],
	"blast_act": ["АВР", "Горный участок", "Акт о проведении массового взрыва"],
	"dump_log": ["ЖО", "Производство", "Журнал отсыпки отвала"],
	"ore_log": ["ЖР", "Производство", "Журнал приёмки руды в бункер"],
	"repair_request": ["ЗР", "Ремонтная база", "Заявка на ремонт"],
	"defect_list": ["ДВ", "Ремонтная база", "Дефектная ведомость"],
	"work_order": ["ЗН", "Ремонтная база", "Заказ-наряд"],
	"issue_note": ["РН", "Склад", "Расходная накладная"],
	"receipt_note": ["ПН", "Склад", "Приходная накладная"],
	"to_card": ["КТО", "Ремонтная база", "Карта технического обслуживания"],
	"incident_act": ["АП", "Охрана труда", "Акт о производственном происшествии"],
	"downtime_act": ["АПР", "Диспетчерская", "Акт простоя техники"],
	"med_pre": ["МО", "Медицинский пункт", "Журнал предсменного медицинского освидетельствования"],
	"med_post": ["МП", "Медицинский пункт", "Журнал послесменного медицинского освидетельствования"],
	"work_permit": ["НД", "Нарядная", "Наряд-допуск / сменное задание"],
	"briefing": ["ИН", "Охрана труда", "Журнал регистрации инструктажей"],
	"to_service_request": ["ЗС", "Ремонтная база", "Заявка сервиса на материалы для ТО"],
	"material_requisition": ["ТР", "Ремонтная база", "Требование на отпуск ТМЦ и ГСМ"],
	"internal_move": ["ВП", "Склад", "Накладная на внутреннее перемещение ТМЦ и ГСМ"],
	"to_act": ["АТО", "Ремонтная база", "Акт выполненного технического обслуживания"],
	"write_off_act": ["АС", "Ремонтная база", "Акт списания материалов на ТО"],
	"return_note": ["ВЗ", "Склад", "Накладная на возврат ТМЦ и ГСМ"],
	"shortage_notice": ["УН", "Склад", "Уведомление о нехватке материалов"],
	"purchase_request": ["ЗЗ", "Снабжение", "Заявка на закупку ТМЦ"],
	"norm_change": ["НП", "Ремонтная база", "Изменение нормативного перечня материалов ТО"],
	"waste_sheet": ["ВО", "Охрана окружающей среды", "Ведомость образования отходов"],
	"waste_journal": ["ЖВО", "Охрана окружающей среды", "Журнал передачи отходов в места временного хранения"],
	"filters_journal": ["ЖФ", "Охрана окружающей среды", "Журнал накопления отработанных фильтров"],
	"used_oil_journal": ["ЖОМ", "Охрана окружающей среды", "Журнал учёта отработанного масла"],
	"commissioning_act": ["АВЭ", "Ремонтная база", "Акт ввода техники в эксплуатацию"],
	"fault_note": ["ЗМ", "Диспетчерская", "Запись о замечании по технике"],
	"hot_work_permit": ["НДО", "Охрана труда", "Наряд-допуск на выполнение огневых работ"],
	"psp_log": ["ЖПСП", "Ремонтная база", "Журнал работы передвижного сварочного поста"],
	"weld_act": ["АСР", "Ремонтная база", "Акт выполнения сварочных работ в полевых условиях"],
	"field_to_act": ["АПТО", "Ремонтная база", "Акт полевого технического обслуживания (с мойкой ПМУ)"],
	"writeoff_handover": ["РАС", "Бухгалтерия", "Реестр передачи актов списания в бухгалтерию"],
	"payroll_register": ["ВЗП", "Бухгалтерия", "Ведомость начисления заработной платы"],
	"employee_appeal": ["ОР", "Администрация", "Обращение работника к руководству"],
	"payslip": ["РЛ", "Бухгалтерия", "Расчётный листок с разъяснением начисления"],
	"resignation": ["ЗУ", "Администрация", "Заявление об увольнении по собственному желанию"],
	"tb_commission": ["РКТБ", "Охрана труда", "Распоряжение о составе комиссии и закреплении участков обхода ТБ"],
	"tb_member_report": ["ФОТБ", "Охрана труда", "Фотоотчёт члена комиссии по обходу ТБ"],
	"tb_protocol": ["ПНТБ", "Диспетчерская", "Протокол выявленных нарушений ТБ (четверговый обход)"],
	"tb_fix_report": ["ПУТБ", "Диспетчерская", "Протокол устранения нарушений ТБ"],
	"tb_explanation": ["ОЗ", "Охрана труда", "Объяснительная записка"],
	"tb_penalty_draft": ["ППН", "Охрана труда", "Проект приказа о дисциплинарном взыскании"],
	"invest_request": ["ЗИ", "Снабжение", "Заявка на инвестиции (закупку)"],
	"invest_offers": ["СКП", "Снабжение", "Сравнение коммерческих предложений"],
	"invest_contract": ["ДП", "Снабжение", "Договор поставки"],
	"invest_commission": ["АВЭ-И", "Ремонтная база", "Акт приёмки и ввода в эксплуатацию"],
	"tire_request": ["ЗШ", "Ремонтная база", "Заявка на замену шины"],
	"tire_act": ["АЗШ", "Ремонтная база", "Акт замены шины (паспорт шины)"],
	"teeth_act": ["АЗК", "Ремонтная база", "Акт замены зубьев ковша экскаватора"],
	"overhaul_plan": ["ПЗА", "Ремонтная база", "План замены крупного агрегата"],
	"component_swap_act": ["АЗА", "Ремонтная база", "Акт замены агрегата и испытания"],
	"component_out_act": ["АПР", "Снабжение", "Акт передачи агрегата в сторонний ремонт"],
	"component_accept_act": ["АПА", "Снабжение", "Акт приёмки агрегата из ремонта (входной контроль)"],
	"drill_act": ["АБР", "Горный участок", "Акт выполненных буровых работ (подрядчик ТОО «Ken Group»)"],
	"blast_plan": ["ПБВР", "Горный участок", "Проект (паспорт) массового взрыва"],
	"blast_permit": ["НДВР", "Горный участок", "Наряд-допуск на производство взрывных работ"],
	"blast_notify_log": ["ЖОВ", "Горный участок", "Журнал оповещения о массовом взрыве"],
	"evac_confirm": ["ПЭВ", "Горный участок", "Подтверждение вывода техники и людей из опасной зоны"],
	"blast_inspection": ["АОМВ", "Горный участок", "Акт осмотра места взрыва"],
	"rmu_assign": ["РПР", "Ремонтная база", "Распоряжение о временном привлечении к работам на участке РМУ"],
	"bus_waybill": ["ПЛА", "Транспорт", "Путевой лист вахтового автобуса"],
	"vhms_report": ["VHMS", "Планирование", "Отчёт о съёме данных VHMS (техника Komatsu)"],
	"monitoring_card": ["КМТС", "Ремонтная база", "Карта мониторинга технического состояния"],
	"eo_sheet": ["ЛЕО", "Транспорт", "Лист ежесменного осмотра техники"],
	"shift_transfer": ["ЛПС", "Транспорт", "Лист приёма-передачи смены"],
	"release_log": ["ЖВЛ", "Ремонтная база", "Журнал выпуска техники на линию"],
	"meter_fault_act": ["АНС", "Ремонтная база", "Акт о неисправности счётчика моточасов"],
	"meter_replace_act": ["АЗСМ", "Ремонтная база", "Акт замены счётчика моточасов"],
	"failure_act": ["АВС", "Ремонтная база", "Акт выхода техники из строя"],
	"repair_act": ["АВР-Р", "Ремонтная база", "Акт выполненного ремонта"],
	"emergency_request": ["ЗЗА", "Снабжение", "Аварийная заявка на приобретение запасной части"],
	"purchase_approval": ["СГЛ", "Снабжение", "Лист согласования закупки"],
	"supplier_order": ["ЗП", "Снабжение", "Заказ поставщику"],
	"incident_report": ["СИ", "Охрана труда", "Сообщение об инциденте"],
	"commission_order": ["ПК", "Охрана труда", "Приказ о создании комиссии по расследованию"],
	"investigation_act": ["АР", "Охрана труда", "Акт расследования инцидента"],
	"commission_conclusion": ["ЗКИ", "Охрана труда", "Заключение комиссии"],
	"discipline_order": ["ПД", "Отдел кадров", "Приказ о применении мер"],
	"corrective_plan": ["ПКМ", "Охрана труда", "План корректирующих мероприятий"],
	"waste_transfer": ["АВУ", "Охрана окружающей среды", "Акт передачи отходов специализированной организации"],
	"inspection_act": ["АКП", "Охрана труда", "Акт внеплановой проверки промышленной безопасности"],
	"prescription": ["ПРД", "Охрана труда", "Предписание об устранении нарушений"],
}
const DEPTS := ["Диспетчерская", "Нарядная", "Медицинский пункт", "Охрана труда", "Ремонтная база", "Склад", "Производство", "Транспорт", "Горный участок", "Топливно-заправочный комплекс", "Снабжение", "Охрана окружающей среды", "Отдел кадров"]

var docs: Array = []
var counters := {}

func to_dict() -> Dictionary:
	return {"docs": docs, "counters": counters}
var open_journals := {}   # журналы, ведущиеся в течение смены: ключ → документ

func _next_no(t: String) -> String:
	counters[t] = counters.get(t, 0) + 1
	return "%s-%05d" % [TYPES[t][0], counters[t]]

## Создать документ по событию
func create(t: String, data: Dictionary) -> Dictionary:
	var si: Dictionary = G.shift_info()
	var d := {
		"id": docs.size() + 1, "type": t, "no": _next_no(t), "dept": TYPES[t][1], "title": TYPES[t][2],
		"t": G.format_time(), "m": G.minutes, "date": G.date(),
		"shift": si.label + ((", бригада " + si.crew) if si.crew != "" else ""),
		"unit": data.get("unit", ""), "responsible": data.get("responsible", {}),
		"fields": data.get("fields", {}), "columns": data.get("columns", []), "rows": data.get("rows", []),
		"signatures": [], "logo_extra": data.get("logo_extra", ""), "links": data.get("links", []), "status": data.get("status", "Оформлен"), "text": data.get("text", ""),
	}
	docs.append(d)
	_autosign.call_deferred(d)
	return d

## Подпись ответственного (электронная подпись с отметкой времени)
func sign(d: Dictionary, person: Dictionary, role := "") -> void:
	if person.is_empty(): return
	d.signatures.append({"name": G.staff.short(person), "full": person.name, "position": person.position, "role": role, "t": G.format_time()})

## Документы, заверяемые печатью ГРТ
const STAMPED := ["waybill", "bus_waybill", "aux_waybill"]
## Ответственный за подпись по подразделению (если в документе не указан)
const DEPT_HEAD := {"Ремонтная база": "Механик 2-й категории", "Транспорт": "Механик 2-й категории", "Диспетчерская": "Горный диспетчер", "Склад": "Кладовщица ГСМ",
	"Охрана труда": "Инженер по охране труда и промбезопасности", "Горный участок": "Начальник ГТУ", "Производство": "Начальник ГТУ", "Нарядная": "Горный мастер",
	"Медицинский пункт": "Фельдшер медпункта", "Планирование": "Инженер по планированию и учету", "Снабжение": "Начальник отдела снабжения", "Топливно-заправочный комплекс": "Кладовщица ГСМ", "Экология": "Инженер по охране труда и промбезопасности"}

## Без подписей документ недействителен
func is_valid(d: Dictionary) -> bool: return not d.signatures.is_empty()

func responsible_person(d: Dictionary) -> Dictionary:
	var nm: String = d.responsible.get("name", "") if d.responsible is Dictionary else ""
	if nm != "":
		for p in G.staff.people: if p.name == nm: return p
	var head := G.staff.on_duty(DEPT_HEAD.get(d.dept, "Руководитель проекта"))
	return head if not head.is_empty() else G.staff.by_position("Руководитель проекта", "day")

## Ответственный подписывает документ; небрежный может забыть — тогда документ недействителен до подписи
func _autosign(d: Dictionary) -> void:
	if not d.signatures.is_empty(): return
	var p := responsible_person(d)
	if p.is_empty(): return
	if p.get("diligence", 1.0) < 0.45 and randf() < 0.5:
		d["unsigned_by"] = G.staff.short(p)
		G.add_log("Документооборот", "%s %s не подписан (%s) — документ недействителен" % [d.title, d.no, G.staff.short(p)], "bad")
		return
	self.sign(d, p, "Ответственный")

## Игрок требует подписать документ
func request_sign(d: Dictionary) -> void:
	if not d.signatures.is_empty(): return
	self.sign(d, responsible_person(d), "Ответственный (подписано по требованию)")
	d.erase("unsigned_by")

## Журнал, ведущийся в течение смены (строки добавляются по событиям)
func journal(key: String, t: String, data: Dictionary) -> Dictionary:
	var si: Dictionary = G.shift_info()
	var full_key := "%s|%s|%d" % [key, si.crew, G.date().day_index]
	if not open_journals.has(full_key):
		open_journals[full_key] = create(t, data)
	return open_journals[full_key]

func add_row(d: Dictionary, row: Array) -> void:
	d.rows.append(row)

func find(filter: Dictionary) -> Array:
	return docs.filter(func(d):
		for k in filter:
			if k == "dept" and d.dept != filter[k]: return false
			if k == "unit" and d.unit != filter[k]: return false
			if k == "type" and d.type != filter[k]: return false
			if k == "text" and not (str(d).to_lower().contains(str(filter[k]).to_lower())): return false
		return true)

## Оформление документа для просмотра (BBCode) — шапка, реквизиты, таблица, подписи
func render(d: Dictionary, with_signs := true) -> String:
	# шапка бланка: логотип компании (обязателен на каждом документе) и реквизиты организации
	var extra: String = d.get("logo_extra", "")   # логотип подрядчика на его документах
	var t := "[table=%d][cell][img=120]res://assets/logo.jpg[/img][/cell][cell]   [b]%s[/b]\n   %s   [/cell][cell][img=95]res://assets/logo_yoshlik.jpg[/img][/cell]%s[/table]\n\n" % [4 if extra != "" else 3, ORG, PROJECT, ("[cell]   [img=110]%s[/img][/cell]" % extra) if extra != "" else ""]
	t += "[center][b][font_size=20]%s[/font_size][/b]\n№ [b]%s[/b] от %s[/center]\n\n" % [d.title.to_upper(), d.no, d.t]
	t += "Подразделение: %s\nСмена: %s\n" % [d.dept, d.shift]
	if d.unit != "": t += "Единица техники: [b]%s[/b]\n" % d.unit
	if not d.responsible.is_empty(): t += "Ответственный: %s, %s\n" % [d.responsible.name, d.responsible.position]
	for k in d.fields: t += "%s: %s\n" % [k, str(d.fields[k])]
	if d.text != "": t += "\n" + d.text + "\n"
	if d.columns.size() > 0:
		t += "\n[table=%d]" % d.columns.size()
		for c in d.columns: t += "[cell][b] %s [/b][/cell]" % c
		for r in d.rows:
			for c in r: t += "[cell] %s [/cell]" % str(c)
		t += "[/table]\n"
	t += "\nСтатус: %s\n" % d.status
	if not is_valid(d): t += "[color=#ff5252][b]НЕДЕЙСТВИТЕЛЕН — нет подписей[/b][/color]%s\n" % ((" (не подписал: " + d.unsigned_by + ")") if d.has("unsigned_by") else "")
	t += "\n[b]Подписи:[/b]\n"
	if not with_signs: return t
	if d.signatures.is_empty(): t += "— не подписан —\n"
	for s in d.signatures: t += "%s %s ________ [i](эл. подпись %s)[/i]\n" % [s.position + (" (" + s.role + ")" if s.role != "" else ""), s.name, s.t]
	return t
