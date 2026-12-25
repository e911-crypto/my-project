class_name ParticleShadows
## Своя тень у мелких предметов (заказчик 25.12.2026: «у любой частицы должна быть своя динамическая тень»).
## Карта теней солнца даёт точку около 1 см — крошку, окурок и лист она не передаёт. Тень — вторая отрисовка
## того же MultiMesh, спроецированная на землю вдоль солнца: движется вместе с предметом и видна чётко.
## Высота центра предмета над землёй — в INSTANCE_CUSTOM.b.

static var _mats: Array = []
static var _nodes: Array = []
static var _on := true
static var _sun := Vector3(0.35, 0.45, -0.3)
static var _cut: Shader = null

static func add(mmi: MultiMeshInstance3D, k := 0.55, alpha_tex: Texture2D = null) -> MultiMeshInstance3D:
	var m := ShaderMaterial.new()
	var base: Shader = load("res://shaders/particle_shadow.gdshader")
	if alpha_tex != null:
		if _cut == null:
			_cut = Shader.new(); _cut.code = "#define PSH_CUT\n" + base.code
		m.shader = _cut; m.set_shader_parameter("tx_d", alpha_tex)
	else:
		m.shader = base
	m.set_shader_parameter("psh_k", k); m.set_shader_parameter("sun_dir", _sun); _mats.append(m)
	var s := MultiMeshInstance3D.new(); s.name = "Shadow"; s.multimesh = mmi.multimesh; s.material_override = m
	s.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF; s.visibility_range_end = mmi.visibility_range_end
	s.custom_aabb = mmi.custom_aabb; s.set_meta("rt", false); s.visible = _on; _nodes.append(s); mmi.add_child(s)
	return s

## Материалы со своей веткой тени (ковёр листвы): то же солнце и тот же выключатель
static func register(m: ShaderMaterial, n: Node3D) -> void:
	m.set_shader_parameter("sun_dir", _sun); n.visible = _on; _nodes.append(n)
	if not _mats.has(m): _mats.append(m)
	if _nodes.size() % 512 == 0: _nodes = _nodes.filter(func(q): return is_instance_valid(q))

## Качество графики: на низком тени частиц выключены (лишний проход отрисовки)
static func quality(lvl: int) -> void:
	_on = lvl >= 1
	for s in _nodes:
		if is_instance_valid(s):
			s.visible = _on

## Направление на солнце — из EnvironmentCtrl; материалы обновляются, когда солнце сдвинулось заметно
static func sun(dir: Vector3) -> void:
	if dir.angle_to(_sun) < 0.004: return
	_sun = dir
	for m: ShaderMaterial in _mats: m.set_shader_parameter("sun_dir", dir)
