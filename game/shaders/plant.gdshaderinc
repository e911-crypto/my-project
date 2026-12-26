uniform sampler2D tx_d : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D tx_n : hint_normal, filter_linear_mipmap_anisotropic, repeat_enable;
uniform int kind = 0;             // 0 — лист дерева и изгороди, 1 — ветви и ствол, 2 — цветы и трава
uniform vec3 tone = vec3(1.0);
uniform float leaf_k = 1.0;
uniform float leaf_y = 0.0;
uniform float flex = 1.0;         // размах качания вершины на 10 м/с, м
uniform float cut = 0.42;
uniform float lime = 0.0;         // высота побелки ствола, м
uniform float bare = 1.0;         // доля листвы, которая опадает зимой
uniform float grow = 1.0;         // трава в щелях: 0 — всходов нет, 1 — в рост (у каждого кустика свой срок)
uniform float dry = 0.0;          // высохла
global uniform float anim_time;
global uniform float ground_wet;
#include "res://shaders/cloud_shadow.gdshaderinc"
#include "res://shaders/snow_layer.gdshaderinc"
varying vec3 wpos;
varying vec4 vc;
global uniform vec2 veg_wet;      // зелёность по влаге почвы; мокрая отмытая листва
const float bare_dust = 1.0;
varying float inst;
varying float obase;
varying float wilt;
#include "res://shaders/rain_film.gdshaderinc"
void vertex() {
	vec3 o = MODEL_MATRIX[3].xyz; obase = o.y; inst = fract(sin(dot(o.xz, vec2(12.9898, 78.233))) * 43758.5453); vc = COLOR; vec3 v = VERTEX;
	float lk = leaf_k >= 0.999 ? 1.0 : pow(leaf_k, mix(0.62, 1.6, inst)); wilt = kind == 0 && bare > 0.9 ? smoothstep(0.16, 0.0, lk - COLOR.r * 0.98) * step(0.01, leaf_y) : 0.0;      // перед опаданием лист сохнет
	if (kind != 1) { float s = kind == 0 && COLOR.b > 0.06 ? mix(1.0, step(COLOR.r * 0.98 + 0.01, lk), bare) : 1.0; if (s < 0.5) v = vec3(0.0); }
	if (kind == 2) v.y *= 1.0 - smoothstep(0.03, 0.12, snow_state.x);
	if (kind == 2 && grow < 0.999) v *= smoothstep(inst * 0.55, inst * 0.55 + 0.45, grow);
	float ws = min(length(wind_vec.xz), 18.0); vec2 wd = ws > 0.1 ? wind_vec.xz / ws : vec2(1.0, 0.0); float ld = wd_load(ws), gu = wd_gust(o.xz + v.xz * 0.5), sc = length(MODEL_MATRIX[1].xyz), H = kind <= 1 && flex > 0.1 ? 1.0 : 0.0;
	// ствол: наклон по порыву и собственное качание около 0,4 Гц; ветви: 1–1,6 Гц, каждая сторона кроны в своей фазе; лист: дрожь
	float t0 = anim_time * (2.5 + 0.7 * inst) + inst * 40.0, reach = smoothstep(0.25, 3.2, length(v.xz)), bp = dot(v, vec3(1.7, 0.8, 1.3)), tb = anim_time * (7.2 + 2.4 * inst);
	float sw = COLOR.g * flex * ld, along = 0.30 + 0.85 * gu + 0.22 * sin(t0) * (0.4 + gu); vec3 off = vec3(wd.x, -0.12, wd.y) * sw * along + vec3(-wd.y, 0.0, wd.x) * sw * 0.12 * sin(t0 * 0.83 + 1.7);
	off += H * reach * ld * (0.35 + 0.65 * gu) * (0.030 + 0.045 * reach) * vec3(sin(tb + bp), 0.75 * sin(tb * 0.87 + bp * 1.4 + 2.0), cos(tb * 0.93 + bp * 0.8)) * sc;
	if (kind != 1) { float fl = wind_run.z + COLOR.r * 50.0 + dot(v, vec3(3.1, 2.3, 4.7)); vec3 jt = vec3(sin(fl), cos(fl * 1.27), sin(fl * 0.83)); off += jt * (kind == 0 ? 0.0024 : 0.0006) * ws * (0.4 + COLOR.g) * (0.5 + gu); if (kind == 0) NORMAL = normalize(NORMAL + jt * 0.030 * min(ws, 9.0)); }      // лист поворачивается, крона мерцает
	VERTEX = v + inverse(mat3(MODEL_MATRIX)) * off; wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}
