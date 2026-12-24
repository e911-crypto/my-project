shader_type spatial;
// Стёкла и фары: пыль ложится плёнкой и снижает прозрачность.
render_mode blend_mix, depth_draw_opaque, cull_disabled, diffuse_burley, specular_schlick_ggx;
#define GLASS
#include "res://shaders/soiled_body.gdshaderinc"
