shader_type spatial;
// Шапка снега на машине: сетка из SnowCapBake поднимается на толщину слоя; UV.x — доля толщины (у края 0), UV.y — на сколько толстый слой выше листа: рёбра и ступеньки под ним прячутся, м. Толщина — та же, что у machine_snow.
render_mode cull_disabled, diffuse_burley;
global uniform float anim_time;
#include "res://shaders/rain_film.gdshaderinc"
instance uniform float snow_on : instance_index(13) = 0.0;
instance uniform vec4 snow_hot : instance_index(14) = vec4(0.0);
varying vec3 q; varying float th; varying float ru;
void vertex() {
	q = mat3(MODEL_MATRIX) * VERTEX; float n = rf_n(q.xz * 1.1 + 3.0) * 0.6 + rf_n(q.xz * 3.7) * 0.4, hot = 1.0; if (snow_hot.w > 0.01) hot = smoothstep(0.75, 1.35, length(VERTEX - snow_hot.xyz) / snow_hot.w + (n - 0.5) * 0.5);
	th = UV.x * snow_on * hot * (0.80 + 0.40 * n); vec3 up = transpose(mat3(MODEL_MATRIX)) * vec3(0.0, 1.0, 0.0); VERTEX += up * (snow_on < 0.012 ? -0.05 : th + 0.0015 + UV.y * smoothstep(0.02, 0.20, snow_on) * smoothstep(0.0, 0.25, UV.x));
	// у кромки толстый слой свисает подушкой: снег сползает по скату и подворачивается; чем толще, тем дальше
	ru = UV.x; float rim = 1.0 - smoothstep(0.90, 1.0, UV.x), l = length(NORMAL.xz); if (l > 0.02 && snow_on > 0.05) { vec2 o = NORMAL.xz / l; float hang = rim * sqrt(max(UV.x, 0.0)) * smoothstep(0.05, 0.30, snow_on) * snow_on * (0.18 + 0.42 * rf_n(q.xz * 0.9 + 11.0)) * hot; VERTEX.xz += o * hang; VERTEX -= up * hang * 0.35; }
	vec3 nr = normalize(vec3(NORMAL.x * mix(1.0, clamp(snow_on / 0.15, 0.4, 2.6), rim), NORMAL.y, NORMAL.z * mix(1.0, clamp(snow_on / 0.15, 0.4, 2.6), rim))); NORMAL = normalize(mix(up, nr, clamp(snow_on * 6.0, 0.35, 1.0)));
}
void fragment() {
	if (th < 0.004 + 0.010 * rf_n(q.xz * 37.0)) discard;      // у самого края — рваная кромка
	float px = length(fwidth(q)), fn = 1.0 - smoothstep(0.003, 0.02, px); vec2 u = q.xz + q.y * vec2(0.83, 0.61); float a = rf_n(u * 9.0), c = rf_n(u * 41.0 + 3.0), e = rf_n(u * 160.0);
	vec2 g = (vec2(rf_n((u + vec2(0.03, 0.0)) * 9.0), rf_n((u + vec2(0.0, 0.03)) * 9.0)) - a) * 0.30 + ((vec2(rf_n((u + vec2(0.006, 0.0)) * 41.0 + 3.0), rf_n((u + vec2(0.0, 0.006)) * 41.0 + 3.0)) - c) * 0.35 + (vec2(rf_n((u + vec2(0.0016, 0.0)) * 160.0), rf_n((u + vec2(0.0, 0.0016)) * 160.0)) - e) * 0.40) * fn;
	float w0 = rf_n(u * 2.3 + 7.0), sd = 1.0 - clamp((INV_VIEW_MATRIX * vec4(NORMAL, 0.0)).y, 0.0, 1.0); g += (vec2(rf_n((u + vec2(0.10, 0.0)) * 2.3 + 7.0), rf_n((u + vec2(0.0, 0.10)) * 2.3 + 7.0)) - w0) * 0.55;      // мягкие бугры
	NORMAL = normalize(NORMAL * (FRONT_FACING ? 1.0 : -1.0) + (VIEW_MATRIX * vec4(-g.x, 0.0, -g.y, 0.0)).xyz);
	float lay = smoothstep(0.52, 0.70, rf_n(vec2(ru * 9.0 + w0 * 0.8, dot(u, vec2(0.6, 0.8)) * 0.7))) * smoothstep(0.35, 0.80, sd);      // на срезе видны слои разных снегопадов
	ALBEDO = mix(vec3(0.70, 0.72, 0.755), vec3(0.79, 0.80, 0.825), a * 0.6 + w0 * 0.4) * (0.93 + 0.11 * c * fn) * (1.0 - 0.13 * lay); ROUGHNESS = 0.88; SPECULAR = 0.25; BACKLIGHT = vec3(0.10, 0.12, 0.15);
}
