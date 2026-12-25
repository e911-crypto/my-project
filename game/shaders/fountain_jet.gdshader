shader_type spatial;
render_mode blend_mix, depth_draw_opaque, cull_back, diffuse_burley, specular_schlick_ggx, shadows_disabled;
// Струя: у насадка гладкая прозрачная, дальше дробится на капли. UV.y — путь по струе 0…1, UV2.x — номер струи.
uniform float speed = 3.2;
uniform float breakup = 0.55;      // доля пути, после которой струя рвётся
uniform float len = 1.6;
global uniform float anim_time;
varying float seed;
float h1(vec2 p) { p = fract(p * vec2(123.34, 456.21)); p += dot(p, p + 45.32); return fract(p.x * p.y); }
float vn(vec2 p) { vec2 i = floor(p), f = fract(p); f = f * f * (3.0 - 2.0 * f); return mix(mix(h1(i), h1(i + vec2(1, 0)), f.x), mix(h1(i + vec2(0, 1)), h1(i + vec2(1, 1)), f.x), f.y); }
void vertex() {
	seed = UV2.x; float s = UV.y * len * 26.0 - anim_time * speed * 26.0, k = smoothstep(0.05, 1.0, UV.y);
	float sw = vn(vec2(s, seed * 7.3)) - 0.42;
	VERTEX += NORMAL * sw * 0.016 * k;
	VERTEX += vec3(vn(vec2(s * 0.21, seed)) - 0.5, 0.0, vn(vec2(s * 0.23, seed + 40.0)) - 0.5) * 0.045 * k * k;
}
void fragment() {
	float s = UV.y * len * 26.0 - anim_time * speed * 26.0, k = smoothstep(breakup * 0.6, 1.0, UV.y);
	float gap = vn(vec2(s, seed * 7.3)) * 0.75 + vn(vec2(s * 2.3, UV.x * 5.0 + seed)) * 0.25;
	if (gap < k * 0.52) discard;
	float fr = pow(1.0 - clamp(dot(NORMAL, VIEW), 0.0, 1.0), 2.2);
	ALBEDO = vec3(0.80, 0.86, 0.88); ROUGHNESS = 0.06; SPECULAR = 0.6;
	ALPHA = clamp(mix(0.20, 0.78, fr) + k * 0.16, 0.0, 0.9);
}
