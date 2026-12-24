shader_type spatial;
// Рельеф на фотограмметрических текстурах (Poly Haven, CC0): скала на откосах (трипланарно), щебень и грунт на ровном,
// снег пятнами на пологих участках. Цвет вершины — порода/зона (слои по глубине карьера) тонирует фотофактуру,
// альфа — коэффициент снегонакопления. Против повторяемости: два масштаба выборки, смешивание по крупному шуму,
// вдали — макроцвет без мелкого рисунка.
render_mode diffuse_burley, specular_schlick_ggx;

uniform sampler2D rock_d : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D rock_n : hint_normal, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D rock_arm : hint_default_white, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D grav_d : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D grav_n : hint_normal, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D grav_arm : hint_default_white, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D dirt_d : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D dirt_n : hint_normal, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D dirt_arm : hint_default_white, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D snow_d : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D snow_n : hint_normal, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D snow_arm : hint_default_white, filter_linear_mipmap_anisotropic, repeat_enable;
global uniform sampler2D dust_map : repeat_disable, filter_linear;      // осевшая пыль: 0…1 (DustClouds)
uniform sampler2D tex_grain : filter_linear_mipmap, repeat_enable;     // процедурный шум для смешивания слоёв
uniform float snow = 0.0;
// степь по сезону (только природный грунт — альфа вершины 1): весной молодая зелень, летом выгоревшая солома,
// осенью рыже-золотистая трава; травостой пятнами — по крупному и мелкому шуму, на откосах реже
uniform vec3 veg_color : source_color = vec3(0.55, 0.5, 0.33);
uniform float veg_k = 0.0;

varying vec3 wpos;
#include "res://shaders/ground_water.gdshaderinc"
#include "res://shaders/dump_ground.gdshaderinc"
varying vec3 wnrm;
varying vec2 v_dump;      // x: 1 — отвал (рыхлая отсыпка, без пластов коренной породы); y — доля рыхлой породы (вал, откос, навал)

void vertex() {
	wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	wnrm = normalize((MODEL_MATRIX * vec4(NORMAL, 0.0)).xyz);
	v_dump = UV.x <= 1.0 && UV.x >= 0.0 && UV.y >= 0.0 && UV.y <= 1.0 ? UV : vec2(0.0);      // у дальней степи (Terrain._build_skirt) в UV — координаты мира
}

vec4 tri(sampler2D t, vec3 p, vec3 bw, float s) {
	return texture(t, p.zy * s) * bw.x + texture(t, p.xz * s) * bw.y + texture(t, p.xy * s) * bw.z;
}
// планарная выборка в двух масштабах (второй повёрнут) — без видимой сетки повторов
vec4 two(sampler2D t, vec2 uv, float m) {
	vec2 r = vec2(uv.x * 0.8 - uv.y * 0.6, uv.x * 0.6 + uv.y * 0.8) * 0.37 + vec2(0.31, 0.77);
	return mix(texture(t, uv), texture(t, r), m);
}

// Выборка без повторов (как в современных играх): участки получают свой сдвиг текстуры по крупному шуму, переход между
// участками — по рисунку самой породы; производные — от исходных координат (без швов мип-уровней)
vec4 tex_nr(sampler2D t, vec2 uv) {
	float k = texture(tex_grain, uv * 0.045).r * 7.0;
	float i = floor(k); float f = fract(k);
	vec2 oa = sin(vec2(3.0, 7.0) * i) * 17.3; vec2 ob = sin(vec2(3.0, 7.0) * (i + 1.0)) * 17.3;
	vec2 dx = dFdx(uv), dy = dFdy(uv);
	vec4 a = textureGrad(t, uv + oa, dx, dy); vec4 b = textureGrad(t, uv + ob, dx, dy);
	return mix(a, b, smoothstep(0.2, 0.8, f - 0.1 * dot(a.rgb - b.rgb, vec3(1.0))));
}
vec4 tri_nr(sampler2D t, vec3 p, vec3 bw, float s) {
	return tex_nr(t, p.zy * s) * bw.x + tex_nr(t, p.xz * s) * bw.y + tex_nr(t, p.xy * s) * bw.z;
}

