shader_type spatial;
render_mode cull_disabled, diffuse_burley, specular_schlick_ggx, alpha_to_coverage, depth_prepass_alpha;
// Деревья, живая изгородь, цветы и газон городка — сканы Poly Haven (CC0). Цвет вершины: r — случайное число листа, g — размах качания, b — затенение кроны.
// Листья распускаются с конца апреля, желтеют с сентября и к ноябрю опадают; тонкие ветви гнутся по ветру, листья дрожат.
#include "res://shaders/plant.gdshaderinc"
