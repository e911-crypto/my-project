class_name Fleet
## ПЕРЕЧЕНЬ ТЕХНИКИ проекта «Ёшлик-1» (ТОО «Горно-рудные технологии»).
## Самосвалы и бульдозеры — по «Графику ТО/ППР на декабрь 2026». needs_info — данные требуют уточнения у заказчика.
## arrival_day — день декабря поступления на проект (разгрузка с тралов и сборка по графику ППР).

const LIST := [
	{"number": "715", "kind": "haul", "model": "Komatsu HD785-7", "capacity": 91.0, "base": "PARK", "engine_hours": 3.0},
	{"number": "716", "kind": "haul", "model": "Komatsu HD785-7", "capacity": 91.0, "base": "PARK", "engine_hours": 3.0},
	{"number": "717", "kind": "haul", "model": "Komatsu HD785-7", "capacity": 91.0, "base": "PARK", "engine_hours": 3.0},
	{"number": "718", "kind": "haul", "model": "Komatsu HD785-7", "capacity": 91.0, "base": "PARK", "engine_hours": 3.0},
	{"number": "719", "kind": "haul", "model": "Komatsu HD785-7", "capacity": 91.0, "base": "PARK", "arrival_day": 1, "assembly": [1, 6]},
	{"number": "720", "kind": "haul", "model": "Komatsu HD785-7", "capacity": 91.0, "base": "PARK", "arrival_day": 1, "assembly": [1, 6]},
	{"number": "721", "kind": "haul", "model": "Komatsu HD785-7", "capacity": 91.0, "base": "PARK", "arrival_day": 8, "assembly": [8, 14]},
	{"number": "722", "kind": "haul", "model": "Komatsu HD785-7", "capacity": 91.0, "base": "PARK", "arrival_day": 14, "assembly": [14, 21]},
	{"number": "723", "kind": "haul", "model": "Komatsu HD785-7", "capacity": 91.0, "base": "PARK", "arrival_day": 21, "assembly": [21, 28]},
	{"number": "724", "kind": "haul", "model": "Komatsu HD785-7", "capacity": 91.0, "base": "PARK", "arrival_day": 29, "assembly": [29, 31]},
	{"number": "ЭКС-1", "kind": "excavator", "model": "Komatsu PC1250SP-7", "site": "EX1", "bucket_t": 12.0, "needs_info": "бортовой номер"},
	{"number": "ЭКС-2", "kind": "excavator", "model": "Komatsu PC1250SP-7", "site": "EX2", "bucket_t": 12.0, "needs_info": "бортовой номер"},
	{"number": "SD32-1", "kind": "dozer", "model": "Shantui SD32", "base": "PARK", "arrival_day": 25, "assembly": [25, 25], "needs_info": "бортовой номер"},
	{"number": "SD32-2", "kind": "dozer", "model": "Shantui SD32", "base": "PARK", "arrival_day": 25, "assembly": [25, 25], "needs_info": "бортовой номер"},
	{"number": "ZL50G-1", "kind": "loader", "model": "XCMG ZL50GN", "base": "RMB_YARD", "needs_info": "бортовой номер"},
	{"number": "ПРМ", "kind": "ural_prm", "model": "УРАЛ ПРМ с КМУ", "base": "RMB_YARD"},
	{"number": "УАЗ-1", "kind": "uaz", "model": "УАЗ Фермер", "base": "RMB_YARD"},
	{"number": "УАЗ-2", "kind": "uaz", "model": "УАЗ Фермер", "base": "RMB_YARD"},
	{"number": "В-1", "kind": "kamaz_bus", "model": "Вахтовый автобус КАМАЗ-43118 (НефАЗ-4208)", "base": "RMB_YARD"},
	{"number": "В-2", "kind": "paz", "model": "Автобус ПАЗ-32053 (белый)", "base": "RMB_YARD"},
	{"number": "С-1", "kind": "hilux", "model": "Toyota Hilux (белый)", "base": "RMB_YARD", "assigned": "Руководитель проекта"},
	{"number": "С-2", "kind": "l200", "model": "Mitsubishi L200 (чёрный)", "base": "RMB_YARD", "assigned": "Главный механик"},
	{"number": "С-3", "kind": "patriot", "model": "УАЗ Патриот (белый)", "base": "RMB_YARD", "assigned": "Горный мастер"},
	{"number": "121", "kind": "grader", "model": "Автогрейдер СДМ-25", "color": "yellow", "base": "RMB_YARD"},
	{"number": "128", "kind": "grader", "model": "Автогрейдер СДМ-25", "color": "orange", "base": "RMB_YARD"},
]

const KIND_SPEC := {
	"haul": {"max_speed": 11.0, "fuel_cap": 1100.0, "fuel_rate": 95.0, "max_steer": 0.6, "priority": 3, "name": "Карьерный самосвал"},
	"excavator": {"fuel_cap": 1360.0, "fuel_rate": 110.0, "priority": 4, "name": "Экскаватор"},
	"dozer": {"max_speed": 2.8, "fuel_cap": 625.0, "fuel_rate": 45.0, "priority": 2, "name": "Бульдозер"},
	"loader": {"max_speed": 6.0, "fuel_cap": 250.0, "fuel_rate": 16.0, "priority": 2, "name": "Фронтальный погрузчик"},
	"ural_prm": {"max_speed": 13.0, "fuel_cap": 300.0, "fuel_rate": 12.0, "priority": 2, "name": "Передвижная ремонтная мастерская"},
	"kamaz_bus": {"max_speed": 16.0, "fuel_cap": 350.0, "fuel_rate": 14.0, "priority": 3, "name": "Вахтовый автобус"},
	"paz": {"max_speed": 16.0, "fuel_cap": 105.0, "fuel_rate": 9.0, "priority": 3, "name": "Автобус"},
	"hilux": {"max_speed": 18.0, "fuel_cap": 80.0, "fuel_rate": 4.0, "priority": 1, "name": "Служебный автомобиль"},
	"l200": {"max_speed": 18.0, "fuel_cap": 75.0, "fuel_rate": 4.0, "priority": 1, "name": "Служебный автомобиль"},
	"patriot": {"max_speed": 16.0, "fuel_cap": 72.0, "fuel_rate": 4.5, "priority": 1, "name": "Автомобиль горного мастера"},
	"grader": {"max_speed": 8.0, "fuel_cap": 400.0, "fuel_rate": 18.0, "priority": 2, "name": "Автогрейдер"},
	"uaz": {"max_speed": 16.0, "fuel_cap": 80.0, "fuel_rate": 4.0, "priority": 1, "name": "Служебный автомобиль"},
}

static func spec(s: Dictionary) -> Dictionary:
	var out: Dictionary = KIND_SPEC.get(s.kind, {}).duplicate()
	out.merge(s, true)
	return out
