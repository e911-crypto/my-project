class_name SunBounce
extends Node3D
## Отражённый свет под большим навесом: солнце освещает плиту вокруг, плита светит вверх на потолок и на стены стоек, белый потолок — вниз на тень.
## Глобального освещения в кадре нет (SDFGI на картах 2 м не видит навес), поэтому тень под навесом получалась чёрной: 1,7 % яркости при 63 % на солнце, в жизни 8–12 % (docs/RENDER_TECH.md, «Отражённый свет под навесом»).
var down: AreaLight3D; var up: AreaLight3D; var alb := 0.6; var ceil_alb := 0.75; var _t := 0.0
const DOWN := 0.30      # доля от освещённости плиты: потолок → пол (поток с плиты × альбедо потолка), подобрано по кадру mini fuel
const UP := 0.13

static func canopy(parent: Node3D, c: Vector3, size: Vector2, y_floor: float, y_ceil: float, floor_alb := 0.6) -> SunBounce:
	var b := SunBounce.new(); b.alb = floor_alb; parent.add_child(b); b.global_position = Vector3(c.x, 0, c.z); b.down = b._area(size * 0.94, y_ceil - 0.06, -PI / 2.0, (y_ceil - y_floor) * 2.4); b.up = b._area(size * 0.94, y_floor + 0.04, PI / 2.0, (y_ceil - y_floor) * 2.4); b._tick(); return b
func _area(s: Vector2, y: float, rx: float, rng: float) -> AreaLight3D:
	var a := AreaLight3D.new(); a.area_size = s; a.position.y = y; a.rotation.x = rx; a.area_range = rng; a.area_normalize_energy = false; a.shadow_enabled = false; a.light_specular = 0.0; a.light_energy = 0.0; a.distance_fade_enabled = true; a.distance_fade_begin = 320.0; a.distance_fade_length = 80.0; add_child(a); return a
func _process(dt: float) -> void:
	_t -= dt; if _t <= 0.0: _t = 0.5; _tick()
func _tick() -> void:
	var s = G.world.env_ctrl.get("sun") if G.world != null and G.world.env_ctrl != null else null; var e := 0.0
	if s is DirectionalLight3D and s.visible: e = s.light_energy * maxf(s.global_transform.basis.z.y, 0.0)
	var on := e > 0.01; down.visible = on; up.visible = on; if not on: return
	var c: Color = s.light_color; down.light_color = c; up.light_color = c; down.light_energy = e * alb * ceil_alb * DOWN; up.light_energy = e * alb * UP
