shader_type spatial;
// Позёмка: пыльные или снежные струи над самым грунтом. Слои сетки по рельефу; струи вытянуты по ветру, извиваются и бегут с порывом.
render_mode blend_mix, depth_draw_never, cull_disabled, shadows_disabled, unshaded, fog_disabled, skip_vertex_transform;
#include "res://shaders/rain_film.gdshaderinc"
global uniform float anim_time;
uniform float k = 0.0; uniform vec3 dust = vec3(0.5, 0.4, 0.29); uniform vec2 wdir = vec2(1.0, 0.0);
uniform sampler2D dep : hint_depth_texture, repeat_disable, filter_nearest;
varying vec3 w; varying float hh; varying float lay;
void vertex() { w = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz; hh = INSTANCE_CUSTOM.x; lay = INSTANCE_CUSTOM.y; VERTEX = (VIEW_MATRIX * vec4(w, 1.0)).xyz; }
void fragment() {
	vec2 p = w.xz - wind_run.xy * (0.55 + 0.45 * lay); float a = dot(p, wdir), c = dot(p, vec2(-wdir.y, wdir.x));      // вдоль и поперёк ветра
	c += 1.6 * (rf_n(vec2(a * 0.055, c * 0.10)) - 0.5) + 0.5 * (rf_n(vec2(a * 0.21, c * 0.35) + 7.0) - 0.5);      // извиваются
	float s = rf_n(vec2(a * 0.045, c * 0.62)) * 0.55 + rf_n(vec2(a * 0.13, c * 1.7) + 3.0) * 0.30 + rf_n(vec2(a * 0.5, c * 5.0) + 11.0) * 0.15, g = rf_n(p * 0.035 + 40.0);      // струи и пятна порывов
	float th = mix(0.66, 0.40, k) + 0.16 * lay - 0.12 * (g - 0.5), d = smoothstep(th, th + 0.24, s) * mix(1.0, 0.30, lay) * (0.35 + 0.65 * k);
	vec4 q = INV_PROJECTION_MATRIX * vec4(SCREEN_UV * 2.0 - 1.0, textureLod(dep, SCREEN_UV, 0.0).r, 1.0); float gapz = -q.z / q.w + VERTEX.z; d *= smoothstep(0.0, 0.10 + 0.5 * hh, gapz) * smoothstep(0.25, 1.4, -VERTEX.z);
	vec2 e = abs(NODE_POSITION_WORLD.xz - w.xz) / 95.0; d *= 1.0 - smoothstep(0.65, 1.0, max(e.x, e.y));
	vec3 V = normalize(w - CAMERA_POSITION_WORLD); float graz = clamp(0.25 / max(abs(V.y), 0.06), 0.3, 1.8);
	ALBEDO = dust; ALPHA = clamp(d * 0.20 * graz, 0.0, 0.75);
}
