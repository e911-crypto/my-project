shader_type spatial;
render_mode blend_mul, depth_draw_never, cull_disabled, ambient_light_disabled, fog_disabled, specular_disabled, world_vertex_coords;
stencil_mode read, write, compare_not_equal, 1;
// Тени предметов, чьё положение задаёт процессор (мусор, крошка, песчинки): общий с ними MultiMesh, поэтому
// тень движется и кувыркается вместе с предметом. INSTANCE_CUSTOM.b — высота центра предмета над землёй, м.
#ifdef PSH_CUT
uniform sampler2D tx_d : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
#endif
uniform vec3 sun_dir = vec3(0.35, 0.45, -0.3);
uniform bool under_snow = true;          // под снегом мусор не виден — и тени нет
global uniform vec4 snow_state;
#include "res://shaders/particle_shadow_common.gdshaderinc"

void vertex() {
	float floor_y = MODEL_MATRIX[3].y - INSTANCE_CUSTOM.b;
	vec3 s = normalize(sun_dir);
	float h = max(VERTEX.y - floor_y, 0.0);
	VERTEX.xz -= s.xz / max(s.y, 0.25) * h;
	VERTEX.y = floor_y + 0.0015;
	VERTEX += normalize(CAMERA_POSITION_WORLD - VERTEX) * 0.002;      // сдвиг по лучу зрения: на экране то же место, но не мерцает в асфальте
	NORMAL = vec3(0.0, 1.0, 0.0);
	if (s.y < 0.02 || (under_snow && snow_state.x > 0.03)) VERTEX = vec3(0.0, -1e4, 0.0);
}
