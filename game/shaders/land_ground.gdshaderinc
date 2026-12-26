// Поверхность вне отвала: сухая степь, скала уступов, укатанный щебень площадок и дорог, рыхлая обочина. Подключается после dump_ground.gdshaderinc и
// land_fields.gdshaderinc: щебень и россыпь — те же фотосканы и та же функция dump_ground, что на отвале, поэтому переход дорога — обочина — отвал без шва.
// Фотосканы CC0 (4K, средняя яркость 0,20): withered_grass — выгоревшая трава, marble_cliff_06 — блочная скала, marble_cliff_02 — разбитая выветрелая скала.
uniform sampler2D st_d : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D st_n : hint_normal, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D st_a : filter_linear_mipmap_anisotropic, repeat_enable;      // R — AO, G — шероховатость, B — высота
uniform sampler2D ca_d : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D ca_n : hint_normal, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D ca_a : filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D cb_d : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D cb_n : hint_normal, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D cb_a : filter_linear_mipmap_anisotropic, repeat_enable;

const float LG_CA = 8.4;      // размер плитки скалы на местности, м
const float LG_CB = 10.6;
const vec3 LG_ROAD = vec3(0.565, 0.53, 0.475);      // порода полотна: серо-бурый щебень (шкала цвета зон рельефа)

// Скала: шестиугольная сетка со сдвигом, но без поворота — трещины и пласты остаются горизонтальными. st — вдоль стены и вниз
void lg_cells(vec2 st, out vec3 w, out vec2 o0, out vec2 o1, out vec2 o2) {
	vec2 g = st * vec2(1.25, 1.7); g = vec2(g.x - 0.57735027 * g.y, 1.15470054 * g.y);
	vec2 b = floor(g); vec3 t = vec3(fract(g), 0.0); t.z = 1.0 - t.x - t.y;
	float s = step(0.0, -t.z), s2 = 2.0 * s - 1.0;
	w = vec3(-t.z * s2, s - t.y * s2, s - t.x * s2); w = w * w * w * w; w /= w.x + w.y + w.z;
	o0 = lf_hash2(b + vec2(s, s) + 5.0); o1 = lf_hash2(b + vec2(s, 1.0 - s) + 5.0); o2 = lf_hash2(b + vec2(1.0 - s, s) + 5.0);
}
DgS lg_rock(sampler2D td, sampler2D tn, sampler2D ta, vec2 st, vec2 dx, vec2 dy) {
	vec3 w; vec2 o0, o1, o2; lg_cells(st, w, o0, o1, o2);
	DgS o; o.c = vec3(0.0); o.g = vec2(0.0); o.a = vec3(0.0); float sum = 0.0; vec2 fM, fm; int nt = dg_foot(dx, dy, fM, fm);
	for (int i = 0; i < 3; i++) {
		float wi = i == 0 ? w.x : (i == 1 ? w.y : w.z); if (wi < 0.04) continue;
		vec2 uv = st + (i == 0 ? o0 : (i == 1 ? o1 : o2)) * 7.0;
		vec3 a = dg_tap(ta, uv, fM, fm, nt).rgb; vec2 n = dg_tap(tn, uv, fM, fm, nt).rg * 2.0 - 1.0; float k = wi * (0.08 + a.b * a.b);
		o.c += dg_tap(td, uv, fM, fm, nt).rgb * k; o.a += a * k; o.g += vec2(-n.x, n.y) / sqrt(max(1.0 - dot(n, n), 0.08)) * k; sum += k;
	}
	o.c /= sum; o.g /= sum; o.a /= sum; return o;
}
float lg_rock_h(sampler2D ta, vec2 st, float lod) {
	vec3 w; vec2 o0, o1, o2; lg_cells(st, w, o0, o1, o2); float h = 0.0, sum = 0.0;
	for (int i = 0; i < 3; i++) {
		float wi = i == 0 ? w.x : (i == 1 ? w.y : w.z); if (wi < 0.04) continue;
		float b = textureLod(ta, st + (i == 0 ? o0 : (i == 1 ? o1 : o2)) * 7.0, lod).b; float k = wi * (0.08 + b * b); h += b * k; sum += k;
	}
	return h / sum;
}
// доля разбитой выветрелой скалы: верхние уступы и зоны дробления
float lg_shat(vec3 w) { return smoothstep(0.42, 0.62, lf_noise(vec2(w.x + w.z, w.x - w.z) / 61.0 + 3.0) * 0.7 + smoothstep(-34.0, -4.0, w.y) * 0.45); }

