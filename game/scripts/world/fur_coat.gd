class_name FurCoat
extends RefCounted
## Шерсть зверя из файла *_fur.bin (tools/town/furlib.py): волоски лежат в двух текстурах, одна и та же лента рисуется по разу на волосок (shaders/fur_strand.gdshader).
var node: MultiMeshInstance3D; var mat: ShaderMaterial; var count := 0; var full := 0.42      # full — до какой дальности (м, при угле обзора 90°) видны все волоски
static var _strand: ArrayMesh
static func strand() -> ArrayMesh:
	if _strand: return _strand
	var v := PackedVector3Array(); var ix := PackedInt32Array(); var SEG := 4
	for k in SEG: v.append(Vector3(1, float(k) / SEG, 0)); v.append(Vector3(-1, float(k) / SEG, 0))
	v.append(Vector3(0, 1, 0))
	for k in SEG - 1: ix.append_array([2 * k, 2 * k + 1, 2 * k + 2, 2 * k + 1, 2 * k + 3, 2 * k + 2])
	ix.append_array([2 * SEG - 2, 2 * SEG - 1, 2 * SEG]); var nr := PackedVector3Array(); nr.resize(v.size()); nr.fill(Vector3.UP); var ar := []; ar.resize(Mesh.ARRAY_MAX); ar[Mesh.ARRAY_VERTEX] = v; ar[Mesh.ARRAY_NORMAL] = nr; ar[Mesh.ARRAY_INDEX] = ix
	_strand = ArrayMesh.new(); _strand.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, ar); return _strand
func load_file(path: String, box: AABB) -> bool:
	var f := FileAccess.open(path, FileAccess.READ)
	if f == null: push_warning("нет шерсти: " + path); return false
	count = f.get_32(); var tw := f.get_32(); var ha := f.get_32(); var hb := f.get_32(); var sz := f.get_32(); var raw := f.get_buffer(f.get_length() - 20).decompress(sz, FileAccess.COMPRESSION_DEFLATE); var na := tw * ha * 8
	mat = ShaderMaterial.new(); mat.shader = load("res://shaders/fur_strand.gdshader"); mat.set_shader_parameter("fa", ImageTexture.create_from_image(Image.create_from_data(tw, ha, false, Image.FORMAT_RGBAH, raw.slice(0, na)))); mat.set_shader_parameter("fb", ImageTexture.create_from_image(Image.create_from_data(tw, hb, false, Image.FORMAT_RGBA8, raw.slice(na))))
	var mm := MultiMesh.new(); mm.transform_format = MultiMesh.TRANSFORM_3D; mm.mesh = strand(); mm.instance_count = count
	node = MultiMeshInstance3D.new(); node.multimesh = mm; node.material_override = mat; node.custom_aabb = box; node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF; node.set_meta("rt", false); node.layers = 2; return true
func pose(bones: Array[Projection], sway: Vector3, at: Vector3) -> void:
	bones.resize(64); mat.set_shader_parameter("bones", bones); mat.set_shader_parameter("sway", sway); var c := node.get_viewport().get_camera_3d() if node.is_inside_tree() else null
	var d := c.global_position.distance_to(at) * tan(deg_to_rad(c.fov) * 0.5) if c else full; var k := clampf(full / maxf(d, 0.05), 0.012, 1.0); node.multimesh.visible_instance_count = int(count * k); mat.set_shader_parameter("wide", minf(pow(1.0 / k, 0.85), 14.0))      # издали волосков меньше, но они шире
