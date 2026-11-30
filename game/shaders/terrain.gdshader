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
uniform sampler2D tex_grain : filter_linear_mipmap, repeat_enable;     // процедурный шум для смешивания слоёв
uniform float snow = 0.0;

varying vec3 wpos;
varying vec3 wnrm;

void vertex() {
	wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	wnrm = normalize((MODEL_MATRIX * vec4(NORMAL, 0.0)).xyz);
}

vec4 tri(sampler2D t, vec3 p, vec3 bw, float s) {
	return texture(t, p.zy * s) * bw.x + texture(t, p.xz * s) * bw.y + texture(t, p.xy * s) * bw.z;
}
// планарная выборка в двух масштабах (второй повёрнут) — без видимой сетки повторов
vec4 two(sampler2D t, vec2 uv, float m) {
	vec2 r = vec2(uv.x * 0.8 - uv.y * 0.6, uv.x * 0.6 + uv.y * 0.8) * 0.37 + vec2(0.31, 0.77);
	return mix(texture(t, uv), texture(t, r), m);
}

void fragment() {
	vec3 n = normalize(wnrm);
	float slope = 1.0 - n.y;
	vec3 bw = pow(abs(n), vec3(4.0)); bw /= (bw.x + bw.y + bw.z);
	float rk = smoothstep(0.18, 0.42, slope);
	float dist = length(VERTEX);
	float far = smoothstep(60.0, 260.0, dist);                    // вдали мелкий рисунок гасится (нет муара и повторов)
	float big = texture(tex_grain, wpos.xz * 0.004).r;            // крупные пятна (сотни метров)
	float mid = texture(tex_grain, wpos.xz * 0.03).r;             // пятна в десятки метров
	float m2 = smoothstep(0.3, 0.7, texture(tex_grain, wpos.xz * 0.011 + vec2(0.3, 0.6)).r);
	// скала: образец 2,7 м
	vec4 rd = tri(rock_d, wpos, bw, 1.0 / 2.7), rn = tri(rock_n, wpos, bw, 1.0 / 2.7), ra = tri(rock_arm, wpos, bw, 1.0 / 2.7);
	vec4 rd2 = tri(rock_d, wpos, bw, 1.0 / 23.0);
	rd.rgb = mix(rd.rgb, rd2.rgb, 0.35 + far * 0.4);
	// грунт: щебень (2 м) и пылеватый грунт (2 м), смесь по шуму
	vec2 uvg = wpos.xz * 0.5;
	float dm = smoothstep(0.38, 0.62, mid * 0.7 + big * 0.5);
	vec4 gd = mix(two(grav_d, uvg, m2), two(dirt_d, uvg * 0.9, m2), dm);
	vec4 gn = mix(two(grav_n, uvg, m2), two(dirt_n, uvg * 0.9, m2), dm);
	vec4 ga = mix(two(grav_arm, uvg, m2), two(dirt_arm, uvg * 0.9, m2), dm);
	// тон по породе/зоне: фотофактура окрашивается цветом слоя (средняя яркость фото ≈ 0,4)
	vec3 tint = clamp(COLOR.rgb / 0.42, vec3(0.45), vec3(1.9));
	vec3 col = mix(gd.rgb * mix(vec3(1.0), tint, 0.55), rd.rgb * mix(vec3(1.0), tint, 0.7), rk);
	col *= 0.9 + big * 0.2;
	vec3 macro = COLOR.rgb * mix(0.96, 1.0, rk);
	col = mix(col, macro * (0.9 + mid * 0.2), far * 0.55);
	float rough = mix(ga.g, ra.g, rk);
	float ao = mix(ga.r, ra.r, rk);
	vec3 nm = mix(gn.rgb, rn.rgb, rk);
	// снег — на пологих участках, пятнами, с учётом зоны; в понижениях плотнее
	float patchy = texture(tex_grain, wpos.xz * 0.02).r;
	float sn = snow * COLOR.a * (1.0 - smoothstep(0.1, 0.34, slope)) * smoothstep(0.3, 0.7, patchy * 0.6 + big * 0.4 + snow * 0.3);
	sn = clamp(sn * 1.25, 0.0, 0.97);
	vec2 uvs = wpos.xz * 0.5;
	vec4 sd = two(snow_d, uvs, m2), snn = two(snow_n, uvs, m2), sa = two(snow_arm, uvs, m2);
	// кромка снега неровная: высота снега против рельефа фактуры (снег сначала лежит в углублениях)
	float hgt = (gd.r + gd.g + gd.b) / 3.0;
	// плавные заносы: граница снега по крупному шуму, фактура грунта только чуть рвёт кромку (без «камуфляжа»)
	float drift = texture(tex_grain, wpos.xz * 0.008 + vec2(0.13, 0.41)).r;
	float snk = smoothstep(0.25, 0.75, sn + (drift - 0.5) * 0.35 - (hgt - 0.4) * 0.12);
	col = mix(col, sd.rgb * 1.05, snk);
	ALBEDO = col;
	ROUGHNESS = mix(mix(0.8 + rough * 0.2, 0.95, far * 0.5), 0.72 + sa.g * 0.2, snk);   // грунт и скала матовые, снег — с мягким блеском
	AO = mix(ao, 1.0, snk * 0.6 + far * 0.5); AO_LIGHT_AFFECT = 0.25;
	NORMAL_MAP = mix(mix(nm, vec3(0.5, 0.5, 1.0), far * 0.7), snn.rgb, snk);
	NORMAL_MAP_DEPTH = mix(1.0, 1.25, rk) * (1.0 - far * 0.4);
}
