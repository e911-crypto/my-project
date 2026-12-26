extends SceneTree
## разрез кузова по оси и у борта: y пола и z передней стенки по снятым сеткам
func _init() -> void:
	var m: ArrayMesh = load("res://assets/bedliner/haul.res")
	var A: Array = m.surface_get_arrays(0)
	var v: PackedVector3Array = A[0]
	var n: PackedVector3Array = A[1]
	var o: Array = []
	for i: int in v.size():
		if absf(v[i].x) < 0.03 and v[i].z > 1.5: o.append([v[i].z, v[i].y, n[i].snappedf(0.01), A[5][i].x])
	o.sort()
	for q: Array in o: print("П ", q)
	quit()
