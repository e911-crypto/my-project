shader_type spatial;
render_mode blend_mix, depth_draw_always, cull_back, diffuse_burley, specular_schlick_ggx, shadows_disabled;
// Вода в чаше фонтана: рябь кругами от падающих струй, пена в местах падения, дно сквозь воду с преломлением.
uniform float ring_r = 1.5;        // радиус, где падают струи, м
uniform float ring_n = 16.0;       // число струй по кругу
uniform float curtain_r = 1.35;    // радиус, где падает вода с верхней чаши
uniform float edge_r = 3.0;
uniform float power = 1.0;         // сила волнения
uniform sampler2D scr : hint_screen_texture, repeat_disable, filter_linear;
uniform sampler2D dep : hint_depth_texture, repeat_disable, filter_nearest;
global uniform float anim_time;
varying vec3 lp;
float h1(vec2 p) { p = fract(p * vec2(123.34, 456.21)); p += dot(p, p + 45.32); return fract(p.x * p.y); }
float vn(vec2 p) { vec2 i = floor(p), f = fract(p); f = f * f * (3.0 - 2.0 * f); return mix(mix(h1(i), h1(i + vec2(1, 0)), f.x), mix(h1(i + vec2(0, 1)), h1(i + vec2(1, 1)), f.x), f.y); }
float wave(vec2 p) {
	float r = length(p), t = anim_time, s = 0.0;
	float k = TAU / ring_n, a = atan(p.y, p.x), c = (floor(a / k) + 0.5) * k;
	for (int i = -1; i <= 1; i++) {
		float b = c + float(i) * k;
		vec2 q = vec2(cos(b), sin(b)) * ring_r;
		float d = length(p - q);
		s += sin(d * 46.0 - t * 15.0 + b * 7.0) * exp(-d * 3.2) * 0.55;
	}
	s += sin((r - curtain_r) * 38.0 * sign(r - curtain_r) - t * 13.0 + vn(p * 5.0) * 4.0) * exp(-abs(r - curtain_r) * 2.4) * 0.6;
	s += (vn(p * 7.0 + t * 0.9) - 0.5) * 0.9 + (vn(p * 17.0 - t * 1.7) - 0.5) * 0.45;
	return s * power;
}
void vertex() { lp = VERTEX; }
void fragment() {
	vec2 p = lp.xz; float e = 0.006, w0 = wave(p);
	vec2 g = vec2(wave(p + vec2(e, 0.0)) - w0, wave(p + vec2(0.0, e)) - w0) / e * 0.0052;
	vec3 n = normalize(vec3(-g.x, 1.0, -g.y));
	NORMAL = normalize((VIEW_MATRIX * MODEL_MATRIX * vec4(n, 0.0)).xyz);
	float r = length(p), k = TAU / ring_n, a = atan(p.y, p.x), c = (floor(a / k) + 0.5) * k, foam = 0.0;
	vec2 q = vec2(cos(c), sin(c)) * ring_r;
	float bub = vn(p * 60.0 + vec2(anim_time * 2.3, -anim_time * 1.9)) * 0.6 + vn(p * 23.0 - anim_time) * 0.4;
	foam += smoothstep(0.17, 0.03, length(p - q)) * smoothstep(0.30, 0.62, bub) * step(0.5, ring_n);
	foam += smoothstep(0.16, 0.0, abs(r - curtain_r)) * smoothstep(0.38, 0.70, bub) * 0.8;
	foam += smoothstep(0.035, 0.0, edge_r - r) * smoothstep(0.45, 0.75, bub) * 0.35;
	foam = clamp(foam, 0.0, 0.92) * min(power, 1.0);
	vec2 uv = SCREEN_UV + NORMAL.xy * 0.030 * clamp(1.0 / max(-VERTEX.z, 0.6), 0.0, 1.0);
	float z = textureLod(dep, uv, 0.0).r; vec4 v = INV_PROJECTION_MATRIX * vec4(uv * 2.0 - 1.0, z, 1.0); float th = VERTEX.z - v.z / v.w;
	if (th < 0.0) { uv = SCREEN_UV; z = textureLod(dep, uv, 0.0).r; v = INV_PROJECTION_MATRIX * vec4(uv * 2.0 - 1.0, z, 1.0); th = max(VERTEX.z - v.z / v.w, 0.0); }
	vec3 bg = textureLod(scr, uv, 0.0).rgb * exp(-th * vec3(1.15, 0.42, 0.36));
	float fr = pow(1.0 - clamp(dot(NORMAL, VIEW), 0.0, 1.0), 5.0) * 0.98 + 0.02;
	ALBEDO = mix(vec3(0.012, 0.030, 0.034), vec3(0.86, 0.89, 0.90), foam);
	EMISSION = bg * (1.0 - fr) * (1.0 - foam);
	ROUGHNESS = mix(0.035, 0.7, foam); METALLIC = 0.0; SPECULAR = 0.5;
}
