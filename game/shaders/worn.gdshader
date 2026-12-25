shader_type spatial;
// Старая рабочая техника: один проход вместо слоя грязи поверх материала (worn_body.gdshaderinc).
render_mode cull_back, diffuse_burley, specular_schlick_ggx;
#include "res://shaders/worn_body.gdshaderinc"