// Крупная пестрота грунта — из тех же фотосканов камня в двух больших масштабах (плитки 7,3 и 24 м, повёрнуты): у пятен резкий каменистый край. Гладкий шум давал акварельные разводы. x — мельче, y — крупнее, среднее 1
vec2 lg_crisp(vec2 p, vec2 dx, vec2 dy) {
	mat2 A = mat2(vec2(0.80, 0.60), vec2(-0.60, 0.80)) / 7.3, B = mat2(vec2(-0.28, 0.96), vec2(-0.96, -0.28)) / 24.0;
	return clamp(vec2(dot(textureGrad(dg_rub_d, A * p, A * dx, A * dy).rgb, vec3(0.333)) / 0.196, dot(textureGrad(dg_pad_d, B * p, B * dx, B * dy).rgb, vec3(0.333)) / 0.19), 0.35, 1.8);
}

struct LgZone { float sd; float steppe; float rock; float rub; float rill; vec3 zone; };      // дорога, доля степи, доля скалы, рыхлость, борозды, цвет породы щебня

// Что где лежит: по цвету зоны, крутизне и расстоянию до дороги; границы рваные
LgZone lg_zone(vec3 w, vec3 n, vec4 zc, vec2 dmp) {
	LgZone z; float slope = 1.0 - n.y; float nm = lf_noise(w.xz * 0.21 + 5.0), ns = lf_noise(w.xz * 0.83);
	z.sd = lf_road(w.xz); float sd = z.sd + (nm - 0.5) * 5.0 + (ns - 0.5) * 2.0;
	float nat = smoothstep(0.62, 0.92, zc.a + (nm - 0.5) * 0.3) * (1.0 - smoothstep(0.02, 0.5, dmp.x));
	float shl = 1.0 - smoothstep(2.2, 6.5, sd);
	z.steppe = nat * (1.0 - shl);
	z.rock = smoothstep(0.24, 0.42, slope + (nm - 0.5) * 0.14) * (1.0 - smoothstep(0.02, 0.4, dmp.x));
	float ovb = smoothstep(-15.0, -11.5, w.y + (nm - 0.5) * 3.0) * (1.0 - smoothstep(0.62, 0.92, zc.a)) * (1.0 - smoothstep(0.02, 0.4, dmp.x)); z.rock *= 1.0 - ovb;      // верх карьера — рыхлая вскрыша: суглинок с щебнем, без скалы
	// рыхлость: полотно укатано, кромка и обочина — россыпь из-под колёс; под уступом — осыпь
	float r_road = smoothstep(-2.4, 0.6, z.sd) * (0.50 + 0.35 * nm) * (1.0 - 0.45 * smoothstep(2.5, 6.0, z.sd));
	float r_pit = 0.24 + 0.55 * smoothstep(0.42, 0.68, nm * 0.7 + ns * 0.3) + 0.80 * smoothstep(0.035, 0.17, slope + (ns - 0.5) * 0.06);
	z.rub = mix(mix(r_pit, r_road, max(nat, 1.0 - smoothstep(1.0, 5.0, z.sd))), dmp.y, smoothstep(0.1, 0.6, dmp.x));
	z.zone = mix(zc.rgb, LG_ROAD, max(nat, 1.0 - smoothstep(0.5, 4.5, sd)) * (1.0 - smoothstep(0.1, 0.6, dmp.x) * smoothstep(-0.5, 1.5, z.sd)));
	z.zone *= mix(vec3(1.0), vec3(1.05, 0.985, 0.94), (1.0 - nat) * (1.0 - smoothstep(0.1, 0.5, dmp.x)) * smoothstep(1.0, 4.0, z.sd));      // порода карьера теплее полотна
	z.zone = mix(z.zone, vec3(0.60, 0.47, 0.33), ovb * 0.8 * smoothstep(0.5, 4.0, z.sd)); z.rub *= 1.0 - 0.55 * ovb;
	z.rill = smoothstep(0.035, 0.13, slope) * (1.0 - z.rock) * smoothstep(1.0, 4.0, z.sd);
	return z;
}
// размер борозд: на глинистых откосах 1,1 м, на отсыпке из камня 2,8 м
vec3 lg_rills(vec3 w, vec3 n, float cell) {
	vec2 f = n.xz / max(length(n.xz), 1e-3); vec2 warp = vec2(lf_noise(w.xz / (cell * 2.3)), lf_noise(w.xz / (cell * 2.3) + 8.0)) - 0.5;
	const float LONG = 2.4;      // промоина тянется вдоль откоса, а не рвётся на короткие чёрточки (кадр 135)
	vec3 r = lf_rill(w.xz / (cell * LONG) + warp * 0.40, vec2(-f.y, f.x) * 0.85 * LONG);
	r *= smoothstep(0.30, 0.70, lf_noise(LF_R1 * w.xz / 17.0 + 3.0)) * (0.45 + 0.75 * lf_noise(LF_R2 * w.xz / 4.3)); return vec3(r.x, r.yz / (cell * LONG));      // промоины не сплошной гребёнкой, а участками
}

