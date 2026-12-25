shader_type spatial;
render_mode cull_disabled, blend_mix, depth_draw_never, diffuse_burley, specular_schlick_ggx;
// Мятый целлофан: почти прозрачный, видны заломы и блики
#include "res://shaders/litter_common.gdshaderinc"
void fragment() {
	vec3 n = FRONT_FACING ? NORMAL : -NORMAL; float f = pow(1.0 - clamp(dot(n, VIEW), 0.0, 1.0), 2.5), cr = ln2(UV * 60.0) * 0.5 + ln2(UV * 23.0) * 0.5; ALBEDO = mix(vec3(0.62, 0.64, 0.65), vec3(0.42, 0.37, 0.30), 0.35 * ln2(UV * 5.0 + ic.x * 9.0)) * cloud_light(wpos); ROUGHNESS = mix(0.10, 0.28, cr); SPECULAR = 0.62; NORMAL = n; ALPHA = clamp(0.16 + 0.55 * f + 0.14 * smoothstep(0.55, 0.8, cr), 0.0, 0.85);
}
