class_name FuelStation
extends RefCounted
## АЗС предприятия: запас ДТ, места заправки, учёт отпуска топлива
var stock := 52000.0
var cap := 60000.0
var last_l := 0.0      # последняя выдача, л — видна на табло колонок
var slots: SlotSet
func _init(pts: Array) -> void: slots = SlotSet.new(pts)
func slot_for(v) -> Vector3: return slots.slot_for(v)
func dispense(l: float, v) -> void:
	stock -= l; last_l = l; slots.release(v)
	ShiftDocs.fuel(v, l, stock)
	G.add_money("fuel", -l * G.PRICES.diesel, "Заправка №%s: %d л" % [v.number, int(l)])
