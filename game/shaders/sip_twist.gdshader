shader_type spatial;
render_mode diffuse_burley, specular_schlick_ggx;
// Скрученный самонесущий провод вблизи: один шаг скрутки повторён вдоль пролёта; качается так же, как дальний провод (wire.gdshader).
// INSTANCE_CUSTOM: доли пролёта в начале и конце шага, стрела провиса м, доля провиса у опоры (там провод неподвижен)
#include "res://shaders/wind_global.gdshaderinc"
global uniform float anim_time;
global uniform float ground_wet;
uniform float lay = 0.45;
varying vec3 lp;
void vertex() {
	float t = mix(INSTANCE_CUSTOM.x, INSTANCE_CUSTOM.y, VERTEX.z / lay), w0 = 4.0 * t * (1.0 - t), sag = INSTANCE_CUSTOM.z; float k = max(w0 - INSTANCE_CUSTOM.w, 0.0) / (1.0 - INSTANCE_CUSTOM.w); lp = VERTEX;
	vec3 w = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz; float ws = min(length(wind_vec.xz), 25.0); vec2 d = ws > 0.1 ? wind_vec.xz / ws : vec2(1.0, 0.0);
	float g = wd_gust(w.xz), ld = ws * ws / 100.0; float a = k * sag * clamp(ld * (0.25 + 0.55 * g), 0.0, 0.9) + k * sag * 0.05 * min(ws / 5.0, 1.5) * sin(anim_time * 1.9 + w.x * 0.03 + w.z * 0.05);
	w.xz += d * a; w.y += a * a * 0.25 / max(sag, 0.05); VERTEX = (inverse(MODEL_MATRIX) * vec4(w, 1.0)).xyz;
}
void fragment() { vec3 n = normalize((INV_VIEW_MATRIX * vec4(NORMAL, 0.0)).xyz); float up = smoothstep(0.1, 0.9, n.y); ALBEDO = mix(vec3(0.016, 0.016, 0.017), vec3(0.075, 0.065, 0.052), up * 0.45 * (1.0 - ground_wet)); ROUGHNESS = mix(mix(0.42, 0.75, up * 0.6), 0.16, ground_wet * 0.8); SPECULAR = 0.45; }
