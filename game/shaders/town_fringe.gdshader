shader_type spatial;
render_mode cull_back, blend_mix, depth_draw_never, diffuse_burley, specular_schlick_ggx;
// Кромка газона: дернина редеет и сходит в степной грунт (доля — в цвете вершины)
#define FRINGE
#include "res://shaders/town_common.gdshaderinc"
