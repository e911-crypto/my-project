shader_type spatial;
// Стёкла и фары: отражение неба в полную силу (Френель, а не доля прозрачности), пыль плёнкой; в дождь — капли и струйки, каждая капля — линза:
// показывает перевёрнутую картинку того, что за стеклом (преломление по экранному снимку).
render_mode blend_premul_alpha, depth_draw_opaque, cull_disabled, diffuse_burley, specular_schlick_ggx;
#define GLASS
#include "res://shaders/soiled_body.gdshaderinc"
