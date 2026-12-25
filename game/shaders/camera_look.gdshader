shader_type canvas_item;
// Объектив и матрица камеры: лёгкая дисторсия цвета к краям, виньетирование, резкость объектива, засветка бликами, зерно. Без «фильтров»: числа — как у полнокадрового фотоаппарата при ISO 200–6400.
uniform sampler2D scr : hint_screen_texture, repeat_disable, filter_linear_mipmap;
uniform float k = 1.0;            // 0 — выключено
uniform float iso = 0.0;          // 0 — день, 1 — ночь
uniform float seed = 0.0;
#include "res://shaders/sun_glare.gdshaderinc"
float h1(vec2 p) { vec3 q = fract(vec3(p.xyx) * 0.1031); q += dot(q, q.yzx + 33.33); return fract((q.x + q.y) * q.z); }
float g1(vec2 p) { return h1(p) + h1(p + 17.3) + h1(p + 41.9) - 1.5; }
void fragment() {
	vec2 px = SCREEN_PIXEL_SIZE, c = SCREEN_UV - 0.5; float ar = px.y / px.x, r2 = dot(c * vec2(ar, 1.0), c * vec2(ar, 1.0)) / (0.25 * (ar * ar + 1.0));      // 1 — угол кадра
	vec2 ca = c * r2 * 0.00042 * k; vec3 o = vec3(texture(scr, SCREEN_UV + ca).r, texture(scr, SCREEN_UV).g, texture(scr, SCREEN_UV - ca).b);
	vec3 b = (texture(scr, SCREEN_UV + vec2(px.x, 0.0)).rgb + texture(scr, SCREEN_UV - vec2(px.x, 0.0)).rgb + texture(scr, SCREEN_UV + vec2(0.0, px.y)).rgb + texture(scr, SCREEN_UV - vec2(0.0, px.y)).rgb) * 0.25;
	o += clamp((o - b) * 0.22, -0.035, 0.035) * k;                              // резкость после объектива — без ореолов
	float ev = 1.0 / pow(1.0 + 0.11 * r2, 2.0); vec3 lin = pow(max(o, vec3(0.0)), vec3(2.2)) * mix(1.0, ev * 1.03, k);
	if (sun_on > 0.002) lin = 1.0 - (1.0 - min(lin, vec3(1.0))) * exp(-sun_glare(scr, SCREEN_UV, ar, FRAGCOORD.xy) * k);      // Солнце в объективе
	float s = 1.0 / px.y / 2160.0; vec2 gp = floor(SCREEN_UV / px / max(1.0, 1.4 * s)); float l = dot(o, vec3(0.3, 0.55, 0.15)), a = mix(0.010, 0.030, iso) * (0.45 + 0.9 * sqrt(max(l, 0.0)) * (1.0 - l * 0.55));
	vec3 n = vec3(g1(gp + seed)) * 0.8 + vec3(g1(gp + 71.0 + seed), g1(gp + 137.0 + seed), g1(gp + 211.0 + seed)) * 0.35;      // яркостный шум сильнее цветного
	COLOR = vec4(pow(lin, vec3(1.0 / 2.2)) + n * a * k, 1.0);
}
