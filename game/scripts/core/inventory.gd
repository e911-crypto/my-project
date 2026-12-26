class_name Inventory
extends RefCounted
## Складской учёт ТМЦ и ГСМ (п. 77.10). Каждое изменение остатка — только операцией с документом-основанием:
## поступление, внутреннее перемещение, возврат, списание. Отрицательных остатков нет: операция, для которой
## не хватает количества, отклоняется. Бесконечных запасов и автопополнения нет — только заказ и поставка.

signal changed

const LOCS := {
	"main": "Основной склад ТМЦ",
	"gsm": "Склад ГСМ и масел",
	"rmu": "Склад ремонтно-механической службы (РМУ)",
	"temp": "Временное место хранения",
	"reuse": "Б/у и восстановленные запчасти",
}

var items := {}      # key → {key, cat, name, unit, kind, price, min, pack}
var stock := {}      # loc → {key: qty}
var reserved := {}   # key → qty (резерв под заявки на ТО — на складе-источнике)
var totals := {}     # key → {init, rec, iss, ret, wo}
var moves: Array = []   # история операций
var orders: Array = []  # заказы поставщику: {key, qty, eta_m, doc, status}

func _init() -> void:
	for l in LOCS: stock[l] = {}

func add_item(key: String, d: Dictionary) -> void:
	if items.has(key): return
	items[key] = d.merged({"key": key}, true)
	totals[key] = {"init": 0.0, "rec": 0.0, "iss": 0.0, "ret": 0.0, "wo": 0.0}

## Основное место хранения позиции: масла и жидкости — склад ГСМ, остальное — склад ТМЦ
func home(key: String) -> String:
	return "main" if items[key].kind == "filter" else "gsm"

func qty(loc: String, key: String) -> float:
	return float(stock[loc].get(key, 0.0))

func available(key: String) -> float:
	return maxf(0.0, qty(home(key), key) - float(reserved.get(key, 0.0)))

func _log(op: String, key: String, from: String, to: String, q: float, doc: String) -> void:
	moves.append({"t": G.format_time(), "m": G.minutes, "op": op, "key": key, "from": from, "to": to, "qty": q, "doc": doc})
	if moves.size() > 4000: moves = moves.slice(moves.size() - 4000)

## Начальный остаток (инвентаризация на начало игры)
func set_initial(key: String, q: float, doc: String) -> void:
	var h := home(key)
	stock[h][key] = qty(h, key) + q
	totals[key].init += q
	_log("Начальный остаток", key, "", h, q, doc)

## Оперативный запас на участке (на начало игры): лежит на стеллаже РМУ, учитывается отдельно от основного склада
func set_initial_at(loc: String, key: String, q: float, doc: String) -> void:
	stock[loc][key] = qty(loc, key) + q
	totals[key].init += q
	_log("Начальный остаток", key, "", loc, q, doc)

## Поступление от поставщика на склад-хранитель
func receive(key: String, q: float, doc: String) -> void:
	var h := home(key)
	stock[h][key] = qty(h, key) + q
	totals[key].rec += q
	_log("Поступление", key, "Поставщик", h, q, doc)
	changed.emit()

## Внутреннее перемещение. Отклоняется, если на месте-отправителе не хватает количества.
func move(key: String, from: String, to: String, q: float, doc: String, op := "Перемещение") -> bool:
	if q <= 0.0: return true
	if qty(from, key) + 1e-6 < q: return false
	stock[from][key] = qty(from, key) - q
	stock[to][key] = qty(to, key) + q
	if from == home(key) and to != home(key): totals[key].iss += q
	if to == home(key) and from != home(key): totals[key].ret += q
	_log(op, key, from, to, q, doc)
	changed.emit()
	return true

## Списание фактически использованного количества (только с указанного места хранения)
func write_off(key: String, loc: String, q: float, doc: String) -> bool:
	if q <= 0.0: return true
	if qty(loc, key) + 1e-6 < q: return false
	stock[loc][key] = qty(loc, key) - q
	totals[key].wo += q
	_log("Списание", key, loc, "Израсходовано на ТО", q, doc)
	changed.emit()
	return true

## Резерв под заявку: не больше доступного. Возвращает зарезервированное количество.
func reserve(key: String, q: float) -> float:
	var r := minf(q, available(key))
	reserved[key] = float(reserved.get(key, 0.0)) + r
	return r

func unreserve(key: String, q: float) -> void:
	reserved[key] = maxf(0.0, float(reserved.get(key, 0.0)) - q)

## Заказ поставщику (поставка — в указанное игровое время)
func order(key: String, q: float, eta_m: float, doc: String) -> void:
	orders.append({"key": key, "qty": q, "eta_m": eta_m, "doc": doc, "status": "Заказано"})

func on_order(key: String) -> float:
	var s := 0.0
	for o in orders: if o.key == key and o.status == "Заказано": s += o.qty
	return s

func to_dict() -> Dictionary:
	return {"items": items, "stock": stock, "reserved": reserved, "totals": totals, "moves": moves, "orders": orders}

func from_dict(d: Dictionary) -> void:
	items = d.get("items", {}); stock = d.get("stock", stock); reserved = d.get("reserved", {})
	totals = d.get("totals", {}); moves = d.get("moves", []); orders = d.get("orders", [])
	for l in LOCS: if not stock.has(l): stock[l] = {}
	changed.emit()