// Смещение подробного рельефа вблизи камеры (NearRelief), м по нормали: выступы и ниши скалы, куски осыпи, кочки, борозды
#include "res://shaders/work_pads.gdshaderinc"
float lg_relief(vec3 w, vec3 n, vec4 zc, vec2 dmp, float cell) {
	LgZone z = lg_zone(w, n, zc, dmp); float d = 0.0;
	if (z.rock > 0.01) {
		vec2 s = abs(n.x) > abs(n.z) ? vec2(w.z, -w.y - w.z * 0.05) : vec2(w.x, -w.y - w.x * 0.05); float lod = clamp(log2(cell * 4096.0 / 9.0), 0.0, 8.0);
		float k = lg_shat(w); float a = k < 0.98 ? lg_rock_h(ca_a, s / LG_CA, lod) : 0.0, b = k > 0.02 ? lg_rock_h(cb_a, s / LG_CB, lod) : 0.0;
		d += (zc.a < 0.62 ? (mix(a, b, k) - 0.9) * 0.6 : (mix(a, b, k) - 0.45) * 1.15) * z.rock;      // на стенках карьера поверхность утоплена: наружу выходят куски настоящей скалы (CliffKit)
	}
	if (z.rub > 0.3 && z.rock < 0.98) {
		vec2 st = w.xz / 2.7; float lod = clamp(log2(cell * 4096.0 / 2.7), 0.0, 9.0);
		d += (textureLod(dg_rub_a, st, lod).b - 0.42) * 0.16 * (z.rub - 0.3) * (1.0 - z.rock) + (lf_noise(w.xz * 1.1) - 0.5) * 0.16 * z.rub * (1.0 - z.rock);
	}
	if (z.steppe > 0.01) d += lf_hummock(w.xz) * z.steppe;
	float pt = (1.0 - z.steppe) * (1.0 - smoothstep(0.02, 0.4, dmp.x)) * (1.0 - z.rock) * smoothstep(2.0, 7.0, z.sd);      // карьер вне дорог: комья, ямы, кучки после взрыва и ковша
	if (pt > 0.01) pt *= 1.0 - 0.94 * wp_worked(w.xz, w.y);      // площадку забоя планирует бульдозер
	if (pt > 0.01) { float hp = lf_noise(w.xz * 0.42 + 2.0); d += ((hp - 0.5) * 0.62 + (lf_noise(w.xz * 1.25 + 7.0) - 0.5) * 0.30 + (lf_noise(w.xz * 3.1) - 0.5) * 0.12 * hp) * pt; }
	if (z.rill > 0.02) d += lg_rills(w, n, mix(1.3, 2.9, max(1.0 - z.steppe, dmp.x))).x * mix(0.10, 0.17, dmp.x) * z.rill;
	return d * smoothstep(0.4, 2.6, z.sd) * (1.0 - lf_town(w.xz));
}

