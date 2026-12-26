shader_type spatial;
render_mode diffuse_burley, specular_schlick_ggx, cull_back;
// Кузов автомобиля: эмаль под гладким лаком — чёткое отражение неба и соседей, солнечный блик, лёгкая шагрень; пыль понизу, дождь и снег сверху.
uniform vec3 paint : source_color = vec3(0.8);
uniform sampler2D tx_d : source_color, filter_linear_mipmap_anisotropic, repeat_enable, hint_default_white;
uniform sampler2D tx_m : filter_linear_mipmap_anisotropic, repeat_enable, hint_default_white;
uniform float grey = 0.0;          // доля обесцвечивания текстуры кузова: серебристая краска, снимок которой запёк синее небо
uniform float use_tex = 0.0;       // 1 — окраска и маска блеска из текстур модели
uniform float use_mr = 0.0;
uniform float flake = 0.0;         // металлик
uniform float grime = 0.15;
global uniform float ground_wet;
#include "res://shaders/cloud_shadow.gdshaderinc"
#include "res://shaders/snow_layer.gdshaderinc"
#include "res://shaders/rain_film.gdshaderinc"
#include "res://shaders/dents.gdshaderinc"
varying vec3 dlp; varying vec3 dln;
global uniform float ground_freeze;
global uniform float anim_time;
#include "res://shaders/ray_trace.gdshaderinc"
varying vec3 wpos;
varying vec3 opos;
varying vec3 wn;
float vh(vec3 p) { p = fract(p * vec3(0.1031, 0.1030, 0.0973)); p += dot(p, p.yxz + 33.33); return fract((p.x + p.y) * p.z); }
float vn(vec3 p) { vec3 i = floor(p), f = fract(p); f = f * f * (3.0 - 2.0 * f); return mix(mix(mix(vh(i), vh(i + vec3(1, 0, 0)), f.x), mix(vh(i + vec3(0, 1, 0)), vh(i + vec3(1, 1, 0)), f.x), f.y), mix(mix(vh(i + vec3(0, 0, 1)), vh(i + vec3(1, 0, 1)), f.x), mix(vh(i + vec3(0, 1, 1)), vh(i + vec3(1, 1, 1)), f.x), f.y), f.z); }
void vertex() { dlp = VERTEX; dln = NORMAL; if (dent_row > 0.5) { float sc_; VERTEX += dn_off(VERTEX, int(dent_row + 0.5), sc_); } wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz; wn = normalize(mat3(MODEL_MATRIX) * NORMAL); opos = wpos - MODEL_MATRIX[3].xyz; }
void fragment() {
	vec3 n = normalize(wn), c = paint; float r = 0.045, gl = 1.0, px = length(fwidth(wpos)), hurt = 0.0; if (dent_row > 0.5) n = normalize(mat3(MODEL_MATRIX) * dn_normal(dlp, normalize(dln), int(dent_row + 0.5), hurt));
	if (use_tex > 0.5) { c = texture(tx_d, UV).rgb; c = mix(c, vec3(dot(c, vec3(0.30, 0.55, 0.15))), grey); if (use_mr > 0.5) { float q = texture(tx_m, UV).g; gl = 1.0 - smoothstep(0.55, 0.95, q); r = mix(0.60, 0.05, gl); } }
	float nv = clamp(dot(NORMAL, VIEW), 0.0, 1.0); c *= mix(1.0, mix(0.55, 1.12, nv), flake);                                        // металлик темнеет к краю
	c += flake * c * (vn(opos * 900.0) - 0.45) * 0.9 * (1.0 - smoothstep(0.0006, 0.0030, px));                                         // крошка видна вблизи
	if (hurt > 0.0) { float hk = smoothstep(0.25, 0.55, hurt); c = mix(c, vec3(0.34, 0.33, 0.32), hk); r = mix(r, 0.42, smoothstep(0.05, 0.4, hurt)); }
	float h = opos.y, big = vn(opos * 3.1) * 0.6 + vn(opos * 11.0) * 0.4, fin = vn(opos * 47.0) * 0.5 + vn(opos * 160.0) * 0.5, d = grime * (0.95 * (1.0 - smoothstep(0.12, 0.85, h)) * (0.62 + 0.22 * big + 0.30 * fin) + 0.14 * smoothstep(0.6, 1.0, n.y) * (0.5 + 0.5 * fin)) * (1.0 - 0.6 * ground_wet); d = clamp(d, 0.0, 0.7);
	c = mix(c, vec3(0.33, 0.285, 0.225), d); r = mix(r, 0.34, smoothstep(0.02, 0.60, d));
	float sn = smoothstep(0.004, 0.03, snow_state.x) * smoothstep(0.45, 0.80, n.y + (big - 0.5) * 0.3); c = mix(c, vec3(0.84, 0.86, 0.90), sn); r = mix(r, 0.85, sn);
	vec3 op = vec3(vn(opos * 160.0) - 0.5, vn(opos * 160.0 + 7.0) - 0.5, vn(opos * 160.0 + 19.0) - 0.5) * 0.010 * (1.0 - smoothstep(0.001, 0.006, px));      // шагрень
	vec3 nw = normalize(n + op); rain_on(wpos, n, 0.0, clamp(max(ground_wet * 0.5, rain_mm / 1.5), 0.0, 1.0) * (1.0 - ground_freeze) * (1.0 - sn), anim_time, px, c, r, nw); NORMAL = normalize((VIEW_MATRIX * vec4(nw, 0.0)).xyz); ALBEDO = c * cloud_light(wpos); ROUGHNESS = r; SPECULAR = mix(0.62, 0.40, 1.0 - gl) * (1.0 - 0.6 * sn); METALLIC = 0.62 * flake * (1.0 - d) * (1.0 - sn); if (flake > 0.05) { CLEARCOAT = 1.0 - d; CLEARCOAT_ROUGHNESS = 0.03; ROUGHNESS = max(ROUGHNESS, mix(ROUGHNESS, 0.36, flake)); ALBEDO *= 1.0 + 0.35 * flake; }
	if (length(VERTEX) < 60.0) { float op_k = rt_open(wpos, normalize(wn), fract(52.9829189 * fract(dot(floor(FRAGCOORD.xy), vec2(0.06711056, 0.00583715))))); AO = min(op_k, 1.0); AO_LIGHT_AFFECT = 0.0; ALBEDO *= mix(1.0, AO, METALLIC); }      // рассеянный свет: с учётом соседних машин и тени на асфальте
	if (length(VERTEX) < 180.0 && r < 0.35) { vec3 v = normalize(wpos - CAMERA_POSITION_WORLD); if (dot(nw, v) > -0.02) nw = normalize(nw - v * (dot(nw, v) + 0.02)); float q = length(VERTEX); int spp = q < 45.0 ? 5 : 2; vec4 rf = vec4(0.0); vec3 t1 = normalize(cross(nw, abs(nw.y) < 0.9 ? vec3(0.0, 1.0, 0.0) : vec3(1.0, 0.0, 0.0))), t2 = cross(nw, t1); float ph = vh(vec3(floor(FRAGCOORD.xy), 3.0)) * 6.2832, cone = 0.012 + 0.10 * r;
		for (int i = 0; i < spp; i++) { float a = ph + float(i) * 2.39996, w = cone * sqrt((float(i) + 0.5) / float(spp)); vec4 s1 = rt_reflect(wpos, nw, reflect(v, normalize(nw + (t1 * cos(a) + t2 * sin(a)) * w))); rf += vec4(s1.rgb * s1.a, s1.a); } rf.rgb /= max(rf.a, 1e-3); rf.a /= float(spp); float f0 = 0.16 * SPECULAR * SPECULAR, k = rf.a * (1.0 - smoothstep(0.18, 0.55, r)) * (1.0 - d); EMISSION = rf.rgb * k * (f0 + (1.0 - f0) * pow(1.0 - clamp(-dot(nw, v), 0.0, 1.0), 5.0)); SPECULAR *= 1.0 - k; if (flake > 0.05) CLEARCOAT *= 1.0 - k; }      // луч заменяет отражение из карты неба целиком, иначе низ кузова освещён дважды
}
