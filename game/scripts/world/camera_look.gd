class_name CameraLook
extends CanvasLayer
## Картинка как из фотоаппарата: виньетирование, следы объектива, зерно матрицы (shaders/camera_look.gdshader). Под интерфейсом; отключается настройкой «Плёнка и объектив».
static var me: CameraLook
var m: ShaderMaterial
static func ensure(p: Node) -> void:
	if me != null and is_instance_valid(me): return
	me = CameraLook.new(); me.name = "CameraLook"; me.layer = -10; p.add_child(me)
	var r := ColorRect.new(); r.set_anchors_preset(Control.PRESET_FULL_RECT); r.mouse_filter = Control.MOUSE_FILTER_IGNORE; me.m = ShaderMaterial.new(); me.m.shader = load("res://shaders/camera_look.gdshader"); r.material = me.m; me.add_child(r)
func _process(_dt: float) -> void:
	SunGlare.step(m, get_viewport().get_camera_3d(), _dt)
	m.set_shader_parameter("iso", NightLight.me.scot if NightLight.me != null else 0.0); m.set_shader_parameter("seed", float(Engine.get_frames_drawn() % 61) * 3.7)
