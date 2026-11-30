class_name InteriorLights
extends Node3D
## Свет в помещениях здания: включается, когда камера ближе 60 м (дальше внутренность не видна — свет не считается)

var _t := 0.0
var radius := 60.0

func _process(dt: float) -> void:
	_t -= dt
	if _t > 0.0: return
	_t = 0.5
	var cam := get_viewport().get_camera_3d()
	var on := cam != null and cam.global_position.distance_to(global_position) < radius
	if visible != on: visible = on
