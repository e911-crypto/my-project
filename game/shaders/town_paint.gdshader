shader_type spatial;
render_mode cull_back, blend_mix, depth_draw_never, diffuse_burley, specular_schlick_ggx;
// Дорожная разметка на асфальте городка: тот же асфальт (зерно, трещины, пыль, вода, снег), поверх — изношенная краска
#define PAINT
#include "res://shaders/town_common.gdshaderinc"
