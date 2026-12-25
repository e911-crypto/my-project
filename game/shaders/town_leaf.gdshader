shader_type spatial;
#ifdef PSHADOW
// тень травинок: та же трава, спроецированная на землю вдоль солнца (сами травинки себя не затеняют)
render_mode blend_mul, depth_draw_never, cull_disabled, ambient_light_disabled, fog_disabled, specular_disabled;
stencil_mode read, write, compare_not_equal, 1;
#else
render_mode cull_disabled, diffuse_burley, specular_schlick_ggx;
#endif
// Листва, газонная трава и цветы городка (TownGround, CampDecor): MultiMesh, INSTANCE_CUSTOM — случайные числа экземпляра. Сезон: листья распускаются с конца апреля,
// желтеют с сентября и к ноябрю опадают; трава зимой под снегом; ветер качает ветви и треплет листья.
#ifdef PSHADOW
uniform vec3 sun_dir = vec3(0.35, 0.45, -0.3);
#endif
uniform int kind = 0;      // 0 — лист, 1 — газон, 2 — цветок
uniform float leaf_k = 1.0;
uniform float leaf_y = 0.0;
uniform float green_k = 1.0;
uniform vec2 ring = vec2(-1.0, 1e5);      // газон: ближний и дальний радиус слоя
global uniform float anim_time;
#include "res://shaders/cloud_shadow.gdshaderinc"
#include "res://shaders/snow_layer.gdshaderinc"
global uniform float ground_wet;
varying vec3 col;
varying vec3 wpos;
varying float tr;
void vertex() {
	vec4 r = INSTANCE_CUSTOM; vec3 o = MODEL_MATRIX[3].xyz; float s = 1.0, d = distance(o, MAIN_CAM_INV_VIEW_MATRIX[3].xyz);
	if (kind == 1) { s = smoothstep(ring.x - 5.0, ring.x + 2.0, d + r.x * 4.0) * (1.0 - smoothstep(ring.y - 10.0, ring.y, d + r.x * 4.0)); s *= 1.0 - smoothstep(0.03, 0.09, snow_state.x); VERTEX.y *= mix(0.55, 1.0, green_k); }
	else { s = smoothstep(r.x - 0.04, r.x + 0.04, leaf_k); if (kind == 2) s *= step(0.7, leaf_k) * (1.0 - smoothstep(0.3, 0.6, leaf_y)); }
	float ws = length(wind_vec.xz); vec2 wd = ws > 0.1 ? wind_vec.xz / ws : vec2(1.0, 0.0); float ph = anim_time * 2.3 + dot(o.xz, vec2(0.55, 0.43)) + r.y * 1.5, gu = wd_gust(o.xz), fl = wind_run.z + r.z * 40.0 + dot(VERTEX, vec3(37.0, 23.0, 51.0));
	vec3 v = VERTEX * s; vec3 sw = vec3(wd.x, -0.15, wd.y) * min(ws, 16.0) * (0.15 + 0.95 * gu + 0.18 * sin(ph));
	vec3 off = kind == 1 ? sw * 0.0022 * VERTEX.y / 0.07 : sw * 0.0035 + vec3(sin(fl), cos(fl * 1.3), sin(fl * 0.8)) * min(ws, 12.0) * 0.0009;
	if (s < 0.02) VERTEX = vec3(0.0); else VERTEX = v + inverse(mat3(MODEL_MATRIX)) * off;
	vec3 nw = normalize(mat3(MODEL_MATRIX) * NORMAL); if (kind != 2) NORMAL = normalize(inverse(mat3(MODEL_MATRIX)) * normalize(nw + vec3(0.0, kind == 1 ? 1.6 : 0.55, 0.0)));
	wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	if (kind == 0) { vec3 g = mix(vec3(0.050, 0.105, 0.020), vec3(0.115, 0.175, 0.040), r.y), y = mix(vec3(0.42, 0.27, 0.035), vec3(0.38, 0.13, 0.02), r.z * r.z); col = mix(g, y, smoothstep(r.w * 0.6, r.w * 0.6 + 0.35, leaf_y)) * (0.85 + 0.3 * COLOR.r); tr = 0.55; }
	else if (kind == 1) { float dry = clamp(1.0 - green_k + (r.w > 0.86 ? 0.5 : 0.0) + smoothstep(0.55, 0.85, sw_h(o.xz * 0.13)) * 0.35, 0.0, 1.0); col = mix(mix(vec3(0.070, 0.118, 0.034), vec3(0.150, 0.195, 0.068), r.y), vec3(0.300, 0.250, 0.110), dry) * mix(0.70, 1.15, smoothstep(0.0, 1.0, clamp(VERTEX.y / 0.085, 0.0, 1.0))); tr = 0.45; }      // корни темнее, но не чёрные: травинки сами себя затеняют
	else { col = COLOR.rgb; tr = 0.3; }
#ifdef PSHADOW
	float floor_y = o.y + 0.004, h = max(wpos.y - floor_y, 0.0); vec3 pw = wpos; pw.xz -= sun_dir.xz / max(sun_dir.y, 0.25) * h; pw.y = floor_y + 0.0015;
	VERTEX = (inverse(MODEL_MATRIX) * vec4(pw, 1.0)).xyz; if (s < 0.02 || sun_dir.y < 0.02 || snow_state.x > 0.02) VERTEX = vec3(0.0);
#endif
}
#ifdef PSHADOW
#include "res://shaders/particle_shadow_common.gdshaderinc"
#else
void fragment() {
	vec3 c = col * cloud_light(wpos); ALBEDO = c; BACKLIGHT = c * tr * 1.6; ROUGHNESS = mix(0.58, 0.28, ground_wet * 0.8); SPECULAR = kind == 1 ? 0.18 : 0.35; if (!FRONT_FACING) NORMAL = -NORMAL;
}
#endif
