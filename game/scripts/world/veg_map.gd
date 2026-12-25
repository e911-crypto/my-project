class_name VegMap
extends Node
## Густота травы, кустов и камней по местности: карты 1 м считает видеокарта один раз (veg_map.gdshader), процессор берёт наибольшее по клеткам 8 м и рисует
## на участке только то, что там может вырасти. Рельеф сильно изменился — bake() ещё раз.
static var me: VegMap
static func get_me() -> VegMap: return me if me != null and is_instance_valid(me) else null
var a: ImageTexture      # трава, полынь, зелень, ковыль
var b: ImageTexture      # кусты, сухостой, камни, голый грунт
var ma := PackedByteArray()
var mb := PackedByteArray()
var raw_b := PackedByteArray()      # карта b целиком (2000 × 2000 × 4): по ней StoneSense узнаёт, какие камни есть на земле
var ready_ := false
signal baked
func setup(t: Terrain) -> void:
	me = self; name = "VegMap"; if DisplayServer.get_name() == "headless": return
	bake.call_deferred(t)
## Площадка забоя ушла вперёд или задана впервые — карта считается заново; повторные просьбы во время счёта сливаются в одну
var _busy := false
var _again := false
func refresh(t: Terrain) -> void:
	if _busy or not ready_:
		_again = true
		return
	bake.call_deferred(t)
func bake(t: Terrain) -> void:
	_busy = true; _again = false
	var A := await _pass(t, 0, 2000, null); var B := await _pass(t, 1, 2000, null); a = ImageTexture.create_from_image(A); b = ImageTexture.create_from_image(B); raw_b = B.get_data()
	ma = (await _pass(t, 2, 250, a)).get_data(); mb = (await _pass(t, 3, 250, b)).get_data(); ready_ = true; _busy = false; baked.emit()
	if _again: bake.call_deferred(t)
func _pass(t: Terrain, what: int, n: int, src: Texture2D) -> Image:
	var v := SubViewport.new(); v.size = Vector2i(n, n); v.disable_3d = true; v.transparent_bg = true; v.render_target_update_mode = SubViewport.UPDATE_ONCE; var r := ColorRect.new(); r.size = Vector2(n, n)
	var m := ShaderMaterial.new(); m.shader = load("res://shaders/veg_map.gdshader"); t.maps.bind(m); m.set_shader_parameter("lf_sdf", t.material.get_shader_parameter("lf_sdf")); m.set_shader_parameter("what", what); if src != null: m.set_shader_parameter("src", src)
	r.material = m; v.add_child(r); add_child(v); await RenderingServer.frame_post_draw; var im := v.get_texture().get_image(); im.convert(Image.FORMAT_RGBA8); v.queue_free(); return im
## Наибольшая густота на участке: k — номер канала (0…3 — карта a, 4…7 — карта b)
func most(k: int, x: float, z: float, size: float) -> float:
	var M := ma if k < 4 else mb; var c := k % 4; var i0 := clampi(int((x + 1000.0) / 8.0), 0, 249); var i1 := clampi(int((x + size + 999.99) / 8.0), 0, 249); var j0 := clampi(int((z + 1000.0) / 8.0), 0, 249); var j1 := clampi(int((z + size + 999.99) / 8.0), 0, 249); var o := 0
	for j in range(j0, j1 + 1): for i in range(i0, i1 + 1): o = maxi(o, M[(j * 250 + i) * 4 + c])
	return o / 255.0
