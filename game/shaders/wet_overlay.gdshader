shader_type spatial;
render_mode blend_premul_alpha, depth_draw_never, cull_back, diffuse_lambert, specular_schlick_ggx, shadows_disabled;
// Дождевая плёнка поверх предметов с обычными материалами: темнит, блестит, по бокам бегут потёки, на полках лежат капли
global uniform float ground_wet;
global uniform float ground_freeze;
global uniform float anim_time;

#include "res://shaders/wind_global.gdshaderinc"

#include "res://shaders/rain_film.gdshaderinc"
varying vec3 wpos; varying vec3 wn;
void vertex() { wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz; wn = normalize(mat3(MODEL_MATRIX) * NORMAL); }
void fragment() {
	float w = max(ground_wet * 0.7, clamp(rain_mm, 0.0, 1.0)) * (1.0 - ground_freeze) * step(0.0, ground_wet - 0.3); if (w < 0.02) discard;
	vec3 n = normalize(wn), c = vec3(1.0), nw = n; float r = 0.5; rain_on(wpos, n, 0.45, w, anim_time, length(fwidth(wpos)), c, r, nw);
	ALBEDO = vec3(0.0); ALPHA = clamp(1.0 - c.g, 0.0, 0.6); ROUGHNESS = r; SPECULAR = 0.35 * w; METALLIC = 0.0; NORMAL = normalize((VIEW_MATRIX * vec4(nw, 0.0)).xyz);
}