void fragment() {
	vec4 t = texture(tx_d, UV);
#ifndef WOOD
	vec2 ts = vec2(textureSize(tx_d, 0)), tu = dFdx(UV) * ts, tv = dFdy(UV) * ts; float far = max(0.5 * log2(max(max(dot(tu, tu), dot(tv, tv)), 1e-6)), 0.0);      // вдали мелкий лист размывается с пустотой вокруг и пропадал — крона редела в крапинку
	ALPHA = min(t.a * (1.0 + 0.30 * far), 1.0); ALPHA_SCISSOR_THRESHOLD = cut; ALPHA_ANTIALIASING_EDGE = 0.3; ALPHA_TEXTURE_COORDINATE = UV * 1024.0;
#endif
	vec3 c = t.rgb * tone, nt = texture(tx_n, UV).rgb * 2.0 - 1.0; float ao = vc.b;
	if (kind == 0) {
		float l = dot(c, vec3(0.3, 0.55, 0.15)); c = max(mix(vec3(l), c, 1.06), vec3(0.003)) * vec3(0.52, 0.50, 0.34) * mix(vec3(0.80, 0.86, 0.74), vec3(1.10, 1.06, 0.88), inst) * mix(0.72, 1.12, vc.r); float on = smoothstep(vc.r * 0.6, vc.r * 0.6 + 0.35, leaf_y * bare * mix(0.8, 1.2, inst));
		c = mix(c, l * mix(vec3(3.1, 1.95, 0.32), vec3(2.9, 1.05, 0.22), vc.r * vc.r), on); c = mix(c, l * mix(vec3(2.1, 1.15, 0.42), vec3(1.5, 0.80, 0.36), vc.r), wilt * 0.85); c = mix(c, vec3(0.30, 0.26, 0.19) * (0.5 + l), 0.06 * (1.0 - veg_wet.x) * (1.0 - veg_wet.y) * bare_dust); c *= mix(vec3(1.0), vec3(0.78, 1.03, 0.70), veg_wet.y * 0.7); if (vc.b < 0.06) c = vec3(0.034, 0.027, 0.019);
	}
	if (dry > 0.0) { float l = dot(c, vec3(0.3, 0.55, 0.15)); c = mix(c, l * mix(vec3(1.75, 1.42, 0.86), vec3(1.30, 0.98, 0.62), inst), clamp(dry * mix(0.75, 1.35, inst), 0.0, 1.0)); }
	if (lime > 0.0) { float hb = wpos.y - obase, ln = fract(sin(dot(floor(vec2(atan(wpos.x - 0.0, wpos.z) * 40.0, wpos.y * 60.0)), vec2(12.9898, 78.233))) * 43758.5453), bk = dot(t.rgb, vec3(0.33)), wh = smoothstep(lime + 0.05, lime - 0.02, hb + (inst - 0.5) * 0.12 + (bk - 0.3) * 0.10) * smoothstep(0.02, 0.14, hb + bk * 0.2) * smoothstep(0.06, 0.24, bk + 0.05) * (0.80 + 0.12 * ln); c = mix(c, vec3(0.60, 0.585, 0.545) * (0.72 + 0.6 * bk), wh * 0.88); }      // извёстка: на гребнях коры держится, в трещинах и у земли стёрта
	float sn = smoothstep(0.01, 0.10, snow_state.x) * smoothstep(0.35, 0.75, normalize((INV_VIEW_MATRIX * vec4(NORMAL, 0.0)).xyz).y * (FRONT_FACING ? 1.0 : -1.0)) * (kind == 1 ? 0.85 : 0.5); c = mix(c, vec3(0.80, 0.83, 0.88), sn);
	c *= cloud_light(wpos); float dp = kind == 1 ? mix(0.35, 1.0, ao) : kind == 0 ? mix(0.05, 1.0, pow(ao, 1.6)) : mix(0.34, 1.0, ao); ALBEDO = c * dp; AO = ao; AO_LIGHT_AFFECT = kind == 0 ? 0.85 : 0.55;      // глубина куста: туда доходит лишь несколько процентов света
	 BACKLIGHT = kind == 1 ? vec3(0.0) : c * vec3(0.80, 0.95, 0.40) * 0.55 * ao * ao; ROUGHNESS = mix(kind == 1 ? 0.92 : 0.62, 0.30, ground_wet * 0.75); SPECULAR = 0.3; NORMAL_MAP = vec3(nt.xy * 0.5 + 0.5, 1.0); NORMAL_MAP_DEPTH = kind == 1 ? 1.1 : 0.6;
	if (!FRONT_FACING && kind != 1) NORMAL = -NORMAL;
}
