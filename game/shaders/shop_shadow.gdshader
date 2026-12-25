shader_type spatial;
render_mode blend_mix, unshaded, depth_draw_never, shadows_disabled;
// Мягкая тень под предметом
uniform vec2 size = vec2(0.6, 0.8);
varying vec3 lp;
void vertex() { lp = VERTEX; }
void fragment() {
	vec2 d = max(abs(lp.xz) - size * 0.5 + 0.03, vec2(0.0)); float k = length(d);
	ALBEDO = vec3(0.012, 0.011, 0.010); ALPHA = 0.72 * exp(-k * 13.0) * (1.0 - smoothstep(0.22, 0.34, k)) + 0.12 * (1.0 - smoothstep(0.0, 0.34, k));
}
