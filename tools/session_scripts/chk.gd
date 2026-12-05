extends SceneTree
func _init():
	var st = load("res://scripts/core/staff.gd").new()
	var miss := 0; var used := {}
	for p in st.people:
		var h: String = Staff.head_id(p)
		if not ResourceLoader.exists("res://assets/heads/%s.glb" % h): miss += 1; print("НЕТ ГОЛОВЫ: ", p.name, " ", h)
		used[h] = int(used.get(h, 0)) + 1
	var dup := 0
	for k in used: if int(used[k]) > 1: dup += 1
	print("сотрудников: ", st.people.size(), "; без головы: ", miss, "; повторяющихся лиц: ", dup)
	quit()
