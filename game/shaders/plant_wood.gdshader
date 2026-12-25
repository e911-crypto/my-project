shader_type spatial;
render_mode cull_back, diffuse_burley, specular_schlick_ggx;
// Ствол и ветви: непрозрачные. Общий код — plant.gdshaderinc
#define WOOD
#include "res://shaders/plant.gdshaderinc"
