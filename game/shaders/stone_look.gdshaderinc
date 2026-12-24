#ifndef STONE_LOOK_INC
#define STONE_LOOK_INC
// Вид обломка породы — общий для камней на своих местах (rock_stone) и россыпи вокруг камеры (stone_scatter)
uniform sampler2D rk_d : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D rk_n : hint_normal, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D rk_a : filter_linear_mipmap_anisotropic, repeat_enable;
uniform vec3 dust = vec3(0.25, 0.228, 0.195);
uniform vec3 soil = vec3(0.185, 0.163, 0.137);
global uniform float ground_snow;
#include "res://shaders/snow_layer.gdshaderinc"
uniform float sun_k = 0.0;      // доля солнца: свет, отражённый от земли, на теневых гранях (GroundMaps.air)
#include "res://shaders/soil_field.gdshaderinc"
#include "res://shaders/cloud_shadow.gdshaderinc"
varying vec3 wp;
varying vec3 wn;
varying float rel;

void fragment() {
	vec3 n = normalize(wn); vec3 bw = pow(abs(n), vec3(5.0)); bw /= bw.x + bw.y + bw.z;
	vec3 p = wp / 1.3;
	vec3 c = texture(rk_d, p.zy).rgb * bw.x + texture(rk_d, p.xz).rgb * bw.y + texture(rk_d, p.xy).rgb * bw.z;
	vec3 a = texture(rk_a, p.zy).rgb * bw.x + texture(rk_a, p.xz).rgb * bw.y + texture(rk_a, p.xy).rgb * bw.z;
	vec2 nx = texture(rk_n, p.zy).rg * 2.0 - 1.0, ny = texture(rk_n, p.xz).rg * 2.0 - 1.0, nz = texture(rk_n, p.xy).rg * 2.0 - 1.0;
	vec3 g = vec3(0.0, nx.y, -nx.x) * bw.x + vec3(-ny.x, 0.0, ny.y) * bw.y + vec3(-nz.x, nz.y, 0.0) * bw.z;      // уклон рельефа по осям мира
	n = normalize(n - (g - n * dot(g, n)) * 0.9);
	c *= COLOR.rgb;
	vec3 nl = normalize(n + vec3(0.0, 0.42, 0.0));                                       // свет, отражённый грунтом: теневая сторона мелких камней не чёрная
	float kd = smoothstep(0.45, 1.0, n.y + (0.5 - a.b) * 0.5) * 0.6 + 0.16;                 // пыль осела на верхних гранях и во впадинах
	c = mix(c, dust * (0.8 + 0.4 * a.b), kd);
	float bs = smoothstep(0.24, 0.02, rel + (a.b - 0.5) * 0.12);
	c = mix(c, soil, bs * 0.75);
	float wet = clamp(ground_wet, 0.0, 1.0); c *= mix(1.0, 0.55, wet);
	float sn = smoothstep(0.4, 0.75, n.y + (a.b - 0.5) * 0.4) * smoothstep(0.02, 0.10, snow_state.x); c = mix(c, vec3(0.80, 0.82, 0.86), sn); float ic = snow_state.y * (1.0 - sn) * smoothstep(-0.2, 0.5, n.y); c *= mix(1.0, 0.7, ic);
	ALBEDO = min(c * cloud_light(wp), vec3(1.0)); ROUGHNESS = mix(clamp(0.8 + 0.25 * a.g, 0.85, 1.0), 0.45, wet * (1.0 - sn)); ROUGHNESS = mix(ROUGHNESS, 0.12, ic); SPECULAR = 0.35;
	AO = mix(0.7, 1.0, smoothstep(0.0, 0.25, rel)) * mix(1.0, a.r, 0.5); AO_LIGHT_AFFECT = 0.1;
	EMISSION = cloud_light(wp) * c * vec3(0.27, 0.235, 0.195) * (0.12 + 0.88 * clamp(1.0 - n.y, 0.0, 1.0)) * mix(0.6, 1.0, a.r) * sun_k;
	NORMAL = normalize((VIEW_MATRIX * vec4(nl, 0.0)).xyz);
}
#endif