// Степь: выгоревшая трава и голый грунт по высоте рельефа (трава выше корки грунта), зелень и полынь пятнами, полевые колеи
void lg_steppe(vec3 w, vec2 dx, vec2 dy, float px, vec3 n, float dist, float road, float rill, vec3 vegc, float vegk, sampler2D nz_t, out vec3 c, out vec2 g, out vec3 a) {
	vec2 p = w.xz; float slope = 1.0 - n.y; float bare = lf_trail_bare(p, px);
	float cov = lf_cover(p, road) * clamp(vegk * 1.55, 0.0, 1.0) * (1.0 - bare * 0.95);
	cov *= 1.0 - smoothstep(0.03, 0.17, slope) * (0.55 + 0.35 * smoothstep(-0.2, 0.7, rill));      // на откосах дёрн рвётся, в бороздах его нет
	float l1 = length(dx), l2 = length(dy), gz = clamp(min(l1, l2) / max(max(l1, l2), 1e-6), 0.02, 1.0);      // синус угла взгляда к земле
	float hide = (1.0 - exp(-0.13 * smoothstep(0.02, 0.45, cov) / gz)) * smoothstep(8.0, 45.0, dist) * (1.0 - 0.9 * bare);      // под острым углом просветы голого грунта закрыты стеблями: иначе пятна сжимаются в тёмные полосы (кадр 149)
	cov = mix(cov, max(cov, 0.92), hide);
	DgS G = dg_sample(st_d, st_n, st_a, p / 2.7, dx / 2.7, dy / 2.7, vec2(0.0), 0.0);
	DgS S = dg_sample(dg_dst_d, dg_dst_n, dg_dst_a, p / 2.9, dx / 2.9, dy / 2.9, vec2(0.0), 0.0);
	float stony = smoothstep(0.42, 0.76, lf_noise(p / 13.0 + 31.0) * 0.55 + lf_noise(p / 2.6) * 0.27 + lf_noise(p / 0.75 + 4.0) * 0.18 + smoothstep(0.02, 0.10, slope) * 0.50 + lf_geol(p).x * 0.45);      // на откосах щебнистый грунт почти сплошь
	if (stony > 0.03) {
		DgS P = dg_sample(dg_pad_d, dg_pad_n, dg_pad_a, p / 2.3, dx / 2.3, dy / 2.3, vec2(0.0), 0.0); float k = smoothstep(0.22, 0.78, stony + (P.a.b - 0.5) * 0.6); P.c *= mix(vec3(1.16), vec3(0.74, 0.73, 0.71), lf_geol(p).x); P.a.r = mix(1.0, P.a.r, 0.6);      // светлота — как у мелкозёма рядом
		S.c = mix(S.c * vec3(1.0, 1.10, 1.32), P.c, k); S.g = mix(S.g, P.g, k); S.a = mix(S.a, P.a, k);
	} else S.c *= vec3(1.0, 1.10, 1.32);
	S.c *= mix(vec3(0.80, 0.765, 0.70), vec3(1.10, 1.09, 1.04), smoothstep(0.62, 0.86, lf_noise(p / 55.0 + 17.0)));      // каштановая почва, местами светлые солонцы
	S.c *= 1.0 + bare * 0.18;
	float wd = mix(0.10, 0.58, smoothstep(30.0, 300.0, dist));      // вдали граница мягкая: ровный средний тон вместо ряби
	float k = smoothstep(0.5 - wd, 0.5 + wd, cov + ((G.a.b - 0.5) * 0.55 - (S.a.b - 0.5) * 0.3) * (1.0 - smoothstep(60.0, 300.0, dist)));
	// цвет травостоя: солома, зелень низин, сизая полынь; сезон — veg_color (июнь — 1)
	float gr = lf_green(p) * (0.75 + 0.25 * lf_noise(p / 2.2)), sg = lf_sage(p);
	vec3 hue = mix(vec3(1.02, 1.09, 0.76), vec3(0.76, 1.02, 0.60), gr * 0.55); hue = mix(hue, vec3(0.80, 0.96, 0.98), sg * 0.45);
	vec3 season = lf_season(vegc);
	vec3 gc = G.c * hue * season * mix(0.68, 0.92, smoothstep(16.0, 60.0, dist));      // вблизи грунт затенён стеблями (они отдельной геометрией)
	c = mix(S.c, gc, k); g = mix(S.g * 0.8, G.g * 0.75, k); a = mix(S.a, vec3(mix(1.0, G.a.r, 0.8), 0.97, 0.45 + G.a.b * 0.55), k);
	// крупная неоднородность — видна с отвала: увалы светлее и суше, ложбины темнее
	float far = lf_noise(LF_R2 * p / 330.0 + 2.0) * 0.55 + lf_noise(LF_R1 * p / 97.0 + 6.0) * 0.30 + lf_noise(p / 29.0 + 1.0) * 0.15;
	c *= mix(vec3(0.80, 0.84, 0.80), vec3(1.20, 1.15, 1.10), smoothstep(0.25, 0.75, far));
	// кочки, дернины и тени между ними на среднем расстоянии: на снимках сухой степи разброс светлоты 32…68, а не ровный тон
	float pg = sqrt(max(length(dx) * length(dy), 1e-8)); vec3 tw = (1.0 - smoothstep(vec3(0.10, 0.32, 1.1), vec3(0.34, 1.0, 3.6), vec3(pg))) * smoothstep(12.0, 55.0, dist) * (1.0 - 0.72 * hide);
	float tf = (lf_noise(p / 0.42 + 9.0) - 0.5) * tw.x * 0.95 + (lf_noise(LF_R1 * p / 1.25 + 3.0) - 0.5) * tw.y * 0.24 + (lf_noise(LF_R2 * p / 4.3 + 7.0) - 0.5) * tw.z * 0.16; c *= clamp(1.0 + tf * mix(0.8, 1.15, k), 0.45, 1.5); g += vec2(lf_noise(p / 0.9 + 21.0) - 0.5, lf_noise(p / 0.9 + 57.0) - 0.5) * tw.y * 0.6;
	c = mix(c, vec3(0.30, 0.262, 0.212), 0.42 * exp(-max(road, 0.0) / 9.0) * (1.0 - bare));      // пыль с дороги осела на траве
}

