class_name ShadowLights
extends Node
## Тени от искусственного света: фонари, прожекторы, лампы в помещениях, фары, маячки. Тень получают ближайшие к камере и самые яркие источники — сколько тянет видеокарта;
## у остальных она снята, поэтому кадр не тяжелеет. Размер светильника задаёт мягкость: у самой ножки стола тень резкая, дальше расплывается.
static var me: ShadowLights = null
const N := [3, 8, 20]
var all: Array = []; var _t := 9.0; var on := {}

static func ensure() -> void:
	if me != null and is_instance_valid(me): return
	me = ShadowLights.new(); me.name = "ShadowLights"; G.world.add_child(me)
func _ready() -> void:
	var vp := get_viewport(); vp.positional_shadow_atlas_size = 8192; vp.positional_shadow_atlas_16_bits = true; vp.positional_shadow_atlas_quad_0 = Viewport.SHADOW_ATLAS_QUADRANT_SUBDIV_4; vp.positional_shadow_atlas_quad_1 = Viewport.SHADOW_ATLAS_QUADRANT_SUBDIV_16; vp.positional_shadow_atlas_quad_2 = Viewport.SHADOW_ATLAS_QUADRANT_SUBDIV_16; vp.positional_shadow_atlas_quad_3 = Viewport.SHADOW_ATLAS_QUADRANT_SUBDIV_64
	RenderingServer.positional_soft_shadow_filter_set_quality(RenderingServer.SHADOW_QUALITY_SOFT_HIGH)
	for l in get_tree().root.find_children("*", "Light3D", true, false): _add(l)
	get_tree().node_added.connect(_add)
func _add(n: Node) -> void:
	if not (n is OmniLight3D or n is SpotLight3D) or n.has_meta("no_shadow"): return
	all.append(n)
	if n.light_size <= 0.0: n.light_size = 0.10 if n is OmniLight3D else 0.06
	n.shadow_bias = 0.04; n.shadow_blur = 0.8
	n.shadow_normal_bias = 1.0 if (n.omni_range if n is OmniLight3D else n.spot_range) < 9.0 else 2.6      # у дальних ламп точка карты теней крупнее: при скользящем свете стена рябила
func pick(cam: Camera3D) -> void:
	var c := cam.global_position; var f := -cam.global_basis.z; var q: Array = []; var keep: Array = []
	var e = G.world.get("env_ctrl"); var day: bool = e != null and e.daylight > 0.5 and e.get("_roof") < 0.5      # днём снаружи тени от ламп за окнами не видны, а каждая лампа шесть раз рисует всё здание
	for l in all:
		if not is_instance_valid(l): continue
		keep.append(l); if day or not l.is_inside_tree() or not l.is_visible_in_tree() or l.light_energy < 0.02: continue
		var r: float = l.omni_range if l is OmniLight3D else l.spot_range; var o: Vector3 = l.global_position - c; var d := o.length(); if d > 60.0 + r or (d > r and o.dot(f) < -r): continue
		q.append([l.light_energy * r / (3.0 + d), l])
	all = keep; q.sort_custom(func(a, b): return a[0] > b[0]); var lvl := clampi(int(G.world.hud.settings.gfx) if G.world.get("hud") != null and G.world.hud.get("settings") != null else 2, 0, 2); var now := {}
	for i in mini(q.size(), N[lvl]): now[q[i][1]] = true; if not q[i][1].shadow_enabled: q[i][1].shadow_enabled = true
	for l in on: if is_instance_valid(l) and not now.has(l): l.shadow_enabled = false
	on = now
func _process(dt: float) -> void:
	_t += dt; if _t < 0.2: return
	_t = 0.0; var cam := get_viewport().get_camera_3d(); if cam != null: pick(cam)
