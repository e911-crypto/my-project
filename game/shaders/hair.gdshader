shader_type spatial;
// Волосы: плотная середина прядей (отсечение по прозрачности). Общий код — hair_common.gdshaderinc;
// мягкие полупрозрачные кончики рисует второй проход (hair_fringe.gdshader, next_pass материала).
render_mode cull_disabled, diffuse_burley, specular_schlick_ggx;
#include "res://shaders/hair_common.gdshaderinc"
