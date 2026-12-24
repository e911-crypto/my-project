shader_type spatial;
// Жёлтая эмаль с лаком: под пылью лак гаснет.
render_mode cull_disabled, diffuse_burley, specular_schlick_ggx;
#define COAT
#include "res://shaders/soiled_body.gdshaderinc"
