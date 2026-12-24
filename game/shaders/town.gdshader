shader_type spatial;
render_mode cull_back, depth_draw_opaque, diffuse_burley, specular_schlick_ggx;
// Покрытия городка (TownGround): 0 — асфальт с трещинами, заплатами, масляными пятнами и пылью у кромок; 1 — тротуарная плитка; 2 — земля газона с дёрном;
// 3 — бетонный бортовой камень; 4 — брусчатка (pav_scl — размер снимка в метрах, pav_tone — тон, lum — яркость). Рисунок в осях мира — стыков между лентами дорог, узлами и площадками нет. Сырость, лужи, снег и лёд — те же, что на дорогах.
uniform int kind = 0;
uniform sampler2D tx_d : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D tx_n : hint_normal, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D tx_a : filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D snow_d : source_color, repeat_enable, filter_linear_mipmap_anisotropic;
uniform sampler2D noise_tex : repeat_enable, filter_linear_mipmap;
global uniform sampler2D dust_map : repeat_disable, filter_linear;
uniform float pav_scl = 2.4;
uniform vec3 pav_tone = vec3(1.0);
uniform float sun_k = 0.0;
uniform float green_k = 1.0;      // газон: 1 — живой, 0 — выгоревший осенью и зимой
#include "res://shaders/cloud_shadow.gdshaderinc"
varying vec3 wpos;
varying vec3 wnrm;
varying float cy;
varying float cinst;
#include "res://shaders/ground_water.gdshaderinc"
#include "res://shaders/dump_ground.gdshaderinc"
#include "res://shaders/land_fields.gdshaderinc"
#include "res://shaders/land_ground.gdshaderinc"
#include "res://shaders/snow_layer.gdshaderinc"

