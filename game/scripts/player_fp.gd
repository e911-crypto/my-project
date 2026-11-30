class_name PlayerFP
extends CharacterBody3D
## Вид от первого лица (клавиша F): ходьба по площадке и внутри зданий — WASD/стрелки, мышь — обзор,
## Shift — быстрый шаг, Ctrl — присесть, E — открыть/закрыть ближайшую дверь, F или Esc — вернуться к управлению.
## Рост глаз 1,65 м; капсула 0,3 × 1,75 м сталкивается со стенами, мебелью, техникой и рельефом.

const WALK := 1.5
const RUN := 3.6
const EYE := 1.65
var cam: Camera3D
var yaw := 0.0
var pitch := 0.0
var _crouch := 0.0
var _bob := 0.0
var hint: Label

func _ready() -> void:
	var cs := CollisionShape3D.new(); var cap := CapsuleShape3D.new(); cap.radius = 0.3; cap.height = 1.75
	cs.shape = cap; cs.position.y = 0.875; add_child(cs)
	collision_mask = 1 | 2           # 1 — рельеф, здания из моделей, техника; 2 — сооружения, построенные кодом
	floor_snap_length = 0.4; floor_max_angle = deg_to_rad(50.0)
	cam = Camera3D.new(); cam.fov = 72.0; cam.near = 0.05; cam.far = 16000.0; cam.position.y = EYE; add_child(cam)
	var cl := CanvasLayer.new(); add_child(cl)
	hint = Label.new(); hint.text = "Вид от первого лица · WASD — ходьба · мышь — обзор · Shift — быстрее · Ctrl — присесть · F / Esc — выход"
	hint.position = Vector2(16, 16); hint.add_theme_color_override("font_color", Color(1, 1, 1, 0.85))
	hint.add_theme_color_override("font_outline_color", Color(0, 0, 0)); hint.add_theme_constant_override("outline_size", 6); cl.add_child(hint)
	var dot := ColorRect.new(); dot.color = Color(1, 1, 1, 0.7); dot.size = Vector2(4, 4); dot.set_anchors_preset(Control.PRESET_CENTER); dot.position -= Vector2(2, 2); cl.add_child(dot)

func enter(at: Vector3, heading: float) -> void:
	global_position = at; yaw = heading; pitch = 0.0
	cam.current = true
	if DisplayServer.get_name() != "headless": Input.mouse_mode = Input.MOUSE_MODE_CAPTURED

func _unhandled_input(ev: InputEvent) -> void:
	if ev is InputEventMouseMotion and Input.mouse_mode == Input.MOUSE_MODE_CAPTURED:
		yaw -= ev.relative.x * 0.0025; pitch = clampf(pitch - ev.relative.y * 0.0025, -1.45, 1.45)

func _physics_process(dt: float) -> void:
	var wish := Vector3.ZERO
	var f := Vector3(-sin(yaw), 0, -cos(yaw)); var r := Vector3(cos(yaw), 0, -sin(yaw))
	if Input.is_key_pressed(KEY_W) or Input.is_key_pressed(KEY_UP): wish += f
	if Input.is_key_pressed(KEY_S) or Input.is_key_pressed(KEY_DOWN): wish -= f
	if Input.is_key_pressed(KEY_A) or Input.is_key_pressed(KEY_LEFT): wish -= r
	if Input.is_key_pressed(KEY_D) or Input.is_key_pressed(KEY_RIGHT): wish += r
	var crouch := Input.is_key_pressed(KEY_CTRL)
	_crouch = lerpf(_crouch, 1.0 if crouch else 0.0, minf(1.0, dt * 10.0))
	var sp := (RUN if Input.is_key_pressed(KEY_SHIFT) and not crouch else WALK) * (0.5 if crouch else 1.0)
	var hv := wish.normalized() * sp
	velocity.x = lerpf(velocity.x, hv.x, minf(1.0, dt * 12.0)); velocity.z = lerpf(velocity.z, hv.z, minf(1.0, dt * 12.0))
	if not is_on_floor(): velocity.y -= 9.8 * dt
	else: velocity.y = maxf(velocity.y, -0.1)
	var pre := global_transform
	move_and_slide()
	# подъём на ступень, порог, крыльцо (до 0,38 м): если упёрлись в препятствие — пробуем шагнуть поверх
	var hmv := Vector3(hv.x, 0, hv.z) * dt
	if is_on_wall() and hmv.length() > 0.0005 and is_on_floor():
		var lift := Vector3(0, 0.38, 0)
		if not test_move(pre, lift):
			var up := pre.translated(lift)
			if not test_move(up, hmv * 3.0):
				global_position = up.origin + hmv * 3.0
				velocity.y = 0.0; apply_floor_snap()
	# покачивание головы при ходьбе — едва заметное, как у идущего человека
	var hs := Vector2(velocity.x, velocity.z).length()
	var pb := _bob
	_bob += dt * hs * 5.2
	var bob := sin(_bob) * 0.025 * clampf(hs / WALK, 0.0, 1.5)
	# шаг — каждый раз, когда голова в нижней точке; под крышей — стук по полу, снаружи — хруст снега
	if hs > 0.4 and is_on_floor() and floor(pb / PI) != floor(_bob / PI) and G.world and G.world.get("audio"):
		var q := PhysicsRayQueryParameters3D.create(global_position + Vector3(0, 1.0, 0), global_position + Vector3(0, 8.0, 0)); q.exclude = [get_rid()]
		G.world.audio.step(global_position, not get_world_3d().direct_space_state.intersect_ray(q).is_empty())
	cam.position.y = EYE - 0.6 * _crouch + bob
	cam.rotation = Vector3(pitch, yaw, 0.0)
	# страховка: провалился под рельеф — на поверхность
	if G.world and G.world.terrain:
		var gy: float = G.world.terrain.height_at(global_position.x, global_position.z)
		if global_position.y < gy - 2.0: global_position.y = gy + 0.2; velocity.y = 0.0
