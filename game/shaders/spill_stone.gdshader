shader_type spatial;
// Камень, выпавший из кузова (SpillWorld): тот же скол скалы и тон, что у груза в кузове (RockMat.stone — rock030, координаты камня: рисунок не
// «плывёт», когда камень катится). Лежащий: пыль на верхних гранях, у основания — грунт и тень (как rock_stone у обломков отвала).
// INSTANCE_CUSTOM: x — высота начала координат над грунтом в долях поперечника; y — 1 на мягком грунте (оседает с колеёй SoilField); z — 1 лежит, 0 движется.
render_mode diffuse_burley, specular_schlick_ggx;
uniform sampler2D rk_d : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D rk_n : hint_normal, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D rk_a : filter_linear_mipmap_anisotropic, repeat_enable;
uniform vec3 tone = vec3(1.04, 0.97, 0.89);
uniform vec3 dust = vec3(0.25, 0.228, 0.195);
uniform vec3 soil = vec3(0.185, 0.163, 0.137);
global uniform float ground_wet;
global uniform float ground_snow;
#include "res://shaders/soil_field.gdshaderinc"
#include "res://shaders/cloud_shadow.gdshaderinc"
varying vec3 wp;
varying vec3 op;
varying vec3 on;
varying vec3 ax;
varying vec3 ay;
varying vec3 az;
varying float rel;

void vertex() {
	mat3 M = mat3(MODEL_MATRIX); float sz = max(length(M[0]), 1e-5); wp = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz; op = VERTEX; on = NORMAL;
	ax = normalize(M[0]); ay = normalize(M[1]); az = normalize(M[2]); rel = mix(1.0, (wp.y - MODEL_MATRIX[3].y) / sz + INSTANCE_CUSTOM.x, INSTANCE_CUSTOM.z);
	if (INSTANCE_CUSTOM.y * INSTANCE_CUSTOM.z > 0.5) { float dy = sf_height(MODEL_MATRIX[3].xz); wp.y += dy; VERTEX += inverse(M) * vec3(0.0, dy, 0.0); }
}

void fragment() {
	vec3 m = normalize(on), bw = pow(abs(m), vec3(4.0)); bw /= bw.x + bw.y + bw.z; vec3 p = op / 1.6 + 0.37;
	vec3 c = texture(rk_d, p.zy).rgb * bw.x + texture(rk_d, p.xz).rgb * bw.y + texture(rk_d, p.xy).rgb * bw.z;
	vec3 a = texture(rk_a, p.zy).rgb * bw.x + texture(rk_a, p.xz).rgb * bw.y + texture(rk_a, p.xy).rgb * bw.z;
	vec2 nx = texture(rk_n, p.zy).rg * 2.0 - 1.0, ny = texture(rk_n, p.xz).rg * 2.0 - 1.0, nz = texture(rk_n, p.xy).rg * 2.0 - 1.0;
	vec3 g = vec3(0.0, nx.y, -nx.x) * bw.x + vec3(-ny.x, 0.0, ny.y) * bw.y + vec3(-nz.x, nz.y, 0.0) * bw.z;
	m = normalize(m - (g - m * dot(g, m)) * 1.1); vec3 n = normalize(normalize(ax) * m.x + normalize(ay) * m.y + normalize(az) * m.z);
	c *= tone * COLOR.rgb * mix(0.62, 1.12, smoothstep(0.15, 0.75, a.b));                  // впадины скола темнее, выступы светлее
	float kd = smoothstep(0.45, 1.0, n.y + (0.5 - a.b) * 0.5) * 0.45 + 0.08; c = mix(c, dust * (0.8 + 0.4 * a.b), kd);
	float bs = smoothstep(0.26, 0.02, rel + (a.b - 0.5) * 0.12); c = mix(c, soil, bs * 0.75);
	float wet = clamp(ground_wet, 0.0, 1.0); c *= mix(1.0, 0.55, wet);
	float sn = smoothstep(0.4, 0.75, n.y + (a.b - 0.5) * 0.4) * smoothstep(0.1, 0.5, ground_snow); c = mix(c, vec3(0.8, 0.83, 0.88), sn);
	ALBEDO = min(c * cloud_light(wp), vec3(1.0)); ROUGHNESS = mix(clamp(0.8 + 0.25 * a.g, 0.85, 1.0), 0.45, wet * (1.0 - sn)); SPECULAR = 0.35;
	AO = mix(0.6, 1.0, smoothstep(0.0, 0.28, rel)) * mix(1.0, a.r, 0.5); AO_LIGHT_AFFECT = 0.15;
	NORMAL = normalize((VIEW_MATRIX * vec4(normalize(n + vec3(0.0, 0.25, 0.0)), 0.0)).xyz);
}
