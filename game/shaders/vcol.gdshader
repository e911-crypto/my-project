shader_type spatial;
// Мелочь с цветом в вершинах (стружка, зёрна). Цвет зажат в 0…1: у тонких полосок, повёрнутых ребром, он выходит за края треугольника и давал чёрные точки
render_mode cull_disabled;
uniform float rough = 0.7; uniform float spec = 0.3; uniform vec3 through = vec3(0.0);
void fragment() { vec3 c = clamp(COLOR.rgb, vec3(0.02), vec3(1.0)); ALBEDO = pow(c, vec3(2.2)); ROUGHNESS = rough; SPECULAR = spec; BACKLIGHT = through; }