void vertex() {
	cy = VERTEX.y; cinst = fract(sin(dot(MODEL_MATRIX[3].xz, vec2(12.9898, 78.233))) * 43758.5453);
	wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz; wnrm = normalize((MODEL_MATRIX * vec4(NORMAL, 0.0)).xyz);
	if (kind != 3 && snow_state.x > 0.001) VERTEX.y += sw_depth(wpos.xz, 0.0, kind == 0 ? sw_map(wpos.xz).y * 0.6 : 0.0);
}
void smp(vec2 uv, vec2 ux, vec2 uy, float ang, out vec3 c, out vec2 g, out vec3 a) {
	float s = sin(ang), k = cos(ang); mat2 R = mat2(vec2(k, s), vec2(-s, k)); uv = R * uv; ux = R * ux; uy = R * uy;
	c = textureGrad(tx_d, uv, ux, uy).rgb; vec3 n = textureGrad(tx_n, uv, ux, uy).rgb * 2.0 - 1.0; a = textureGrad(tx_a, uv, ux, uy).rgb; g = transpose(R) * vec2(n.x, -n.y);
}
void fragment() {
	vec3 n = normalize(wnrm), dwx = dFdx(wpos), dwy = dFdy(wpos), c, a; vec2 p = wpos.xz, g; float pxm = max(length(dwx), length(dwy)), rgh = 0.9, spc = 0.35, por = 0.6, hol = 0.0, keep = 1.0;
	float n1 = lf_noise(p / 7.0 + 3.0), n2 = lf_noise(p / 1.9 + 11.0), n3 = lf_noise(p / 23.0 + 5.0);
	if (kind == 0) {
		n = normalize(mix(n, vec3(0.0, 1.0, 0.0), 0.75));
		vec3 c2, a2; vec2 g2; smp(p / 3.2, dwx.xz / 3.2, dwy.xz / 3.2, 0.0, c, g, a); smp(p / 4.1 + 0.37, dwx.xz / 4.1, dwy.xz / 4.1, 0.9, c2, g2, a2); float k = smoothstep(0.44, 0.56, n1 * 0.6 + n2 * 0.4); c = mix(c, c2, k); g = mix(g, g2, k); a = mix(a, a2, k);
		float l = dot(c, vec3(0.33)); c = mix(vec3(l), c, 0.5) * vec3(1.02, 1.0, 0.97) * 1.35 + 0.012; c *= mix(0.80, 1.18, n3) * mix(0.90, 1.08, n2);      // выгоревший асфальт пятнами
		vec2 q = p / vec2(8.0, 5.5), ci = floor(q), f = fract(q); vec2 h = lf_hash2(ci + 17.0), sz = 0.18 + 0.26 * lf_hash2(ci + 5.0);      // заплаты ямочного ремонта
		if (h.x > 0.84) { vec2 d = abs(f - 0.5) - sz * 0.5; float e = max(d.x * 8.0, d.y * 5.5) + (lf_noise(p * 3.0) - 0.5) * 0.05, in_k = 1.0 - smoothstep(-0.01, 0.01, e), seam = 1.0 - smoothstep(0.02, 0.05, abs(e)); c = mix(c, c * 0.62 + 0.004, in_k * 0.85); c = mix(c, vec3(0.012), seam * 0.8); g *= 1.0 - 0.4 * in_k; }
		float oil = smoothstep(0.70, 0.86, lf_noise(p / 1.3 + 41.0) * 0.6 + lf_noise(p / 0.4 + 9.0) * 0.4) * smoothstep(150.0, 146.0, p.x) * smoothstep(148.0, 150.0, p.y); c *= 1.0 - 0.6 * oil;
		float dst = clamp(smoothstep(152.0, 104.0, p.x) * 0.55 + smoothstep(0.42, 0.78, n1 * 0.55 + n3 * 0.45) * 0.42 + smoothstep(1.6, 0.0, abs(p.y - 135.9)) * 0.5 + smoothstep(1.4, 0.0, abs(p.y - 145.6)) * 0.25, 0.0, 0.8) * (0.55 + 0.45 * (1.0 - a.r)); dst *= 1.0 - 0.6 * ground_wet;
		c = mix(c, vec3(0.255, 0.222, 0.178), dst * 0.75); rgh = mix(clamp(a.g, 0.72, 0.95), 0.95, dst); por = 0.35; hol = smoothstep(0.62, 0.80, n1 * 0.7 + n2 * 0.3) * 0.75; g *= 0.9;
	} else if (kind == 1 || kind == 4) {
		smp(p / pav_scl, dwx.xz / pav_scl, dwy.xz / pav_scl, 0.0, c, g, a); c = mix(vec3(dot(c, vec3(0.33))), c, 0.75) * pav_tone; if (kind == 4) g *= 1.15; c *= mix(0.84, 1.10, n1) * mix(0.92, 1.06, n2); c = mix(c, vec3(0.27, 0.235, 0.19), smoothstep(0.5, 0.85, n3 * 0.5 + n2 * 0.5) * 0.35); rgh = clamp(a.g, 0.7, 0.95); por = 0.5; hol = smoothstep(0.72, 0.88, n1) * 0.4;
	} else if (kind == 2) {
		vec3 c2, a2; vec2 g2; smp(p / 1.7, dwx.xz / 1.7, dwy.xz / 1.7, 0.3, c, g, a); smp(p / 2.3 + 0.6, dwx.xz / 2.3, dwy.xz / 2.3, 1.7, c2, g2, a2); float k = smoothstep(0.42, 0.58, n2); c = mix(c, c2, k); g = mix(g, g2, k); a = mix(a, a2, k);
		float l = clamp(dot(c, vec3(0.33)) / 0.13, 0.25, 2.2); vec3 gr = mix(vec3(0.070, 0.105, 0.030), vec3(0.135, 0.145, 0.055), smoothstep(0.45, 0.8, n1 * 0.6 + n3 * 0.4)); c = mix(c, l * mix(vec3(0.200, 0.158, 0.092), gr, green_k), 0.72); rgh = 0.95; por = 1.0; spc = 0.2;
	} else {
		vec3 aw = abs(n); vec2 uv = aw.y > 0.6 ? p : vec2(aw.x > aw.z ? p.y : p.x, wpos.y), ux = aw.y > 0.6 ? dwx.xz : vec2(aw.x > aw.z ? dwx.z : dwx.x, dwx.y), uy = aw.y > 0.6 ? dwy.xz : vec2(aw.x > aw.z ? dwy.z : dwy.x, dwy.y);
		smp(uv / 1.4 + cinst * 7.0, ux / 1.4, uy / 1.4, 0.0, c, g, a); if (aw.y <= 0.6) g *= 0.35; c = mix(vec3(dot(c, vec3(0.33))), c, 0.6) * mix(1.15, 1.55, cinst); c = mix(c, vec3(0.20, 0.172, 0.135), (1.0 - smoothstep(0.02, 0.20, cy)) * 0.65 * (1.0 - aw.y)); rgh = 0.92; por = 0.7;
	}
	vec3 nd = normalize(n + (kind == 3 && abs(n.y) <= 0.6 ? vec3(g.x * abs(n.z), -g.y, g.x * abs(n.x)) : vec3(g.x, 0.0, g.y)) * 0.9);
	c = clamp(c, vec3(0.008), vec3(0.8)); float dfall = textureLod(dust_map, p / 2000.0 + 0.5, 0.0).r; c = mix(c, vec3(0.300, 0.262, 0.212), dfall * 0.55);
	float sn = 0.0, sdp = 0.0, up = smoothstep(0.55, 0.85, n.y);
	if (snow_state.x > 0.001) { sdp = sw_depth(p, 0.0, kind == 0 ? sw_map(p).y * 0.6 : 0.0); sn = smoothstep(0.0, 0.03, sdp * (1.0 + 0.5 * sw_wave(p * 1.7)) - 0.004) * up; }
	float nmk = 1.0;
	if (snow_state.y > 0.01) ice_look(p, (1.0 - sn) * up, pxm, c, rgh, spc, nd, n);
	if (sn > 0.003) snow_look(p, sdp, sn, pxm, sw_map(p).y * 0.4, 0.12 * sw_map(p).y, normalize((INV_VIEW_MATRIX * vec4(VIEW, 0.0)).xyz), texture(snow_d, p * 0.5).rgb, c, rgh, spc, nd, n, 0.0);
	{ float st = sw_stream(p, anim_time, length(VERTEX)) * up; c = mix(c, vec3(0.86, 0.88, 0.91), st); }
	vec3 nv = NORMAL, nd_v = normalize((VIEW_MATRIX * vec4(nd, 0.0)).xyz) - normalize((VIEW_MATRIX * vec4(n, 0.0)).xyz);
	ground_water(c, rgh, spc, nmk, nv, wpos + vec3(0.0, (kind == 0 ? 0.0 : 0.15) + (a.r - 0.6) * 0.01 + sn * 0.3, 0.0), por, hol * (1.0 - sn) * up, 0.0, 0.0, VIEW_MATRIX);
	c = clamp(c, vec3(0.012), vec3(0.85)); float ao = mix(1.0, a.r, 0.8);
	EMISSION = cloud_light(wpos) * lg_bounce(c, nd, ao, sun_k * (1.0 - sn)); ALBEDO = min(c * cloud_light(wpos), vec3(1.0)); ROUGHNESS = rgh; SPECULAR = spc; NORMAL = normalize(nv + nd_v * clamp(nmk, 0.0, 1.0)); AO = max(ao, 0.45); AO_LIGHT_AFFECT = 0.25;
}
