shader_type spatial;
render_mode blend_premul_alpha, cull_back, depth_draw_never, shadows_disabled, diffuse_burley, specular_schlick_ggx;
// Витринное стекло: сквозь него видно всё, сверху — отражения помещения, слабые разводы и отпечатки
uniform sampler2D t_g : filter_linear_mipmap_anisotropic, repeat_enable, hint_default_black;
uniform vec3 dirt = vec3(0.55, 0.57, 0.58);
uniform float wear = 1.0;
varying vec3 lp;
void vertex() { lp = VERTEX; }
void fragment() {
	float nv = clamp(dot(NORMAL, VIEW), 0.0, 1.0); float fr = 0.04 + 0.96 * pow(1.0 - nv, 5.0);
	vec3 g = texture(t_g, lp.xy * 1.35 + 0.21).rgb; float hand = 1.0 - smoothstep(1.25, 1.65, lp.y);
	float s = (g.r * 0.055 * (0.3 + 0.7 * hand) + g.g * 0.02) * wear;
	ALBEDO = dirt * s; ALPHA = clamp(0.035 + fr * 0.75 + s, 0.0, 1.0); ROUGHNESS = 0.045 + g.r * 0.16 * wear; METALLIC = 0.0; SPECULAR = 0.55;
}