// Скала уступов: две боковые проекции без растяжения, пласты и трещины, осветлённые полки с пылью, следы буровых скважин
void lg_cliff(vec3 w, vec3 wx, vec3 wy, vec3 n, float dist, vec3 zone, sampler2D nz_t, out vec3 c, out vec3 gw, out vec3 a) {
	float ax = n.x * n.x, az = n.z * n.z; float kx = smoothstep(0.42, 0.58, ax / max(ax + az, 1e-4)); float sh = lg_shat(w);
	c = vec3(0.0); gw = vec3(0.0); a = vec3(0.0);
	for (int i = 0; i < 2; i++) {
		float kw = i == 0 ? kx : 1.0 - kx; if (kw < 0.01) continue;
		vec2 s = i == 0 ? vec2(w.z, -w.y - w.z * 0.05) : vec2(w.x, -w.y - w.x * 0.05);
		vec2 dx = i == 0 ? vec2(wx.z, -wx.y) : vec2(wx.x, -wx.y), dy = i == 0 ? vec2(wy.z, -wy.y) : vec2(wy.x, -wy.y);
		DgS A; A.c = vec3(0.2); A.g = vec2(0.0); A.a = vec3(1.0, 1.0, 0.5); DgS B = A;
		if (sh < 0.98) A = lg_rock(ca_d, ca_n, ca_a, s / LG_CA, dx / LG_CA, dy / LG_CA);
		if (sh > 0.02) B = lg_rock(cb_d, cb_n, cb_a, s / LG_CB, dx / LG_CB, dy / LG_CB);
		float k = sh < 0.02 ? 0.0 : (sh > 0.98 ? 1.0 : smoothstep(0.35, 0.65, sh + (B.a.b - A.a.b) * 0.5));
		vec3 cc = mix(A.c, B.c, k); vec2 g = mix(A.g, B.g, k); cc = mix(vec3(dot(cc, vec3(0.3, 0.55, 0.15))), cc, 0.34) * vec3(0.98, 1.0, 0.95);      // розовый мрамор фотоскана → серо-бурый песчаник
		vec2 m = s / 47.0; float lm = dot(textureGrad(ca_d, m, dx / 47.0, dy / 47.0).rgb, vec3(0.333)) / 0.19;      // второй масштаб: крупные блоки и потёки видны издали
		cc *= mix(1.0, clamp(lm, 0.5, 1.5), 0.25 + 0.35 * smoothstep(40.0, 200.0, dist));
		// борозды взрывных скважин Ø 0,2 м через ≈ 5 м — на одних участках целы, на других сколоты
		float sa = s.x / 5.2 + (lf_noise(vec2(floor(s.x / 5.2), 3.0)) - 0.5) * 0.3, jd = abs(fract(sa) - 0.5) * 5.2;
		float gv = (1.0 - smoothstep(0.07, 0.15, jd)) * step(0.45, lf_hash(vec2(floor(sa), floor(w.y / 12.0)))) * smoothstep(0.3, 0.6, lf_noise(vec2(floor(sa) * 7.0, w.y * 0.35))) * smoothstep(-1.0, -5.0, w.y);
		cc *= 1.0 - 0.38 * gv;
		c += cc * kw; a += mix(A.a, B.a, k) * kw; gw += (i == 0 ? vec3(0.0, -g.y, g.x) : vec3(g.x, -g.y, 0.0)) * kw;
	}
	// пласты: мощность 0,8–4 м, пологая волна, прослои аргиллита темнее; тонкие трещины напластования
	float wav = (lf_noise(w.xz / 120.0) - 0.5) * 7.0 + (lf_noise(w.xz / 23.0) - 0.5) * 1.1; float sy = w.y + wav;
	float band = lf_noise(vec2(sy * 0.42, 7.0)) * 0.6 + lf_noise(vec2(sy * 1.35, 3.0)) * 0.4;
	vec3 st = mix(vec3(0.76, 0.765, 0.78), vec3(1.20, 1.17, 1.10), smoothstep(0.28, 0.72, band));
	st *= mix(vec3(0.97, 1.0, 1.03), vec3(1.05, 1.0, 0.91), smoothstep(0.4, 0.75, lf_noise(vec2(sy * 0.23, 19.0))));
	float arg = smoothstep(0.76, 0.84, lf_noise(vec2(sy * 0.55, 41.0))); st = mix(st, vec3(0.42, 0.43, 0.46), arg * 0.75);
	c *= st;
	float zl = max(dot(zone, vec3(0.3, 0.59, 0.11)), 0.03); c *= mix(vec3(1.0), zone / zl, 0.55) * clamp(zl / 0.46, 0.7, 1.4);
	// пыль и мелочь на полках, тёмные ниши
	vec3 nr = normalize(n - (gw - n * dot(gw, n))); float led = smoothstep(0.35, 0.85, nr.y + (0.5 - a.b) * 0.25);
	c = mix(c, vec3(0.30, 0.258, 0.208) * (0.75 + 0.5 * a.b), led * 0.6); c *= mix(0.55, 1.0, smoothstep(0.05, 0.7, a.r)) * mix(1.0, 1.22, smoothstep(120.0, 400.0, dist));      // вдали тёмные трещины усредняются — возвращаем светлоту
}

