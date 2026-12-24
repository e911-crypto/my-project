shader_type spatial;
// Рельеф на фотограмметрических текстурах (Poly Haven, CC0): степь, скала уступов, щебень площадок и обочин (land_ground.gdshaderinc),
// отвал (dump_ground.gdshaderinc), снег пятнами на пологих участках. Цвет вершины — порода/зона (слои по глубине карьера),
// альфа — коэффициент снегонакопления, 1 — природный грунт. Вблизи камеры сетку рельефа заменяет подробная (NearRelief): UV2.x = 1.
render_mode diffuse_burley, specular_schlick_ggx;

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

#include "res://shaders/cloud_shadow.gdshaderinc"
varying vec3 wpos;
#include "res://shaders/ground_water.gdshaderinc"
#include "res://shaders/dump_ground.gdshaderinc"
#include "res://shaders/land_fields.gdshaderinc"
#include "res://shaders/land_ground.gdshaderinc"
uniform vec4 nr_area = vec4(0.0);      // подробный рельеф: центр x, z и полуразмер, м (0 — выключен)
uniform vec4 nr_hole = vec4(1e9);      // место разгрузки x0, z0, x1, z1 — там своя сетка (DumpSite)
uniform vec3 haze_col = vec3(0.45, 0.52, 0.58);      // цвет неба у горизонта, линейный (GroundMaps.air)
uniform float haze_d = 0.0002;      // плотность тумана по погоде
uniform float sun_k = 0.0;          // доля солнца: отражённый свет на теневых гранях
varying vec3 wnrm;
varying vec2 v_dump;      // x: 1 — отвал (рыхлая отсыпка, без пластов коренной породы); y — доля рыхлой породы (вал, откос, навал)

void vertex() {
	wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	wnrm = normalize((MODEL_MATRIX * vec4(NORMAL, 0.0)).xyz);
	v_dump = UV.x <= 1.0 && UV.x >= 0.0 && UV.y >= 0.0 && UV.y <= 1.0 ? UV : vec2(0.0);      // у дальней степи (Terrain._build_skirt) в UV — координаты мира
	float e = max(abs(wpos.x - nr_area.x), abs(wpos.z - nr_area.y));
	if (UV2.x > 0.5) {
		vec2 p = wpos.xz, g = lf_grad(p); wpos.y = lf_height(p); wnrm = normalize(vec3(-g.x, 1.0, -g.y));
		COLOR = textureLod(lf_col, lf_uv(p), 0.0); v_dump = textureLod(lf_aux, lf_uv(p), 0.0).rg;
		vec2 hq = max(nr_hole.xy - p, p - nr_hole.zw); float hd = max(hq.x, hq.y), rd = lf_road(p);      // расстояние до места разгрузки и до полотна
		float k = (1.0 - smoothstep(0.6, 0.92, e / nr_area.z)) * smoothstep(0.5, 4.0, hd);
		vec3 q = wpos; if (k > 0.0) q += wnrm * lg_relief(wpos, wnrm, COLOR, v_dump, UV2.y) * k;
		q.y += sf_height(p) * smoothstep(-0.2, 0.5, rd) * (1.0 - smoothstep(0.6, 0.92, e / nr_area.z));      // колеи и валики — геометрией
		q.y -= 0.3 * (1.0 - smoothstep(-0.9, 0.1, rd)) + (hd < -1.2 || max(abs(p.x), abs(p.y)) > 998.0 ? 5.0 : 0.0);      // под полотном и местом разгрузки — ниже
		VERTEX = q - MODEL_MATRIX[3].xyz; NORMAL = wnrm; TANGENT = normalize(vec3(1.0, g.x, 0.0)); BINORMAL = cross(NORMAL, TANGENT);
	} else if (e < nr_area.z - 8.0 && max(max(nr_hole.x - wpos.x, wpos.x - nr_hole.z), max(nr_hole.y - wpos.z, wpos.z - nr_hole.w)) > 0.01) VERTEX.y -= 2.5;
	else if (all(greaterThan(wpos.xz, nr_hole.xy)) && all(lessThan(wpos.xz, nr_hole.zw))) VERTEX.y += sf_height(wpos.xz);      // общая сетка уходит под подробную (кроме места разгрузки)
}

// планарная выборка в двух масштабах (второй повёрнут) — без видимой сетки повторов
vec4 two(sampler2D t, vec2 uv, float m) {
	vec2 r = vec2(uv.x * 0.8 - uv.y * 0.6, uv.x * 0.6 + uv.y * 0.8) * 0.37 + vec2(0.31, 0.77);
	return mix(texture(t, uv), texture(t, r), m);
}

