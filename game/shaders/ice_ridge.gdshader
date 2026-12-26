shader_type spatial;
// Наледь вдоль кромки: сплошной неровный валик, из которого растут сосульки. UV: x — толщина, м; y — когда начала расти. CUSTOM0 — смещение точки от оси валика.
render_mode blend_mix, depth_draw_always, cull_back, skip_vertex_transform;
#include "res://shaders/rain_film.gdshaderinc"
#include "res://shaders/ice_look.gdshaderinc"
uniform float grow = 0.0; uniform float thaw = 0.0; uniform float wet = 0.0;
varying vec3 wp; varying vec3 wn; varying flat float rnd; varying flat float th;
void vertex() {
	float h = max(0.0, grow - UV.y * 6.0), k = (1.0 - exp(-h * 0.08)) * clamp(1.0 - thaw / 9.0, 0.0, 1.0); rnd = 0.37; th = UV.x * k; vec3 w = (MODEL_MATRIX * vec4(VERTEX - CUSTOM0.xyz * (1.0 - k), 1.0)).xyz; wn = normalize(mat3(MODEL_MATRIX) * NORMAL);
	w += wn * th * 0.35 * (rf_n(vec2(w.x * 41.0 + w.y * 53.0, w.z * 41.0 - w.y * 37.0)) - 0.5); if (k < 0.03) w = vec3(0.0, -5000.0, 0.0); wp = w; VERTEX = (VIEW_MATRIX * vec4(w, 1.0)).xyz; NORMAL = normalize((VIEW_MATRIX * vec4(wn, 0.0)).xyz);
}
void fragment() {
	float px = length(fwidth(wp)), fd = 1.0 - smoothstep(0.002, 0.008, px); vec2 a = vec2(wp.x + wp.z, wp.y) * 34.0; float n0 = rf_n(a), nx = rf_n(a + vec2(0.2, 0.0)) - n0, ny = rf_n(a + vec2(0.0, 0.2)) - n0; vec3 nw = normalize(normalize(wn) + (vec3(0.7, 0.0, 0.7) * nx + vec3(0.0, 1.0, 0.0) * ny) * 1.1 * fd), n = normalize((VIEW_MATRIX * vec4(nw, 0.0)).xyz); if (dot(n, VIEW) < 0.02) n = normalize(n + VIEW * (0.03 - dot(n, VIEW)));
	vec3 al, em, io; vec2 ik; float rg; ice_body(n, VIEW, VERTEX, SCREEN_UV, PROJECTION_MATRIX, INV_PROJECTION_MATRIX, max(th, 0.004), vec2((wp.x + wp.z) * 0.7, wp.y), 0.45 + 0.5 * n0, rnd, px, wet, al, em, rg, io, ik); ice_out = io; ice_k = ik;
	NORMAL = n; ALBEDO = al; EMISSION = em; ROUGHNESS = rg; METALLIC = 0.0; SPECULAR = 0.34;
}
