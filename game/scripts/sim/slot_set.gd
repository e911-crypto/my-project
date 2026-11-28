class_name SlotSet
extends RefCounted
## Места стоянки/заправки — машины не встают друг в друга
var slots: Array = []
func _init(pts: Array) -> void:
	for p in pts: slots.append({"p": p, "v": null})
func slot_for(v) -> Vector3:
	for s in slots: if s.v == v: return s.p
	for s in slots:
		if s.v == null or not is_instance_valid(s.v):
			s.v = v; return s.p
	return slots[0].p
func release(v) -> void:
	for s in slots: if s.v == v: s.v = null