void fragment() {
	vec3 n = normalize(wnrm);
	vec3 dwx = dFdx(wpos), dwy = dFdy(wpos);
	float slope = 1.0 - n.y;
	float dist = length(VERTEX);
	float far = smoothstep(60.0, 260.0, dist);                    // вдали мелкий рисунок гасится (нет муара и повторов)
	float big = texture(tex_grain, wpos.xz * 0.004).r;            // крупные пятна (сотни метров)
	float m2 = smoothstep(0.3, 0.7, texture(tex_grain, wpos.xz * 0.011 + vec2(0.3, 0.6)).r);
	// следы техники (карта на весь мир)
	float tk = gw_tracks(wpos);
	tk = smoothstep(0.03, 0.6, tk) * (1.0 - far * 0.7);
	// степь, скала, щебень и отвал — по рельефу фотосканов; границы рваные, по камням и траве
	vec3 col, n_dump; float rough, ao, hgt, rk; const float kdump = 1.0;
	land_surface(wpos, dwx, dwy, n, normalize((INV_VIEW_MATRIX * vec4(VIEW, 0.0)).xyz), dist, COLOR, v_dump, tk, tex_grain, veg_color, veg_k, col, n_dump, rough, ao, hgt, rk);
	// снег — на пологих участках, пятнами, с учётом зоны; в понижениях плотнее
	float patchy = texture(tex_grain, wpos.xz * 0.02).r;
	float sn = snow * COLOR.a * (1.0 - smoothstep(0.1, 0.34, slope)) * smoothstep(0.3, 0.7, patchy * 0.6 + big * 0.4 + snow * 0.3);
	sn = clamp(sn * 1.25, 0.0, 0.97);
	// в карьере (ниже ~10 м от поверхности) снег раскатан техникой и запылён: меньше и мягче пятна, серо-бурый оттенок
	float pit_k = smoothstep(-3.0, -14.0, wpos.y);
	sn *= 1.0 - 0.7 * pit_k;
	vec2 uvs = wpos.xz * 0.5;
	vec4 sd = vec4(0.8), snn = vec4(0.5, 0.5, 1.0, 1.0), sa = vec4(1.0);
	if (snow > 0.0) { sd = two(snow_d, uvs, m2); snn = two(snow_n, uvs, m2); sa = two(snow_arm, uvs, m2); }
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
	float sfh = sf_height(wpos.xz); hollow = max(hollow, smoothstep(0.012, 0.085, -sfh) * (1.0 - snk));      // вода стоит в настоящих колеях
	float mudk = clamp(tk * 1.1 + smoothstep(0.01, 0.05, abs(sfh)) + trf * smoothstep(0.55, 0.85, lowpt) * 0.5, 0.0, 1.0) * (1.0 - snk) * (1.0 - far * 0.5);
	float dfall = texture(dust_map, wpos.xz / 2000.0 + 0.5).r * (1.0 - snk) * (0.55 + 0.45 * (1.0 - hgt)); col = mix(col, vec3(0.330, 0.285, 0.232) * (0.85 + 0.3 * big), dfall * 0.8);      // осевшая пыль — сперва в углублениях
	ground_water(col, rgh, spc, nmk, nv, vec3(wpos.x, wpos.y + sfh + (hgt - 0.4) * 0.03 + snk * 0.3, wpos.z), por, hollow, slope, mudk, VIEW_MATRIX);
	// дымка: общая по погоде и приземная; гуще в ложбинах, у горизонта земля сходится по цвету с небом — без тёмной полосы
	float od = dist * haze_d + max(dist - 400.0, 0.0) * 0.00016 * mix(0.6, 1.0, exp(-max(wpos.y, 0.0) / 25.0)); FOG = vec4(haze_col, 1.0 - exp(-od));
	EMISSION = lg_bounce(col, n_dump, ao, sun_k * (1.0 - snk));
	ALBEDO = min(col * cloud_light(wpos), vec3(1.0));
	ROUGHNESS = rgh; SPECULAR = spc; NORMAL = normalize(nv + nd * kdump * (1.0 - snk) * clamp(nmk, 0.0, 1.0));      // под водой и снегом рельеф грунта не виден
	AO = mix(ao, 1.0, snk * 0.6 + far * 0.5); AO_LIGHT_AFFECT = 0.25;
	NORMAL_MAP = mix(vec3(0.5, 0.5, 1.0), snn.rgb, snk);
	NORMAL_MAP_DEPTH = nmk;
}
