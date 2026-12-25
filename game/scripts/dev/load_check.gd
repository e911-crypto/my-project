extends Node
## Загрузка сценариев с автозагрузками проекта: ошибки разбора видны без запуска всей игры. Список — после «--», без списка — вся папка scripts.
func _ready() -> void:
	var q := Array(OS.get_cmdline_user_args()); if q.is_empty(): _dir("res://scripts", q)
	var bad := 0
	for p: String in q:
		var s: GDScript = load(p)
		if s == null or not s.can_instantiate(): bad += 1; print("НЕ СОБРАН ", p)
	print("СЦЕНАРИЕВ ", q.size(), ", не собрано ", bad); OS.kill(OS.get_process_id())
func _dir(d: String, q: Array) -> void:
	for f in DirAccess.get_files_at(d): if f.ends_with(".gd"): q.append(d + "/" + f)
	for e in DirAccess.get_directories_at(d): _dir(d + "/" + e, q)