void fragment() {
	vec3 n = normalize(wnrm);
	bool on_dump = v_dump.x > 0.999;                              // целиком отвал — выборки степи и карьера не нужны
	vec3 dwx = dFdx(wpos), dwy = dFdy(wpos);
	float slope = 1.0 - n.y;
	vec3 bw = pow(abs(n), vec3(4.0)); bw /= (bw.x + bw.y + bw.z);
	float rk = smoothstep(0.18, 0.42, slope);
	float dist = length(VERTEX);
	float far = smoothstep(60.0, 260.0, dist);                    // вдали мелкий рисунок гасится (нет муара и повторов)
	float big = texture(tex_grain, wpos.xz * 0.004).r;            // крупные пятна (сотни метров)
	float mid = texture(tex_grain, wpos.xz * 0.03).r;             // пятна в десятки метров
	float m2 = smoothstep(0.3, 0.7, texture(tex_grain, wpos.xz * 0.011 + vec2(0.3, 0.6)).r);
	// скала откосов — фотоскан слоистой породы с блочной отдельностью (cliff_side, образец 1,83 м → 3,2 м), без повторов
	vec4 rd = vec4(0.2), rn = vec4(0.5, 0.5, 1.0, 1.0), ra = vec4(1.0), rd2 = vec4(0.2);
	if (!on_dump) {
		rd = tri_nr(rock_d, wpos, bw, 1.0 / 3.2); rn = tri_nr(rock_n, wpos, bw, 1.0 / 3.2); ra = tri_nr(rock_arm, wpos, bw, 1.0 / 3.2);
		rd2 = tri(rock_d, wpos, bw, 1.0 / 23.0);
	}
	// фото тёмное и оранжевое: частично обесцвечено и нормировано (средняя яркость 0,112 → альбедо ≈ 0,23); цвет — слои карьера
	rd.rgb = mix(rd.rgb, vec3(dot(rd.rgb, vec3(0.333))), 0.55) * 2.05; rd2.rgb = mix(rd2.rgb, vec3(dot(rd2.rgb, vec3(0.333))), 0.55) * 2.05;
	rd.rgb = mix(rd.rgb, rd2.rgb, 0.2 + far * 0.5);
	// слоистость породы на уступах: горизонтальные пласты разного тона (мощность 0,6–3 м) со слабой волнистостью
	// по простиранию, тёмные трещины по плоскостям напластования; скала светлее и разнообразнее по тону
	float wav = (texture(tex_grain, wpos.xz * 0.008).r - 0.5) * 3.5;                      // пологая волна пластов (сотни метров)
	float sy = wpos.y + wav;
	float band = texture(tex_grain, vec2(sy * 0.21, 0.37)).r * 0.6 + texture(tex_grain, vec2(sy * 0.067, 0.71)).r * 0.4;
	float hue_b = texture(tex_grain, vec2(sy * 0.045, 0.21)).r;                                 // пласты серее / бурее
	vec3 strata = mix(vec3(0.7, 0.69, 0.67), vec3(1.2, 1.17, 1.1), smoothstep(0.2, 0.8, band));
	strata *= mix(vec3(0.97, 0.99, 1.03), vec3(1.05, 0.98, 0.9), smoothstep(0.35, 0.75, hue_b));
	float seam = smoothstep(0.80, 0.95, texture(tex_grain, vec2(sy * 0.9, 0.53)).r) * (0.4 + 0.6 * texture(tex_grain, wpos.xz * 0.15).r);
	rd.rgb *= strata * 1.25 * (1.0 - seam * 0.45);                // порода карьера светлая (альбедо 0,3–0,5)
	// следы взрывных скважин на откосах уступов (полустаканы Ø ≈ 0,2 м через ≈ 5 м): вертикальные тёмные борозды по всей высоте уступа
	float pit_w = smoothstep(-2.0, -6.0, wpos.y) * smoothstep(0.45, 0.7, slope);
	if (pit_w > 0.0) {
		float sa = abs(n.x) > abs(n.z) ? wpos.z : wpos.x;
		float jit = (texture(tex_grain, vec2(sa * 0.013, 0.61)).r - 0.5) * 1.4;
		float g = abs(fract(sa / 5.2 + jit) - 0.5) * 5.2;                                  // расстояние до оси скважины, м
		float live = step(0.35, texture(tex_grain, vec2(floor(sa / 5.2 + jit) * 0.173, 0.27)).r);   // не каждая скважина видна
		float groove = (1.0 - smoothstep(0.06, 0.13, g)) * live * pit_w;
		rd.rgb *= 1.0 - groove * 0.45;
	}
	// грунт: щебень (2 м) и пылеватый грунт (2 м), смесь по шуму
	vec2 uvg = wpos.xz * 0.5;
	float dm = smoothstep(0.38, 0.62, mid * 0.7 + big * 0.5);
	vec4 gd = vec4(0.4), gn = vec4(0.5, 0.5, 1.0, 1.0), ga = vec4(1.0);
	if (!on_dump) {
		gd = mix(two(grav_d, uvg, m2), two(dirt_d, uvg * 0.9, m2), dm);
		gn = mix(two(grav_n, uvg, m2), two(dirt_n, uvg * 0.9, m2), dm);
		ga = mix(two(grav_arm, uvg, m2), two(dirt_arm, uvg * 0.9, m2), dm);
	}
	// тон по породе/зоне: фотофактура окрашивается цветом слоя (средняя яркость фото ≈ 0,4)
	vec3 tint = clamp(COLOR.rgb / 0.42, vec3(0.45), vec3(1.9));
	vec3 col = mix(gd.rgb * mix(vec3(1.0), tint, 0.55), rd.rgb * mix(vec3(1.0), tint, 0.7), rk);
	col *= 0.9 + big * 0.2;
	vec3 macro = COLOR.rgb * mix(0.96, 1.0, rk);
	col = mix(col, macro * (0.9 + mid * 0.2), far * 0.55);
	if (veg_k > 0.0 && COLOR.a > 0.95) {
		float tuft = texture(tex_grain, wpos.xz * 0.35).r;                                   // кочки травы (≈ 3 м)
		float cover = smoothstep(0.25, 0.7, mid * 0.6 + big * 0.5 + tuft * 0.25) * (1.0 - smoothstep(0.15, 0.35, slope));
		float gl = mix(dot(gd.rgb, vec3(0.33)) / 0.4, 1.0, far * 0.6);          // вдали — ровный тон травостоя
		vec3 veg = veg_color * (0.7 + 0.5 * gl) * (0.85 + 0.3 * tuft);
		col = mix(col, veg, veg_k * cover);
	}
	float rough = mix(ga.g, ra.g, rk);
	float ao = mix(ga.r, ra.r, rk);
	vec3 nm = mix(gn.rgb, rn.rgb, rk);
	// следы техники (карта на весь мир)
	float tk = gw_tracks(wpos);
	tk = smoothstep(0.03, 0.6, tk) * (1.0 - far * 0.7);
	// отвал: укатанный грунт, взорванная порода и пыль — по рельефу фотосканов (dump_ground.gdshaderinc); граница со степью рваная, по камням
	float hgt = (gd.r + gd.g + gd.b) / 3.0; vec3 n_dump = n; float kdump = 0.0;
	if (v_dump.x > 0.02) {
		vec3 dc; float dr, da, dh;
		dump_ground(wpos, dwx, dwy, n, normalize((INV_VIEW_MATRIX * vec4(VIEW, 0.0)).xyz), dist, v_dump.y, tk, COLOR.rgb, tex_grain, dc, n_dump, dr, da, dh);
		kdump = smoothstep(0.35, 0.65, v_dump.x + (dh - 0.5) * 0.5 * (1.0 - v_dump.x));
		col = mix(col, dc, kdump); rough = mix(rough, dr, kdump); ao = mix(ao, da, kdump); hgt = mix(hgt, dh, kdump); rk *= 1.0 - kdump; nm = mix(nm, vec3(0.5, 0.5, 1.0), kdump);
	}
	// снег — на пологих участках, пятнами, с учётом зоны; в понижениях плотнее
	float patchy = texture(tex_grain, wpos.xz * 0.02).r;
	float sn = snow * COLOR.a * (1.0 - smoothstep(0.1, 0.34, slope)) * smoothstep(0.3, 0.7, patchy * 0.6 + big * 0.4 + snow * 0.3);
	sn = clamp(sn * 1.25, 0.0, 0.97);
	// в карьере (ниже ~10 м от поверхности) снег раскатан техникой и запылён: меньше и мягче пятна, серо-бурый оттенок
	float pit_k = smoothstep(-3.0, -14.0, wpos.y);
	sn *= 1.0 - 0.7 * pit_k;
	vec2 uvs = wpos.xz * 0.5;
	vec4 sd = two(snow_d, uvs, m2), snn = two(snow_n, uvs, m2), sa = two(snow_arm, uvs, m2);
	// кромка снега неровная: высота снега против рельефа фактуры (снег сначала лежит в углублениях)
	// плавные заносы: граница снега по крупному шуму, фактура грунта только чуть рвёт кромку (без «камуфляжа»)
	float drift = texture(tex_grain, wpos.xz * 0.008 + vec2(0.13, 0.41)).r;
	float snk = smoothstep(0.25 - 0.15 * pit_k, 0.75 + 0.2 * pit_k, sn + (drift - 0.5) * 0.35 - (hgt - 0.4) * 0.12);
	vec3 snow_c = mix(sd.rgb * 1.05, mix(sd.rgb, col, 0.6) * 0.92, pit_k);
	// следы техники: грунт в колее уплотнён — темнее и глаже; снег в колее укатан, с грязью из-под колёс
	col = mix(col, col * 0.72, tk * mix(0.35, 0.75, ground_wet));      // в сухую погоду колея — светлая укатанная пыль, в сырость — тёмная
	snow_c = mix(snow_c, mix(snow_c * 0.8, col * 1.1, 0.45), tk);
	snk *= 1.0 - tk * 0.35;
	col = mix(col, snow_c, snk);
	float rgh = mix(mix(mix(0.8 + rough * 0.2, rough, kdump), 0.95, far * 0.5), 0.72 + sa.g * 0.2, snk);   // грунт и скала матовые, снег — с мягким блеском
	float spc = mix(0.5, 0.3, kdump * (1.0 - snk)); float nmk = mix(1.0, 1.25, rk) * (1.0 - far * 0.4);
	vec3 nv = NORMAL; vec3 nd = kdump > 0.0 ? normalize((VIEW_MATRIX * vec4(n_dump, 0.0)).xyz) - normalize((VIEW_MATRIX * vec4(n, 0.0)).xyz) : vec3(0.0);
	// сырость, грязь, лужи: вода стоит в колеях и впадинах (на рабочих площадках, отвале, дне карьера — чаще, чем в степи)
	float trf = (COLOR.a > 0.95 ? 0.0 : 1.0) * (1.0 - rk);
	float lowpt = 1.0 - texture(tex_grain, wpos.xz * 0.045 + vec2(0.71, 0.29)).r;
	float hollow = clamp(tk * 0.9 + lowpt * lowpt * lowpt * (0.4 + 0.45 * trf) - (hgt - 0.4) * 0.15, 0.0, 1.0) * (1.0 - snk);
	float por = mix(0.75, 0.45, tk) * (1.0 - rk * 0.6);
	float mudk = clamp(tk * 1.1 + trf * smoothstep(0.55, 0.85, lowpt) * 0.5, 0.0, 1.0) * (1.0 - snk) * (1.0 - far * 0.5);
	float dfall = texture(dust_map, wpos.xz / 2000.0 + 0.5).r * (1.0 - snk) * (0.55 + 0.45 * (1.0 - hgt)); col = mix(col, vec3(0.330, 0.285, 0.232) * (0.85 + 0.3 * big), dfall * 0.8);      // осевшая пыль — сперва в углублениях
	ground_water(col, rgh, spc, nmk, nv, wpos, por, hollow, slope, mudk, VIEW_MATRIX);
	ALBEDO = col;
	ROUGHNESS = rgh; SPECULAR = spc; NORMAL = normalize(nv + nd * kdump * (1.0 - snk) * clamp(nmk, 0.0, 1.0));      // под водой и снегом рельеф грунта не виден
	AO = mix(ao, 1.0, snk * 0.6 + far * 0.5); AO_LIGHT_AFFECT = 0.25;
	NORMAL_MAP = mix(mix(nm, vec3(0.5, 0.5, 1.0), far * 0.7), snn.rgb, snk);
	NORMAL_MAP_DEPTH = nmk;
}
