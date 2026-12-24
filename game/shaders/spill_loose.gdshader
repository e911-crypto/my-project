shader_type spatial;
// Просыпавшаяся порода — рыхлый слой (SpillWorld). Тот же фотоскан взорванной породы и та же функция, что у отвала, дорог и валиков (dump_ground).
// UV.x — толщина слоя, м; UV.y — 1 на полотне дороги (не проседает вместе с колеёй SoilField); COLOR.r — уплотнение 0…1.
// Край — без прозрачности: тонкий слой это отдельные куски, поэтому точка видна, если покрытие 1 − exp(−t / 12 мм) выше порога из рельефа
// фотоскана (выступающие куски остаются последними) и шума 3 / 10 / 40 см. Вдали, где шум мельче пикселя, остаётся порог по толщине.
render_mode diffuse_burley, specular_schlick_ggx;
uniform sampler2D noise_tex : repeat_enable, filter_linear_mipmap;
uniform vec3 rub_zone = vec3(0.41, 0.395, 0.37);      // свежий скол вскрыши, ещё не запылён: темнее и серее полотна (шкала цвета зон рельефа)
global uniform float ground_snow;
#include "res://shaders/cloud_shadow.gdshaderinc"
varying vec3 wpos;
varying vec3 wnrm;
#include "res://shaders/ground_water.gdshaderinc"
#include "res://shaders/dump_ground.gdshaderinc"

float sl_h(vec2 p) { p = fract(p * vec2(123.34, 456.21)); p += dot(p, p + 45.32); return fract(p.x * p.y); }
float sl_n(vec2 p) { vec2 i = floor(p), f = fract(p); f = f * f * (3.0 - 2.0 * f); return mix(mix(sl_h(i), sl_h(i + vec2(1.0, 0.0)), f.x), mix(sl_h(i + vec2(0.0, 1.0)), sl_h(i + vec2(1.0, 1.0)), f.x), f.y); }

void vertex() {
	wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz; wnrm = normalize((MODEL_MATRIX * vec4(NORMAL, 0.0)).xyz);
	if (UV.y < 0.5) { float d = sf_height(wpos.xz); wpos.y += d; VERTEX.y += d; }
}

void fragment() {
	vec3 dwx = dFdx(wpos), dwy = dFdy(wpos), n = normalize(wnrm), alb, nd; float rough, ao, hgt, dist = length(VERTEX), t = UV.x, pk = COLOR.r;
	float px = sqrt(max(length(cross(dwx, dwy)), 1e-12)); vec2 q = mod(wpos.xz, 256.0);
	float cov = 1.0 - exp(-t / 0.012); if (cov < 0.05) discard;
	dump_ground(wpos, dwx, dwy, n, normalize((INV_VIEW_MATRIX * vec4(VIEW, 0.0)).xyz), dist, 0.92 - 0.35 * pk, pk * 0.55, rub_zone, noise_tex, alb, nd, rough, ao, hgt);
	float th = (1.0 - hgt) * 0.36 + mix(sl_n(q * 28.0), 0.5, smoothstep(0.012, 0.035, px)) * 0.22 + mix(sl_n(q * 10.0), 0.5, smoothstep(0.03, 0.10, px)) * 0.24 + sl_n(q * 2.5) * 0.18;
	float cut = 0.05 + 0.92 * th; if (cov < cut) discard;
	float ed = smoothstep(0.0, 0.16, cov - cut); alb *= mix(0.66, 1.0, ed); ao *= mix(0.75, 1.0, ed);      // у края кусок стоит на полотне: тень в щели
	float sn = smoothstep(0.35, 0.75, n.y + (hgt - 0.5) * 0.4) * smoothstep(0.05, 0.6, ground_snow); alb = mix(alb, vec3(0.78, 0.81, 0.86), sn);
	float spc = 0.3, nmk = 1.0; vec3 nv = normalize((VIEW_MATRIX * vec4(nd, 0.0)).xyz);
	ground_water(alb, rough, spc, nmk, nv, wpos, 0.75, 0.0, 1.0 - n.y, 0.1, VIEW_MATRIX);
	ALBEDO = min(alb * cloud_light(wpos), vec3(1.0)); ROUGHNESS = rough; SPECULAR = spc; NORMAL = nv; AO = ao; AO_LIGHT_AFFECT = 0.25;
}
