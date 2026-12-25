shader_type spatial;
// То же, но с остатком лака на краске.
render_mode cull_back, diffuse_burley, specular_schlick_ggx;
#define COAT
#include "res://shaders/worn_body.gdshaderinc"
