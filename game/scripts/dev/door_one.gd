extends SceneTree
## Проверка дверей одного здания без мира (оболочка, обстановка помещений, створки): быстро и с малой памятью.
## -s scripts/dev/door_one.gd -- <здание> [номер створки]
var _run: RefCounted
func _init() -> void: _go.call_deferred()
func _go() -> void:
	await process_frame
	var a := OS.get_cmdline_user_args(); _run = load("res://scripts/dev/door_one_run.gd").new(); await _run.go(self, a[0], int(a[1]) if a.size() > 1 else -1)
