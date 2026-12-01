shader_type spatial;
// Волосы, второй проход: полупрозрачные кончики и края прядей (смешивание поверх плотной середины, глубину не пишет) —
// мягкий край причёски вместо «вырезанного» силуэта
render_mode cull_disabled, blend_mix, depth_draw_never, diffuse_burley, specular_schlick_ggx;
#define HAIR_FRINGE
#include "res://shaders/hair_common.gdshaderinc"
