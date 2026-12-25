shader_type spatial;
// Рыхлые валики вдоль дорог: грейдерный валик по обочине и предохранительный вал. Те же фотосканы и функция, что у отвала и обочины (dump_ground):
// подошва вала не отличается от грунта рядом. COLOR — порода (шкала цвета зон рельефа), альфа — доля камня.
render_mode diffuse_burley, specular_schlick_ggx;
uniform sampler2D noise_tex : repeat_enable, filter_linear_mipmap;
#include "res://shaders/snow_layer.gdshaderinc"
uniform float sun_k = 0.0;      // доля солнца (GroundMaps.air)
#include "res://shaders/cloud_shadow.gdshaderinc"
varying vec3 wpos;
varying vec3 wnrm;
#include "res://shaders/ground_water.gdshaderinc"
#include "res://shaders/dump_ground.gdshaderinc"

void vertex() { wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz; wnrm = normalize((MODEL_MATRIX * vec4(NORMAL, 0.0)).xyz); }

void fragment() {
	vec3 n = normalize(wnrm), alb, nd; float rough, ao, hgt; float dist = length(VERTEX);
	dump_ground(wpos, dFdx(wpos), dFdy(wpos), n, normalize((INV_VIEW_MATRIX * vec4(VIEW, 0.0)).xyz), dist, COLOR.a, 0.0, COLOR.rgb, noise_tex, alb, nd, rough, ao, hgt);
	alb = max(alb, vec3(0.125, 0.112, 0.095)); EMISSION = cloud_light(wpos) * alb * vec3(0.27, 0.235, 0.195) * (0.12 + 0.88 * clamp(1.0 - nd.y, 0.0, 1.0)) * mix(0.6, 1.0, ao) * sun_k + cloud_light(wpos) * alb * vec3(0.200, 0.232, 0.290) * (0.55 + 0.45 * nd.y) * mix(0.45, 1.0, ao) * sun_k;      // отражённый свет — как у рельефа (lg_bounce)
	float sn = smoothstep(0.35, 0.75, n.y + (hgt - 0.5) * 0.4) * smoothstep(0.01, 0.10, snow_state.x); alb = mix(alb, vec3(0.70, 0.71, 0.73), sn);
	float spc = 0.3, nmk = 1.0; vec3 nv = normalize((VIEW_MATRIX * vec4(nd, 0.0)).xyz);
	ground_water(alb, rough, spc, nmk, nv, wpos, 0.75, 0.0, 1.0 - n.y, 0.1, VIEW_MATRIX);
	alb *= 0.68;      // тон — как у грунта рядом (terrain.gdshader)
	ALBEDO = min(alb * cloud_light(wpos), vec3(1.0)); ROUGHNESS = rough; SPECULAR = spc; NORMAL = nv; AO = max(ao, 0.5); AO_LIGHT_AFFECT = 0.25;
}
