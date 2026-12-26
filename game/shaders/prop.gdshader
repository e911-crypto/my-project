shader_type spatial;
render_mode diffuse_burley, specular_schlick_ggx;
// Уличные предметы городка: базовый цвет или скан, пыль снизу и на полках, подтёки, намокание, снег сверху.
uniform vec3 col : source_color = vec3(0.6);
uniform float metal = 0.0;
uniform float rough = 0.55;
uniform sampler2D tx_d : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D tx_n : hint_normal, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D tx_a : filter_linear_mipmap_anisotropic, repeat_enable;
uniform int mode = 0;            // 0 — краска и металл без текстуры, 1 — трипланарно в мировых осях, 2 — по развёртке, 3 — окраска по развёртке с износом
uniform float scl = 1.0;
uniform float nk = 1.0;
uniform float grime = 0.5;
uniform float peel = 0.0;         // облезшая побелка: доля сошедшей краски, под ней under
uniform vec3 under : source_color = vec3(0.05);
uniform vec3 dust_c : source_color = vec3(0.55, 0.47, 0.37);
global uniform float ground_wet;
#include "res://shaders/cloud_shadow.gdshaderinc"
#include "res://shaders/snow_layer.gdshaderinc"
#include "res://shaders/rain_film.gdshaderinc"
global uniform float ground_freeze;
global uniform float anim_time;
varying vec3 wpos;
varying vec3 wn;
varying float base_y;
float ph(vec2 p) { p = fract(p * vec2(123.34, 456.21)); p += dot(p, p + 45.32); return fract(p.x * p.y); }
float pn(vec2 p) { vec2 i = floor(p), f = fract(p); f = f * f * (3.0 - 2.0 * f); return mix(mix(ph(i), ph(i + vec2(1, 0)), f.x), mix(ph(i + vec2(0, 1)), ph(i + vec2(1, 1)), f.x), f.y); }
float h3(vec3 p) { p = fract(p * 0.1031); p += dot(p, p.zyx + 31.32); return fract((p.x + p.y) * p.z); }
float p3(vec3 p) { vec3 i = floor(p), f = fract(p); f = f * f * (3.0 - 2.0 * f); return mix(mix(mix(h3(i), h3(i + vec3(1, 0, 0)), f.x), mix(h3(i + vec3(0, 1, 0)), h3(i + vec3(1, 1, 0)), f.x), f.y), mix(mix(h3(i + vec3(0, 0, 1)), h3(i + vec3(1, 0, 1)), f.x), mix(h3(i + vec3(0, 1, 1)), h3(i + vec3(1, 1, 1)), f.x), f.y), f.z); }
void vertex() { wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz; wn = normalize(mat3(MODEL_MATRIX) * NORMAL); base_y = VERTEX.y; }
void fragment() {
	vec3 n = normalize(wn) * (FRONT_FACING ? 1.0 : -1.0), c = col; float r = rough, m = metal, ao = 1.0; vec3 nw = n;
	if (mode == 1) {
		vec3 b = pow(abs(n), vec3(4.0)); b /= b.x + b.y + b.z; vec3 q = wpos / scl; vec3 a = vec3(0.0), d = vec3(0.0), t = vec3(0.0);
		if (b.x > 0.02) { d += texture(tx_d, q.zy).rgb * b.x; a += texture(tx_a, q.zy).rgb * b.x; vec3 k = texture(tx_n, q.zy).rgb * 2.0 - 1.0; t += vec3(0.0, -k.y, k.x) * b.x; }
		if (b.y > 0.02) { d += texture(tx_d, q.xz).rgb * b.y; a += texture(tx_a, q.xz).rgb * b.y; vec3 k = texture(tx_n, q.xz).rgb * 2.0 - 1.0; t += vec3(k.x, 0.0, -k.y) * b.y; }
		if (b.z > 0.02) { d += texture(tx_d, q.xy).rgb * b.z; a += texture(tx_a, q.xy).rgb * b.z; vec3 k = texture(tx_n, q.xy).rgb * 2.0 - 1.0; t += vec3(k.x, -k.y, 0.0) * b.z; }
		c = col * d; r = a.g; ao = a.r; nw = normalize(n + t * nk);
	} else if (mode >= 2) { vec2 u = UV * scl; vec3 a = texture(tx_a, u).rgb; c = col * texture(tx_d, u).rgb; r = clamp(a.g * rough, 0.05, 1.0); ao = a.r; m = mode == 2 ? a.b * metal : metal; NORMAL_MAP = texture(tx_n, u).rgb; NORMAL_MAP_DEPTH = nk; }
	if (peel > 0.0) {      // побелка кистью по резине: облетела чешуйками, на гранях и у земли сильнее; чёрное проступает и там, где мазок тонкий
		vec3 q = wpos + vec3(0.0, 0.0, base_y * 0.13); float a = p3(q * 7.0), b = p3(q * 26.0), d = p3(q * 95.0), low = exp(-max(base_y, 0.0) * 9.0);
		float t = a * 0.42 + b * 0.36 + d * 0.22 - 0.10 * low, k = smoothstep(peel - 0.018, peel + 0.022, t), thin = smoothstep(peel + 0.10, peel, t) * 0.35;
		c = mix(under * (0.8 + 0.5 * d), col * (0.90 + 0.14 * b) * (1.0 - thin), k); r = mix(0.86, r, k);
	}
	float h = base_y, u1 = pn(wpos.xz * 3.1 + wpos.y * 2.3), u2 = pn(vec2(wpos.x * 21.0 + wpos.z * 17.0, wpos.y * 1.7)), u3 = pn(wpos.xy * 9.0 + wpos.z * 7.0);
	float g = grime * (0.42 * exp(-max(h, 0.0) * 4.0) * (0.5 + 0.8 * u1) + smoothstep(0.6, 0.95, n.y) * (0.14 + 0.22 * u3) + (1.0 - abs(n.y)) * smoothstep(0.62, 0.95, u2) * 0.16 + 0.05 * u1);
	c = mix(c, dust_c * mix(0.8, 1.1, u3), clamp(g, 0.0, 0.8)); r = mix(r + (u3 - 0.5) * 0.10, 0.92, clamp(g * 1.4, 0.0, 1.0)); m *= 1.0 - clamp(g * 1.5, 0.0, 0.9);
	float w = ground_wet * 0.8; c *= mix(1.0, 0.68, w * (1.0 - m)); r = mix(r, 0.16, w * 0.7);
	float sn = smoothstep(0.004, 0.05, snow_state.x) * smoothstep(0.62, 0.86, n.y + (u3 - 0.5) * 0.15); c = mix(c, vec3(0.84, 0.86, 0.90), sn); r = mix(r, 0.8, sn); m *= 1.0 - sn;
	ALBEDO = c * cloud_light(wpos); ROUGHNESS = clamp(r, 0.07, 1.0); METALLIC = m; AO = ao; AO_LIGHT_AFFECT = 0.3;
	if (rain_mm > 0.02) { vec3 c2 = ALBEDO, n2 = mode == 1 ? nw : normalize((INV_VIEW_MATRIX * vec4(NORMAL, 0.0)).xyz); float r2 = r; rain_on(wpos, n, 0.35, clamp(rain_mm / 1.5, 0.0, 1.0) * (1.0 - ground_freeze), anim_time, length(fwidth(wpos)), c2, r2, n2); ALBEDO = c2; ROUGHNESS = clamp(r2, 0.07, 1.0); nw = n2; if (mode >= 2) NORMAL_MAP_DEPTH = 0.0; NORMAL = normalize((VIEW_MATRIX * vec4(n2, 0.0)).xyz); }
	else if (mode == 1) NORMAL = normalize((VIEW_MATRIX * vec4(nw, 0.0)).xyz);
}
