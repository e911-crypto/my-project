shader_type spatial;
// Обломки сорвавшихся сосулек под карнизом: ломаются при падении на 2–4 куска, лежат на снегу и асфальте, к концу дня истаивают.
// INSTANCE_CUSTOM — как у самой сосульки (icicle.gdshader), COLOR: x, y — какой кусок по длине (доли от корня), z — случайное. UV: x — вдоль куска, y — от оси к краю.
render_mode blend_mix, depth_draw_always, cull_disabled, skip_vertex_transform;
#include "res://shaders/rain_film.gdshaderinc"
#include "res://shaders/ice_look.gdshaderinc"
#include "res://shaders/snow_layer.gdshaderinc"
uniform float grow = 0.0; uniform float thaw = 0.0; uniform float wet = 0.0;
varying float R; varying vec2 at; varying flat float rnd;
void vertex() {
	float mx = INSTANCE_CUSTOM.x, r = INSTANCE_CUSTOM.z, fa = 0.8 + 13.0 * r * r, h = max(0.0, grow * INSTANCE_CUSTOM.w - INSTANCE_CUSTOM.y * 14.0), L = mx * (1.0 - exp(-h * 0.018 / max(mx, 0.02))) * 0.55, m = clamp((thaw - fa) / (5.0 + 6.0 * COLOR.z), 0.0, 1.0); rnd = COLOR.z;
	float a = mix(COLOR.x, COLOR.y, UV.x), ls = L * (COLOR.y - COLOR.x) * (1.0 - 0.45 * m); vec2 c = VERTEX.xz; R = (0.0205 * pow(max(L * (1.0 - a), 0.0), 0.74) + 0.0015) * (1.0 - m) * (0.82 + 0.36 * rf_n(c * 1.2 + vec2(a * 9.0, rnd * 37.0)));
	float jag = (rf_n(c * 2.6 + vec2(rnd * 91.0, UV.x * 7.0)) - 0.5) * 1.7 * R * (UV.x < 0.3 ? 1.0 : (UV.x > 0.7 ? -1.0 : 0.0)); vec3 w = (MODEL_MATRIX * vec4(c.x * R * UV.y, -(UV.x * ls) - jag * UV.y, c.y * R * UV.y, 1.0)).xyz;
	w.y += R * 0.75 + sw_depth(w.xz, 0.0, 0.0) * 0.98; at = vec2(c.x * R, a * L); if (thaw <= fa + 0.0005 || L < 0.09 || m >= 0.999) w = vec3(0.0, -5000.0, 0.0);
	VERTEX = (VIEW_MATRIX * vec4(w, 1.0)).xyz; NORMAL = normalize((VIEW_MATRIX * vec4(mat3(MODEL_MATRIX) * vec3(c.x, 0.0, c.y), 0.0)).xyz);
}
void fragment() {
	vec3 f = normalize(cross(dFdy(VERTEX), dFdx(VERTEX))); if (dot(f, VIEW) < 0.0) f = -f; vec3 n = normalize(mix(f, NORMAL, 0.45 * step(0.2, dot(f, NORMAL)))); if (dot(n, VIEW) < 0.03) n = normalize(n + VIEW * (0.04 - dot(n, VIEW)));
	float px = length(fwidth(VERTEX)), mush = 0.35 + 0.5 * rf_n(at * 60.0 + rnd * 50.0); vec3 al, em, io; vec2 ik; float rg; ice_body(n, VIEW, VERTEX, SCREEN_UV, PROJECTION_MATRIX, INV_PROJECTION_MATRIX, R, at, mush, rnd, px, wet, al, em, rg, io, ik); ice_out = io; ice_k = ik;
	NORMAL = n; ALBEDO = al; EMISSION = em; ROUGHNESS = rg; METALLIC = 0.0; SPECULAR = 0.34; ALPHA = clamp(R / max(px * 0.5, 1e-5), 0.0, 1.0);
}
