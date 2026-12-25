extends SceneTree
## Двери комнат, выходящие в коридоры городка, вместе с обстановкой коридора: -s scripts/dev/camp_doors.gd -- wing|block|bar
var _run: RefCounted
func _init() -> void: _go.call_deferred()
func _go() -> void:
	await process_frame
	_run = load("res://scripts/dev/camp_doors_run.gd").new(); await _run.go(self, OS.get_cmdline_user_args()[0])
