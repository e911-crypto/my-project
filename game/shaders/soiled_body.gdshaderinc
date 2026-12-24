#include "res://shaders/soil.gdshaderinc"
uniform vec4 albedo : source_color = vec4(1.0);
uniform sampler2D albedo_tex : source_color, hint_default_white, filter_linear_mipmap_anisotropic;
uniform float rough = 0.6; uniform float metal = 0.0; uniform float spec = 0.5; uniform float wheel = 0.0;
uniform vec3 emit : source_color = vec3(0.0);
#ifdef GLASS
uniform sampler2D scr : hint_screen_texture, repeat_disable, filter_linear_mipmap;
global uniform float anim_time;
global uniform float ground_rain;
vec2 gd_h(vec2 p) { vec3 q = fract(vec3(p.xyx) * vec3(0.1031, 0.1030, 0.0973)); q += dot(q, q.yzx + 33.33); return fract((q.xx + q.yz) * q.zy); }
// капли: xy — наклон поверхности капли, z — есть капля. u — место на стекле, м (вверх — y)
vec3 gd_drops(vec2 u, float t, float k) {
	vec3 o = vec3(0.0);
	for (int l = 0; l < 2; l++) {                                                      // сидячие капли 2–5 мм: набухают и срываются
		float s = l == 0 ? 0.013 : 0.007; vec2 g = u / s + float(l) * 7.7, i = floor(g), h = gd_h(i + 3.0), f = g - i - 0.25 - 0.5 * h; float ph = fract(t * 0.05 * (0.5 + h.y) + h.x * 9.0), r = (0.12 + 0.24 * h.y) * smoothstep(0.0, 0.25, ph) * smoothstep(1.0, 0.92, ph), d = length(f * vec2(1.0, 0.85));
		if (h.x < k * 0.75 && d < r) o = vec3(f / r, 1.0);
	}
	vec2 c = vec2(u.x / 0.034, u.y / 0.34); float n = floor(c.x); vec2 h = gd_h(vec2(n, 5.0)); c.y += h.x * 7.0 + t * (0.18 + 0.35 * h.y); float m = floor(c.y); vec2 h2 = gd_h(vec2(n, m) + 11.0);      // струйки: головка бежит вниз, за ней след
	float y = fract(c.y), x = fract(c.x) - 0.5 - (h2.x - 0.5) * 0.5 - sin(u.y * 60.0 + h.x * 20.0) * 0.05, hd = 0.12; vec2 q = vec2(x * 0.034, (y - hd) * 0.34) / 0.0052;
	if (h2.y < k * 0.6) { if (length(q) < 1.0) o = vec3(q, 1.0); else if (y > hd && abs(x) < 0.055 * (1.0 - y)) o = vec3(x / 0.055 * 0.7, 0.0, 0.8); }
	return o;
}
#endif
varying vec3 mp; varying vec3 mn; varying flat vec3 dnw;
void vertex() { mp = VERTEX + part_org; mn = NORMAL; dnw = transpose(mat3(MODEL_MATRIX)) * vec3(0.0, -1.0, 0.0); }
void fragment() {
	vec3 a = albedo.rgb * texture(albedo_tex, UV).rgb; float r = rough; float me = metal; float s = spec; float c; float m; float g;
	vec3 n = normalize(mn) * (FRONT_FACING ? 1.0 : -1.0);
	if (wheel > 0.5) soil_wheel(mp, 0.0, 0.0, c, m, g); else soil_hull(mp, n, c, m, g);
	soil_mix(c, m, g, a, r, me, s);
	if (wheel > 0.5) { vec3 wg; float ww; soil_water(mp, dnw, 0.0, 0.0, c, m, a, r, me, s, wg, ww); NORMAL = normalize(NORMAL - (VIEW_MATRIX * MODEL_MATRIX * vec4(wg, 0.0)).xyz); }
	else soil_rain(mp, n, c, m, a, r, s);
#ifdef COAT
	CLEARCOAT = 0.5 * (1.0 - c) * (1.0 - c) * (1.0 - m); CLEARCOAT_ROUGHNESS = 0.22;
#endif
#ifdef GLASS
	float al = mix(albedo.a, 0.92, clamp(c * 0.75 + m, 0.0, 1.0)), fr = 0.04 + 0.96 * pow(1.0 - clamp(abs(dot(NORMAL, VIEW)), 0.0, 1.0), 5.0); vec3 em = emit * (1.0 - 0.8 * c); r = mix(0.03, 0.55, clamp(c * 1.2 + m, 0.0, 1.0)); s = 0.5;
	al = 1.0 - (1.0 - al) * (1.0 - fr); a *= al;
	if (ground_rain > 0.01 && emit.r + emit.g < 0.01) {
		vec2 u = abs(n.z) > abs(n.x) ? vec2(mp.x, mp.y) : vec2(mp.z, mp.y); vec3 dr = gd_drops(u, anim_time, clamp(0.35 + ground_rain, 0.0, 1.0)) * (1.0 - smoothstep(4.0, 14.0, length(VERTEX)));
		if (dr.z > 0.01) { vec2 of = dr.xy * vec2(-0.045, 0.045) * (0.6 + 0.4 * length(dr.xy)); vec3 b = textureLod(scr, clamp(SCREEN_UV + of * vec2(1.0, VIEWPORT_SIZE.x / VIEWPORT_SIZE.y), vec2(0.002), vec2(0.998)), 0.5).rgb; em += b * mix(1.0, 0.55, smoothstep(0.55, 1.0, length(dr.xy))) * dr.z; a *= 1.0 - dr.z; al = mix(al, 1.0, dr.z); }
	}
	ALPHA = al; ALBEDO = a; ROUGHNESS = r; METALLIC = me; SPECULAR = s; EMISSION = em;
#else
	ALBEDO = a; ROUGHNESS = r; METALLIC = me; SPECULAR = s; EMISSION = emit * (1.0 - 0.8 * c);
#endif
}
