shader_type spatial;
// Свечение включённой лампы: складывается с настоящей линзой модели (линза видна и под ним, и когда лампа погашена).
// StandardMaterial3D в режиме unshaded не выводит emission — линзы получались чёрными.
render_mode unshaded, blend_add, cull_back, depth_draw_always, shadows_disabled, fog_disabled;
uniform vec3 tint : source_color = vec3(1.0);
uniform float power = 0.0;
void fragment() { float f = abs(dot(NORMAL, VIEW)); ALBEDO = tint * power * mix(0.45, 1.0, f); }
