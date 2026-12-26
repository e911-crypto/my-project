extends RefCounted
## shopjob.gd [набор x y z] — поставить набор предметов (shop — пост 2 РМУ, office — кабинет кладовщика) в уже загруженный мир; в новой загрузке их ставит site_detail.gd
static func run(m: Node, a: Array) -> void:
	var kit: String = str(a[0]) if a.size() > 0 else "shop"
	var at: Vector3 = Vector3(float(a[1]), float(a[2]), float(a[3])) if a.size() > 3 else Vector3(140.0, 0.205, 98.0)
	if m.find_child("Job_" + kit, true, false) != null:
		print("ПРЕДМЕТЫ ", kit, " уже стоят")
		return
	var s: GDScript = GDScript.new()      # сервер запущен раньше, чем появился класс: берём текст, а не класс
	s.source_code = FileAccess.get_file_as_string("res://scripts/world/shop_job.gd").replace("class_name ShopJob\n", "")
	var e: int = s.reload()
	var p: Node = m.get_node_or_null("world")
	if e == OK:
		s.call("build", p if p is Node3D else m, at, kit)
	var j: Node = m.find_child("Job_" + kit, true, false)
	print("ПРЕДМЕТЫ ", kit, ": ", e, " ", j.get_child_count() if j != null else -1, " ", (j as Node3D).global_position if j != null else null)
