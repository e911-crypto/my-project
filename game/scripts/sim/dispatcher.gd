class_name Dispatcher
extends Node
## Горный диспетчер: распределяет самосвалы по экскаваторам согласно плану,
## выпускает технику на линию по одному, ведёт учёт рейсов.

var plan := {"EX1": 0.4, "EX2": 0.6}   # доля самосвалов на руде / вскрыше
var trips := 0
var last_depart := -999.0

func assign_truck(v) -> Variant:
	var faces: Array = []
	for F in G.world.mining.faces.values():
		if F.ex and not F.ex.fault and not F.get("blast_block", false) and not F.has("slope_hold") and not F.ex.get("blast_hold") and not F.ex.get("vhms_soon") and not F.ex.get("vhms_hold") and F.pile.tonnes > 30.0: faces.append(F)
	if faces.is_empty(): return null
	var trucks: Array = G.world.vehicles.filter(func(x): return x is HaulTruck and x.fault == null)
	var best = null; var best_score := INF
	for F in faces:
		var assigned := trucks.filter(func(t): return t.assigned == F).size()
		var target := maxf(1.0, round(trucks.size() * plan.get(F.id, 0.5)))
		var score: float = assigned / target + F.queue.size() * 0.15
		if score < best_score: best_score = score; best = F
	v.assigned = best
	return best

func can_depart(v) -> bool:
	if v.get("vhms_hold"): return false   # идёт съём данных VHMS
	if G.world.shifts and not G.world.shifts.cleared(v): return false   # без ЕО заступившей бригады выезд запрещён
	if G.minutes - last_depart < 1.2: return false
	last_depart = G.minutes
	G.add_log("Диспетчер", "Самосвал №%s: выезд на линию разрешён" % v.number, "info")
	return true
