shader_type spatial;
// Краска, металл, пластик техники с пылью и грязью (soil.gdshaderinc) — один проход вместо слоя material_overlay.
render_mode cull_disabled, diffuse_burley, specular_schlick_ggx;
#include "res://shaders/soiled_body.gdshaderinc"
