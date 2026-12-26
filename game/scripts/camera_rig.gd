class_name CameraRig
extends Node3D
## Камера управления предприятием: ПКМ — поворот, ЛКМ/СКМ — перемещение, колесо — масштаб,
## WASD/стрелки — перемещение, Q/E — поворот, слежение за выбранной техникой.

var cam: Camera3D
var target := Vector3(-300, -40, -150)
var yaw := deg_to_rad(-35.0)
var pitch := deg_to_rad(38.0)
var dist := 520.0
var follow: Node3D = null
var _drag_rot := false
var _drag_pan := false
var _smooth_target := Vector3.ZERO
var terrain = null

func _ready() -> void:
	cam = Camera3D.new(); cam.fov = 50.0; cam.near = 0.5; cam.far = 16000.0
	add_child(cam); cam.current = true
	_smooth_target = target

func set_view(tgt: Vector3, y: float, p: float, d: float) -> void:
	target = tgt; _smooth_target = tgt; yaw = y; pitch = p; dist = d; _apply()

func _unhandled_input(ev: InputEvent) -> void:
	if ev is InputEventMouseButton:
		if ev.button_index == MOUSE_BUTTON_WHEEL_UP and ev.pressed: dist = maxf(8.0, dist * 0.88)
		elif ev.button_index == MOUSE_BUTTON_WHEEL_DOWN and ev.pressed: dist = minf(2400.0, dist * 1.13)
		elif ev.button_index == MOUSE_BUTTON_RIGHT: _drag_rot = ev.pressed
		elif ev.button_index == MOUSE_BUTTON_MIDDLE or ev.button_index == MOUSE_BUTTON_LEFT: _drag_pan = ev.pressed and (ev.button_index == MOUSE_BUTTON_MIDDLE or ev.shift_pressed or ev.button_index == MOUSE_BUTTON_LEFT)
	elif ev is InputEventMouseMotion:
		if _drag_rot:
			yaw -= ev.relative.x * 0.005; pitch = clampf(pitch + ev.relative.y * 0.004, deg_to_rad(5), deg_to_rad(85))
		elif _drag_pan:
			var k := dist * 0.0016
			var right := Vector3(cos(yaw), 0, -sin(yaw)); var fwd := Vector3(sin(yaw), 0, cos(yaw))
			target -= right * ev.relative.x * k; target -= fwd * ev.relative.y * k
			follow = null

func _process(dt: float) -> void:
	var mv := Vector3.ZERO
	var right := Vector3(cos(yaw), 0, -sin(yaw)); var fwd := Vector3(sin(yaw), 0, cos(yaw))
	if Input.is_key_pressed(KEY_W) or Input.is_key_pressed(KEY_UP): mv -= fwd
	if Input.is_key_pressed(KEY_S) or Input.is_key_pressed(KEY_DOWN): mv += fwd
	if Input.is_key_pressed(KEY_A) or Input.is_key_pressed(KEY_LEFT): mv -= right
	if Input.is_key_pressed(KEY_D) or Input.is_key_pressed(KEY_RIGHT): mv += right
	if Input.is_key_pressed(KEY_Q): yaw += dt * 1.2
	if Input.is_key_pressed(KEY_E): yaw -= dt * 1.2
	if mv != Vector3.ZERO:
		target += mv.normalized() * dist * 0.9 * dt; follow = null
	if follow and is_instance_valid(follow):
		target = follow.global_position + Vector3(0, 2, 0)
	if terrain:
		var gy: float = terrain.height_at(target.x, target.z)
		if not follow: target.y = lerpf(target.y, gy, minf(1.0, dt * 3.0))
	_smooth_target = _smooth_target.lerp(target, minf(1.0, dt * 8.0))
	_apply()

func _apply() -> void:
	var off := Vector3(sin(yaw) * cos(pitch), sin(pitch), cos(yaw) * cos(pitch)) * dist
	var p := _smooth_target + off
	if terrain:
		var hp: float = G.world.mining.heap_at(p.x, p.z) if G.world != null and G.world.mining != null else 0.0      # навал взорванной породы — тоже земля
		var gy: float = terrain.height_at(p.x, p.z) + hp + clampf(dist * 0.3, 0.4, 3.0)   # вблизи камеру можно опустить ниже
		if p.y < gy: p.y = gy
	cam.global_position = p
	cam.look_at(_smooth_target, Vector3.UP)
