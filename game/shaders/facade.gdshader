shader_type spatial;
render_mode diffuse_burley, specular_schlick_ggx, cull_back;
// Стены и кровли зданий: сэндвич-панель и профлист. Рёбра, замки панелей, лёгкие волны металла, пыль у цоколя, подтёки, выгорание, дождь и снег.
uniform vec3 col : source_color = vec3(0.6);
uniform float rough = 0.45;
uniform float metal = 0.0;
uniform int kind = 0;              // 0 — панель с микроребром, 1 — кровельный профлист, 2 — гладкая краска
uniform float pitch = 0.05;        // шаг ребра, м
uniform float amp = 0.0012;        // высота ребра, м
uniform float wide = 1.0;          // ширина листа, м
uniform float base_y = 0.0;        // уровень земли
uniform float use_vc = 0.0;
uniform float geo = 0.0;           // 1 — гребни сделаны геометрией: рельеф рисунком не нужен
uniform float age = 0.6;
global uniform float ground_wet;
#include "res://shaders/cloud_shadow.gdshaderinc"
#include "res://shaders/snow_layer.gdshaderinc"
#include "res://shaders/rain_film.gdshaderinc"
global uniform float ground_freeze;
global uniform float anim_time;
varying vec3 wpos;
varying vec3 wn;
varying vec3 pn;      // нормаль листа целиком (для листа с гребнями геометрией), длина 0 — не задана
float fh(vec2 p) { p = fract(p * vec2(123.34, 456.21)); p += dot(p, p + 45.32); return fract(p.x * p.y); }
float fn2(vec2 p) { vec2 i = floor(p), f = fract(p); f = f * f * (3.0 - 2.0 * f); return mix(mix(fh(i), fh(i + vec2(1, 0)), f.x), mix(fh(i + vec2(0, 1)), fh(i + vec2(1, 1)), f.x), f.y); }
void vertex() { wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz; wn = normalize(mat3(MODEL_MATRIX) * NORMAL); pn = geo > 0.5 && UV2.y > 0.5 ? mat3(MODEL_MATRIX) * vec3(UV, UV2.x) : vec3(0.0); }
void fragment() {
	vec3 n = normalize(wn), c = col;
	if (dot(pn, pn) > 0.25) {      // гребень мельче шести точек кадра — свет считается по листу целиком, иначе по стене идёт рябь дугами (кадр 180)
		vec3 pp = normalize(pn), pt = abs(pp.y) > 0.985 ? vec3(1.0, 0.0, 0.0) : normalize(cross(vec3(0.0, 1.0, 0.0), pp));
		n = normalize(mix(n, pp, smoothstep(pitch * 0.07, pitch * 0.17, max(fwidth(dot(wpos, pt)), 1e-5))));
	}
	float flat_top = step(0.985, abs(n.y)); vec3 t = flat_top > 0.5 ? vec3(1.0, 0.0, 0.0) : normalize(cross(vec3(0.0, 1.0, 0.0), n)), s = cross(n, t);
	float u = dot(wpos, t), v = dot(wpos, s), fw = max(fwidth(u), 1e-5), h = wpos.y - base_y; float ao = 1.0, dn = 0.0, dv = 0.0, r = rough;
	float sheet = floor(u / wide), sr = fh(vec2(sheet, floor(dot(wpos, n) * 0.5) + 3.0));
	if (kind < 2) {
		float x = fract(u / pitch) , k = 1.0 - smoothstep(pitch * 0.06, pitch * 0.17, fw);
		float a = kind == 1 ? 0.30 : 0.38, b = kind == 1 ? 0.40 : 0.46, c1 = kind == 1 ? 0.72 : 0.92, d1 = kind == 1 ? 0.82 : 1.0;      // дно — скат — полка — скат
		float up = smoothstep(a - 0.02, a + 0.02, x) * (1.0 - smoothstep(b - 0.02, b + 0.02, x)), dw = smoothstep(c1 - 0.02, c1 + 0.02, x) * (1.0 - smoothstep(d1 - 0.02, d1 + 0.02, x)); float sl = amp / ((b - a) * pitch);
		dn = (up - dw) * min(sl, 1.6) * k * (1.0 - geo); ao = 1.0 - (kind == 1 ? 0.30 - 0.12 * geo : 0.06) * (1.0 - smoothstep(a, b, x) + smoothstep(c1, d1, x)) * k;
		float ju = abs(fract(u / wide + 0.5) - 0.5) * wide, jk = 1.0 - smoothstep(0.003, 0.004 + fw, ju); jk *= 1.0 - smoothstep(0.004, 0.03, fw) * 0.7; c *= 1.0 - jk * (kind == 1 ? 0.30 : 0.45);      // замок листов
		if (kind == 1) { float sv = fract(v / 0.7) * 0.7 - 0.35, su = (fract(u / (pitch * 2.0)) - 0.15) * pitch * 2.0; float sc = 1.0 - smoothstep(0.006, 0.007 + fw, length(vec2(su, sv))); c = mix(c, vec3(0.30, 0.31, 0.32), sc * 0.8 * (1.0 - smoothstep(0.004, 0.012, fw))); }      // саморезы
	}
	// металл между креплениями чуть волнист — отражение неба ломается
	vec2 w = vec2(u, v); float e = 0.05; float q0 = fn2(w * vec2(1.3, 0.7) + sr * 9.0); dn += (fn2((w + vec2(e, 0.0)) * vec2(1.3, 0.7) + sr * 9.0) - q0) / e * 0.010; dv += (fn2((w + vec2(0.0, e)) * vec2(1.3, 0.7) + sr * 9.0) - q0) / e * 0.010;
	float big = fn2(w * 0.35) * 0.6 + fn2(w * 1.7) * 0.4, st = fn2(vec2(u * 9.0, v * 0.35 + sr * 5.0)) * 0.6 + fn2(vec2(u * 31.0, v * 0.6)) * 0.4, fine = fn2(w * 60.0);
	float lum = dot(c, vec3(0.3, 0.55, 0.15)); c = mix(c, vec3(lum), age * (kind == 1 ? 0.28 : 0.06) * (0.5 + big)) * mix(0.94, 1.05, sr) * mix(0.97, 1.03, fine);
	vec3 dust = vec3(0.40, 0.335, 0.255); float wall = 1.0 - abs(n.y);
	float g = age * (wall * (0.55 * exp(-max(h, 0.0) * 1.9) * (0.45 + 0.9 * big) + 0.28 * smoothstep(0.52, 0.85, st) * (0.4 + big) + 0.05) + smoothstep(0.15, 0.95, n.y) * (0.16 + 0.32 * big * (0.6 + 0.6 * st)));
	c = mix(c, dust * mix(0.85, 1.1, fine), clamp(g, 0.0, 0.75)); r = mix(r + (big - 0.5) * 0.14, 0.93, clamp(g * 1.3, 0.0, 1.0));
	float vc = mix(1.0, COLOR.r, use_vc); c *= mix(1.0, 0.72, ground_wet * smoothstep(-0.1, 0.4, n.y)); r = mix(r, 0.18, ground_wet * 0.7 * smoothstep(-0.3, 0.2, n.y));
	float sn = smoothstep(0.006, 0.05, snow_state.x) * smoothstep(0.25, 0.55, n.y + (big - 0.5) * 0.25); c = mix(c, vec3(0.84, 0.86, 0.90), sn); r = mix(r, 0.85, sn); dn *= 1.0 - sn * 0.8;
	vec3 nw = normalize(n - t * dn - s * dv); rain_on(wpos, n, 0.12, max(ground_wet * 0.35, clamp(rain_mm / 1.5, 0.0, 1.0)) * (1.0 - ground_freeze) * (1.0 - sn), anim_time, length(fwidth(wpos)), c, r, nw); ALBEDO = c * vc * cloud_light(wpos); ROUGHNESS = clamp(r, 0.075, 1.0); METALLIC = metal * (1.0 - clamp(g * 1.5, 0.0, 0.9)) * (1.0 - sn); AO = ao * vc; AO_LIGHT_AFFECT = 0.25; NORMAL = normalize((VIEW_MATRIX * vec4(nw, 0.0)).xyz);
}