#include "res://shaders/land_blocks.gdshaderinc"
// Сборка: степь ↔ щебень ↔ скала по высоте рельефа. nrm — нормаль в мире, rkw — доля скалы
void land_surface(vec3 w, vec3 wx, vec3 wy, vec3 n, vec3 vw, float dist, vec4 zc, vec2 dmp, float tk, sampler2D nz_t, vec3 vegc, float vegk,
		out vec3 alb, out vec3 nrm, out float rough, out float ao, out float hgt, out float rkw) {
	LgZone z = lg_zone(w, n, zc, dmp); rkw = z.rock; vec3 er = vec3(0.0);
	float lx = length(wx), ly = length(wy), lim = (dg_taps > 1 ? 1000.0 : dg_aniso) * length(cross(wx, wy)) / max(max(lx, ly), 1e-6);
	vec3 qx = wx * min(0.72, lim / max(lx, 1e-6)), qy = wy * min(0.72, lim / max(ly, 1e-6)); float pxb = sqrt(max(length(cross(wx, wy)), 1e-8)), inm = 1.0 - smoothstep(985.0, 998.0, max(abs(w.x), abs(w.z)));      // выборка чуть резче обычной
	if (z.rill > 0.02 && dist < 420.0) er = lg_rills(w, n, mix(1.3, 2.9, max(1.0 - z.steppe, dmp.x))) * (1.0 - smoothstep(90.0, 420.0, dist)) * z.rill;
	alb = vec3(0.2); nrm = n; rough = 0.95; ao = 1.0; hgt = 0.5; float have = 0.0;
	if (z.steppe < 0.99 && z.rock < 0.99) { dump_ground(w, wx, wy, n, vw, dist, z.rub, tk, z.zone, nz_t, alb, nrm, rough, ao, hgt); have = 1.0; }
	if (z.steppe > 0.01 && z.rock < 0.99) {
		vec3 c, a; vec2 g; lg_steppe(w, qx.xz, qy.xz, min(max(length(wx.xz), length(wy.xz)), 12.0), n, dist, z.sd, er.x, vegc, vegk, nz_t, c, g, a);
		c *= mix(1.0, 0.86, tk); g *= 1.0 - smoothstep(70.0, 240.0, dist) * 0.75; vec3 gw = vec3(g.x, 0.0, g.y); vec3 ns = normalize(n - (gw - n * dot(gw, n)));
		float k = have < 0.5 ? 1.0 : smoothstep(0.32, 0.68, z.steppe + (a.b - hgt) * 0.4);
		alb = mix(alb, c * mix(0.62, 1.0, smoothstep(0.0, 0.7, a.r)), k); nrm = normalize(mix(nrm, ns, k)); rough = mix(rough, 0.96, k); ao = mix(ao, a.r, k); hgt = mix(hgt, a.b, k); have = 1.0;
	}
	if (z.rill > 0.02) {      // борозды размыва: промытое дно темнее, гребни сухие
		float kk = z.rill * (1.0 - z.rock); alb *= mix(1.0, 0.90 + 0.10 * smoothstep(-0.8, 0.5, er.x) + 0.05 * er.x, kk);
		vec3 gw = vec3(er.y, 0.0, er.z) * mix(0.06, 0.075, dmp.x); nrm = normalize(nrm - (gw - n * dot(gw, n)));
	}
	if (z.rock > 0.01) {
		vec3 c, a, gw; lg_cliff(w, qx, qy, n, dist, zc.a > 0.9 ? vec3(0.56, 0.47, 0.36) : zc.rgb, nz_t, c, gw, a); gw *= 1.0 - smoothstep(120.0, 500.0, dist) * 0.5;
		vec3 ns = normalize(n - (gw - n * dot(gw, n))); float k = have < 0.5 ? 1.0 : smoothstep(0.34, 0.66, z.rock + (a.b - hgt) * 0.45);
		float tn; vec2 tl; bool ex = abs(n.x) > abs(n.z); vec3 al = normalize(vec3(-n.z, 0.0, n.x) + vec3(1e-5)); lb_rock(vec2(ex ? w.z : w.x, -w.y + (lf_noise(w.xz / 120.0) - 0.5) * 7.0), pxb, tn, tl); c *= tn; ns = normalize(ns + (al * tl.x + vec3(0.0, 1.0, 0.0) * tl.y) * 0.75);
		if (zc.a < 0.62) c = mix(vec3(dot(c, vec3(0.33))), c, 0.55) * vec3(0.70, 0.66, 0.62);      // щели между кусками скалы — в тени и того же тона
		alb = mix(alb, c, k); nrm = normalize(mix(nrm, ns, k)); rough = mix(rough, 0.86 + 0.14 * a.g, k); ao = mix(ao, a.r, k); hgt = mix(hgt, a.b, k);
	}
	float rbk = (1.0 - z.rock) * smoothstep(1.5, 4.0, z.sd) * mix(1.0, 0.35 * lf_geol(w.xz).x, z.steppe);
	if (rbk > 0.03) { float tn; vec2 tl; lb_rubble(w.xz, pxb, clamp(z.rub * 0.85 + 0.12, 0.0, 0.92), tn, tl); alb *= mix(1.0, tn, rbk); nrm = normalize(nrm + vec3(tl.x, 0.0, tl.y) * rbk * 0.9); }
	alb *= mix(1.0, lb_cavity(w.xz, lf_height(w.xz)), inm * mix(1.0, 0.45, z.steppe));
	alb = clamp(alb, vec3(0.015), vec3(0.62));
}

// Свет солнца, отражённый от освещённой земли: теневые откосы, стенки уступов и валы не проваливаются в синеву. k — доля солнца (день, облачность)
// Рассеянный свет ясного неба на открытой земле: тень самосвала или куста в степи освещает весь небосвод, она синеватая, а не чёрная (в городке небо закрыто домами — там не добавляется)
vec3 lg_sky(vec3 alb, vec3 n, float ao, float k) { return alb * vec3(0.200, 0.232, 0.290) * (0.55 + 0.45 * n.y) * mix(0.45, 1.0, ao) * k; }
vec3 lg_bounce(vec3 alb, vec3 n, float ao, float k) { return alb * vec3(0.27, 0.235, 0.195) * (0.12 + 0.88 * clamp(1.0 - n.y, 0.0, 1.0)) * mix(0.6, 1.0, ao) * k; }
