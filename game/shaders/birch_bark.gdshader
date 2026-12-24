shader_type spatial;
render_mode cull_back, diffuse_burley, specular_schlick_ggx;
// Кора берёзы: белая с розоватыми пятнами, поперечные тёмные чечевички, чёрные трещины у комля и под ветвями
global uniform float ground_wet;
varying vec3 wp;
varying vec3 wn;
float hs(vec2 p) { vec3 q = fract(vec3(p.xyx) * vec3(0.1031, 0.1030, 0.0973)); q += dot(q, q.yzx + 33.33); return fract((q.x + q.y) * q.z); }
float ns(vec2 p) { vec2 i = floor(p), f = p - i; f = f * f * (3.0 - 2.0 * f); return mix(mix(hs(i), hs(i + vec2(1.0, 0.0)), f.x), mix(hs(i + vec2(0.0, 1.0)), hs(i + 1.0), f.x), f.y); }
void vertex() { wp = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz; wn = normalize(mat3(MODEL_MATRIX) * NORMAL); }
void fragment() {
	float a = atan(wn.z, wn.x) * 1.4, y = wp.y; vec2 id = floor(wp.xz * 0.5); float sd = hs(id) * 50.0;
	float len = ns(vec2(a * 2.2 + sd, y * 9.0)), dash = smoothstep(0.62, 0.70, ns(vec2(a * 3.0 + sd, y * 62.0)) * 0.6 + len * 0.45), big = smoothstep(0.70, 0.78, ns(vec2(a * 1.4 + sd, y * 3.2)) * 0.75 + ns(vec2(a * 5.0, y * 14.0 + sd)) * 0.3);
	float base = 1.0 - smoothstep(0.35, 1.5, y + (ns(vec2(a * 3.0 + sd, y * 4.0)) - 0.5) * 1.2), crk = smoothstep(0.35, 0.6, ns(vec2(a * 7.0 + sd, y * 7.0)));
	vec3 c = mix(vec3(0.62, 0.59, 0.54), vec3(0.74, 0.72, 0.68), ns(vec2(a * 1.5, y * 2.0 + sd))); c = mix(c, vec3(0.55, 0.43, 0.35), 0.35 * smoothstep(0.55, 0.8, ns(vec2(a + sd, y * 5.0))));
	c = mix(c, vec3(0.085, 0.075, 0.066), max(dash * 0.85, big * 0.9)); c = mix(c, vec3(0.075, 0.066, 0.058), base * (0.45 + 0.5 * crk));
	ALBEDO = c * mix(1.0, 0.7, ground_wet); ROUGHNESS = mix(0.82, 0.5, ground_wet); SPECULAR = 0.3;
}
