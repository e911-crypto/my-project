shader_type spatial;
render_mode cull_disabled, depth_draw_always, diffuse_burley, specular_schlick_ggx, shadows_disabled;
// матовое стекло душевых кабин: свет помещения из расчёта, силуэт за стеклом едва различим
#define FROST
#include "res://shaders/interior.gdshaderinc"
