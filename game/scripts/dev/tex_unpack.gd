extends RefCounted
class_name TexUnpack
## Съёмка на программном рендере: процессор распаковывает сжатую текстуру заново при каждом обращении, поэтому
## перед кадром текстуры видимых предметов заменяются теми же картинками без сжатия (RGBA8 / RG8). Вид не меняется.
static var done := {}
static var bytes := 0
static func _mat(M: Material, out: Dictionary) -> void:
	if M == null or out.has(M): return
	out[M] = true
	if M.next_pass != null: _mat(M.next_pass, out)
static func _tex(M: Material) -> Array:
	var q := []
	if M is BaseMaterial3D:
		for i in BaseMaterial3D.TEXTURE_MAX: q.append((M as BaseMaterial3D).get_texture(i))
	elif M is ShaderMaterial and (M as ShaderMaterial).shader != null:
		for p: Dictionary in (M as ShaderMaterial).shader.get_shader_uniform_list():
			if p.type == TYPE_OBJECT: q.append((M as ShaderMaterial).get_shader_parameter(p.name))
	return q
## bit — слой отобранных предметов; budget — сколько мегабайт ещё можно занять
static func visible(L: Array, bit: int, budget := 2600.0) -> int:
	var mats := {}; var t0 := Time.get_ticks_msec(); var n := 0; var miss := 0
	for e: Array in L:
		if not is_instance_valid(e[0]) or (e[0] as VisualInstance3D).layers & bit == 0: continue
		var g: GeometryInstance3D = e[0]; _mat(g.material_override, mats); _mat(g.material_overlay, mats); var me: Mesh = null
		if g is MeshInstance3D:
			me = (g as MeshInstance3D).mesh; for i in (g as MeshInstance3D).get_surface_override_material_count(): _mat((g as MeshInstance3D).get_surface_override_material(i), mats)
		elif g is MultiMeshInstance3D and (g as MultiMeshInstance3D).multimesh != null: me = (g as MultiMeshInstance3D).multimesh.mesh
		if me != null: for i in me.get_surface_count(): _mat(me.surface_get_material(i), mats)
	for M: Material in mats:
		for T in _tex(M):
			if not T is Texture2D or done.has(T) or T is ViewportTexture: continue
			var w := (T as Texture2D).get_width(); var h := (T as Texture2D).get_height(); if w * h < 64 * 64: continue
			if bytes / 1048576.0 > budget: miss += 1; continue
			done[T] = true; var im: Image = T.get_image(); if im == null or not im.is_compressed(): continue
			if im.decompress() != OK: miss += 1; continue
			var r := RenderingServer.texture_2d_create(im); RenderingServer.texture_replace((T as Texture2D).get_rid(), r); bytes += im.get_data_size(); n += 1
	print("ТЕКСТУРЫ без сжатия: ещё ", n, " из ", mats.size(), " материалов, всего ", bytes / 1048576, " МБ, не тронуто ", miss, "; ", Time.get_ticks_msec() - t0, " мс"); return n
