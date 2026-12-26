shader_type spatial;
render_mode blend_mix, depth_draw_never, cull_disabled, diffuse_burley, specular_schlick_ggx;
// Провод: в VERTEX — ось, в NORMAL — направление от оси, UV.x — радиус м, UV.y — доля провиса (0 у опоры, 1 в середине), COLOR — цвет жилы или изоляции.
// Тоньше точки экрана провод не рвётся на пунктир: он рисуется шириной в точку, но прозрачнее — как на снимке. Скрученный СИП ближе 38 м рисует sip_twist.gdshader, трубка там исчезает
#include "res://shaders/wind_global.gdshaderinc"
global uniform float anim_time;
varying float cov;
varying vec3 tint;
void vertex() {
	vec3 w = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz, r = normalize(NORMAL); float ws = min(length(wind_vec.xz), 25.0); vec2 d = ws > 0.1 ? wind_vec.xz / ws : vec2(1.0, 0.0);
	float g = wd_gust(w.xz), ld = ws * ws / 100.0; float a = UV.y * COLOR.a * clamp(ld * (0.25 + 0.55 * g), 0.0, 0.9) + UV.y * COLOR.a * 0.05 * min(ws / 5.0, 1.5) * sin(anim_time * 1.9 + w.x * 0.03 + w.z * 0.05);      // COLOR.a — стрела провиса, м
	w.xz += d * a; w.y += a * a * 0.25 / max(COLOR.a, 0.05);
	float dist = length(CAMERA_POSITION_WORLD - w), px = 2.0 * dist / (abs(PROJECTION_MATRIX[1][1]) * VIEWPORT_SIZE.y), rr = max(UV.x, px * 0.95); cov = clamp(UV.x / rr, 0.0, 1.0) * (UV.x > 0.008 ? smoothstep(36.0, 40.0, dist) : 1.0); tint = COLOR.rgb;
	VERTEX = (inverse(MODEL_MATRIX) * vec4(w + r * rr, 1.0)).xyz;
}
void fragment() { if (cov < 0.004) discard; ALBEDO = tint; ALPHA = cov; ROUGHNESS = 0.45; SPECULAR = 0.4; }
