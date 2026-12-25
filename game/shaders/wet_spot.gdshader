shader_type spatial;
// Мокрое пятно под сливной трубкой: вода растекается по порам покрытия, край рваный, по краю — светлый налёт солей и зелень; в середине круги от капель
render_mode blend_mix, depth_draw_never, cull_back, shadows_disabled;
#include "res://shaders/rain_film.gdshaderinc"
global uniform float anim_time;
uniform float on = 1.0;        // сколько воды сейчас: сохнет, когда блок не работает
varying vec3 w;
void vertex() { w = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz; }
void fragment() {
	vec2 q = UV * 2.0 - 1.0; float n = rf_n(w.xz * 7.0) * 0.5 + rf_n(w.xz * 23.0) * 0.3 + rf_n(w.xz * 61.0) * 0.2; float r = length(q * vec2(1.0, 0.82) - vec2(0.0, 0.10)) + (n - 0.5) * 0.62;
	float wet = (1.0 - smoothstep(0.34 + 0.18 * on, 0.62 + 0.16 * on, r)) * on, rim = smoothstep(0.45, 0.66, r) * (1.0 - smoothstep(0.70, 0.95, r)), pool = (1.0 - smoothstep(0.10, 0.30, r)) * on; vec2 rg = rf_rings(q * 0.35, anim_time, 0.35) * pool;
	vec3 alga = mix(vec3(0.10, 0.12, 0.055), vec3(0.42, 0.40, 0.36), step(0.55, rf_n(w.xz * 9.0 + 5.0)));
	ALBEDO = mix(alga, vec3(0.030, 0.028, 0.025), clamp(wet * 1.4, 0.0, 1.0)); ALPHA = max(wet * mix(0.50, 0.62, pool), rim * 0.26 * smoothstep(0.35, 0.7, n)); ROUGHNESS = mix(0.85, mix(0.32, 0.07, pool), wet); SPECULAR = 0.5;
	NORMAL = normalize((VIEW_MATRIX * vec4(normalize(vec3(rg.x, 1.0, rg.y)), 0.0)).xyz);
}
