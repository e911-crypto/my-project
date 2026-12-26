// Грунт и порода отвала: три фотоскана CC0 (укатанный щебенистый грунт, взорванная порода, пыль/глина) — цвет, нормали, AO/шероховатость/высота.
// 1) повтор плитки разрушен шестиугольной сеткой (M. Mikkelsen, «Practical Real-Time Hex-Tiling», 2022): у каждой ячейки свой поворот и сдвиг,
//    стык ячеек идёт по рельефу камней; 2) материалы смешиваются по высоте: пыль лежит между камнями, камень выступает из грунта;
// 3) вблизи рельеф даёт смещение по лучу взгляда (POM, до 14 м); 4) крупная вариация тона: сухое, сырое, запылённое.
// Все фото приведены к средней яркости 0,20 (линейно) — цвет поверхности задаётся породой, рисунок и оттенок камней — из фото.
#include "res://shaders/soil_field.gdshaderinc"
uniform sampler2D dg_pad_d : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D dg_pad_n : hint_normal, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D dg_pad_a : filter_linear_mipmap_anisotropic, repeat_enable;      // R — AO, G — шероховатость, B — высота
uniform sampler2D dg_rub_d : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D dg_rub_n : hint_normal, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D dg_rub_a : filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D dg_dst_d : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D dg_dst_n : hint_normal, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D dg_dst_a : filter_linear_mipmap_anisotropic, repeat_enable;

// место разгрузки (DumpSite), 0,125 м: R — рельеф следа (0,5 — ровно, ниже — отпечаток грунтозацепа, выше — выдавленный край), G — накатка;
// вторая карта — затенение грунта под обломками
uniform sampler2D dg_site : filter_linear_mipmap, repeat_disable, hint_default_black;
uniform sampler2D dg_occ : filter_linear_mipmap, repeat_disable, hint_default_black;
uniform float dg_aniso = 1000.0;      // предел вытянутости выборки: на видеокарте не ограничен (работает анизотропная фильтрация), в программном рендере — 4
uniform vec4 dg_box = vec4(1e9, 1e9, 1.0, 1.0);      // x0, z0, 1/ширина, 1/глубина

vec2 dg_h2(vec2 p) { vec3 q = fract(vec3(p.xyx) * vec3(0.1031, 0.1030, 0.0973)); q += dot(q, q.yzx + 33.33); return fract((q.xx + q.yz) * q.zy); }

// Отпечаток точки экрана на текстуре под скользящим взглядом вытянут. Видеокарта фильтрует его сама (анизотропия), программный рендер — нет: рисунок тянется полосами.
// dg_taps > 1 — пробы вдоль длинной оси прямо здесь (GroundMaps.bind ставит 1 на видеокарте). M — длинная ось, m — короткая, ответ — число проб.
uniform int dg_taps = 6;
int dg_foot(vec2 dx, vec2 dy, out vec2 M, out vec2 m) {
	M = dx; m = dy; if (dg_taps <= 1) return 1;
	if (dot(dy, dy) > dot(dx, dx)) M = dy;
	float L = max(length(M), 1e-9), s = max(abs(dx.x * dy.y - dx.y * dy.x) / L, L * 0.02); m = vec2(-M.y, M.x) / L * s; return clamp(int(ceil(L / s * 0.75)), 1, dg_taps);
}
vec4 dg_tap(sampler2D t, vec2 uv, vec2 M, vec2 m, int n) {
	if (n == 1) return textureGrad(t, uv, M, m);
	vec4 s = vec4(0.0); vec2 d = M / float(n); uv -= M * (0.5 - 0.5 / float(n)); for (int j = 0; j < n; j++) { s += textureGrad(t, uv, d, m); uv += d; }
	return s / float(n);
}

struct DgS { vec3 c; vec2 g; vec3 a; };      // цвет, уклон рельефа (dh/dx, dh/dz), AO/шероховатость/высота

// Выборка набора: st — координаты в плитках, cell — размер ячейки сетки в плитках, vt — взгляд (xz/y), par — глубина рельефа в плитках (0 — без смещения)
DgS dg_sample(sampler2D td, sampler2D tn, sampler2D ta, vec2 st, vec2 dx, vec2 dy, vec2 vt, float par) {
	vec2 g = st * 1.55; g = vec2(g.x - 0.57735027 * g.y, 1.15470054 * g.y);
	vec2 b = floor(g); vec3 t = vec3(fract(g), 0.0); t.z = 1.0 - t.x - t.y;
	float s = step(0.0, -t.z), s2 = 2.0 * s - 1.0;
	vec3 w = vec3(-t.z * s2, s - t.y * s2, s - t.x * s2);
	w = w * w * w; w /= (w.x + w.y + w.z);
	DgS o; o.c = vec3(0.0); o.g = vec2(0.0); o.a = vec3(0.0); float sum = 0.0; vec2 fM, fm; int nt = dg_foot(dx, dy, fM, fm);
	for (int i = 0; i < 3; i++) {
		float wi = i == 0 ? w.x : (i == 1 ? w.y : w.z);
		if (wi < 0.04) continue;                                        // почти всегда работает одна-две выборки из трёх
		vec2 v = b + (i == 0 ? vec2(s, s) : (i == 1 ? vec2(s, 1.0 - s) : vec2(1.0 - s, s)));
		vec2 h = dg_h2(v + 17.0); float an = h.x * 6.2831853; float ca = cos(an), sa = sin(an);
		mat2 R = mat2(vec2(ca, sa), vec2(-sa, ca));
		vec2 uv = R * st + h * 7.13; vec2 tM = R * fM, tm = R * fm, ddx = tM / float(nt), ddy = tm;
		if (par > 0.0) {                                                // смещение по лучу: 12 шагов и уточнение
			vec2 dv = R * vt * par * 0.0833; float lp = 0.0, dp = 1.0 - textureGrad(ta, uv, ddx, ddy).b; float l = 0.0;
			for (int k = 0; k < 12; k++) {
				if (l >= dp) break;
				lp = l - dp; l += 0.0833; uv -= dv; dp = 1.0 - textureGrad(ta, uv, ddx, ddy).b;
			}
			if (l > 0.0) {      // точка входа — делением пополам: одна линейная прикидка на отвесной грани камня давала ступеньки полосками (кадр 154)
				vec2 u0 = uv + dv; float h0 = l - 0.0833, e0 = -lp, e1 = l - dp;
				for (int k = 0; k < 4; k++) { vec2 um = (u0 + uv) * 0.5; float hm = (h0 + l) * 0.5, em = hm - 1.0 + textureGrad(ta, um, ddx, ddy).b; if (em >= 0.0) { uv = um; l = hm; e1 = em; } else { u0 = um; h0 = hm; e0 = -em; } }
				uv = mix(uv, u0, clamp(e1 / max(e1 + e0, 1e-4), 0.0, 1.0));
			}
		}
		vec3 a = dg_tap(ta, uv, tM, tm, nt).rgb; vec2 n = dg_tap(tn, uv, tM, tm, nt).rg * 2.0 - 1.0;
		float k = wi * (0.12 + a.b * a.b);                              // на стыке ячеек виден тот камень, который выше
		float nz = sqrt(max(1.0 - dot(n, n), 0.06));
		o.c += dg_tap(td, uv, tM, tm, nt).rgb * k; o.a += a * k; o.g += (vec2(-n.x, n.y) / nz) * R * k; sum += k;     // v * R — обратный поворот
	}
	o.c /= sum; o.g /= sum; o.a /= sum; return o;
}

// Поверхность отвала. rub — доля рыхлой породы (вал, откос, навал), tk — накатка колёс, zone — цвет породы участка, w — точка мира,
// wx, wy — её производные по экрану (берутся вне ветвления), n — нормаль сетки, dist — до камеры. Результат: альбедо, нормаль рельефа (мир), шероховатость, AO, высота рельефа.
void dump_ground(vec3 w, vec3 wx, vec3 wy, vec3 n, vec3 view_w, float dist, float rub, float tk, vec3 zone, sampler2D nz_t,
		out vec3 alb, out vec3 nrm, out float rough, out float ao, out float hgt) {
	float lx = length(wx), ly = length(wy), lim = (dg_taps > 1 ? 1000.0 : dg_aniso) * length(cross(wx, wy)) / max(max(lx, ly), 1e-6);
	wx *= min(1.0, lim / max(lx, 1e-6)); wy *= min(1.0, lim / max(ly, 1e-6));
	float nb = textureGrad(nz_t, w.xz * 0.0063 + vec2(0.21, 0.47), wx.xz * 0.0063, wy.xz * 0.0063).r;       // участки 10–20 м
	float nm = textureGrad(nz_t, w.xz * 0.027 + vec2(0.63, 0.18), wx.xz * 0.027, wy.xz * 0.027).r;        // пятна 2–5 м
	float ns = textureGrad(nz_t, w.xz * 0.17 + vec2(0.05, 0.71), wx.xz * 0.17, wy.xz * 0.17).r;         // мелкая рвань кромок
	float near = 1.0 - smoothstep(8.0, 14.0, dist);
	// Рисунок ложится по плоскости самого откоса: 8 сторон света × 3 уклона (0°, 38°, 70°), вытяжка не больше 1,08; границы рваные по шуму.
	// Прежде до 43° рисунок клался сверху, круче — сбоку: на валах щебень тянулся чешуёй (кадр 151)
	float ny = n.y + (ns - 0.5) * 0.08, tilt = ny > 0.89 ? 0.0 : (ny > 0.59 ? 0.663 : 1.222); vec3 pT = vec3(1.0, 0.0, 0.0), pB = vec3(0.0, 0.0, 1.0);
	if (tilt > 0.0) {
		float az = floor(atan(n.z, n.x) / 0.78539816 + 0.5 + (ns - 0.5) * 0.5) * 0.78539816, ca = cos(az), sa = sin(az), ct = cos(tilt);
		pT = vec3(-sa, 0.0, ca); pB = vec3(ca * ct, -sin(tilt), sa * ct); if (tilt > 1.0) near = 0.0;
	}
	vec2 vt = vec2(dot(view_w, pT), dot(view_w, pB)) / max(dot(view_w, n), 0.25) - vec2(dot(n, pT), dot(n, pB)); vt *= min(1.0, 1.9 / max(length(vt), 1e-3));      // сдвиг луча вдоль поверхности на единицу глубины
	vec2 p = vec2(dot(w, pT), dot(w, pB)), dx = vec2(dot(wx, pT), dot(wx, pB)), dy = vec2(dot(wy, pT), dot(wy, pB));
	// следы шин на месте разгрузки: уклон отпечатка и накатка
	vec2 rut = vec2(0.0); float occ = 0.0, lug = 0.0; vec2 sp = (w.xz - dg_box.xy) * dg_box.zw;
	if (sp.x > 0.0 && sp.y > 0.0 && sp.x < 1.0 && sp.y < 1.0) {
		vec2 sx = wx.xz * dg_box.zw, sy = wy.xz * dg_box.zw; const float q = 0.07;
		vec2 m0 = textureGrad(dg_site, sp, sx, sy).rg; tk = max(tk * 0.3, m0.g);
		rut = vec2(textureGrad(dg_site, sp + vec2(q, 0.0) * dg_box.zw, sx, sy).r - textureGrad(dg_site, sp - vec2(q, 0.0) * dg_box.zw, sx, sy).r,
			textureGrad(dg_site, sp + vec2(0.0, q) * dg_box.zw, sx, sy).r - textureGrad(dg_site, sp - vec2(0.0, q) * dg_box.zw, sx, sy).r) / (2.0 * q) * 0.19;
		lug = clamp((0.5 - m0.r) * 2.4, 0.0, 1.0);
		occ = textureGrad(dg_occ, sp, sx, sy).r;
	}
	SoilPt sq = sf_point(w.xz, sqrt(max(length(cross(wx, wy)), 1e-12)));      // живой грунт: колея, валик, отпечаток протектора
	rut += sq.g; lug = max(lug, sq.lug * 0.8); tk = max(tk, sq.pack * 0.9); rub = clamp(rub * (1.0 - sq.pack * 0.7) + sq.loose * 0.25, 0.0, 1.0);
	// доли материалов: камни вкраплены в грунт повсюду (видны только верхушки), гнёздами — гуще; пыль — полосами и по колеям
	float r = clamp(max(rub, 0.24 + smoothstep(0.5, 0.8, nm * 0.6 + ns * 0.4) * 0.42) - tk * 0.3, 0.0, 1.0);
	float d = clamp(smoothstep(0.4, 0.75, nb * 0.6 + nm * 0.4) * 0.5 * (1.0 - rub * 0.8) + tk * 0.42 + (ns - 0.5) * 0.3, 0.0, 1.0);
	float prx = near * (1.0 - tk * 0.7) * smoothstep(0.08, 0.4, dot(view_w, n));      // под скользящим взглядом смещение тянет рисунок — гасим
	DgS A = dg_sample(dg_pad_d, dg_pad_n, dg_pad_a, p / 2.3, dx / 2.3, dy / 2.3, vt, prx * 0.016);
	vec3 c = A.c; vec2 g = A.g; vec3 a = A.a; a.r = mix(1.0, a.r, 0.7);
	if (r > 0.02) {
		DgS B = dg_sample(dg_rub_d, dg_rub_n, dg_rub_a, p / 2.7, dx / 2.7, dy / 2.7, vt, prx * 0.028);
		float k = smoothstep(0.46, 0.54, r + (B.a.b - 0.5) * 0.70 - (a.b - 0.5) * 0.30);
		c = mix(c, B.c * mix(vec3(0.84, 0.865, 0.9), vec3(0.95, 0.965, 0.98), rub), k); g = mix(g, B.g, k); a = mix(a, vec3(B.a.rg, 0.35 + B.a.b * 0.65), k);
	}
	// пыль и мелочь: ложится в углубления, на накатке — сплошь
	DgS D = dg_sample(dg_dst_d, dg_dst_n, dg_dst_a, p / 2.1, dx / 2.1, dy / 2.1, vt, 0.0);
	float kd = smoothstep(0.43, 0.57, d + (0.42 - a.b) * 0.95 + (D.a.b - 0.5) * 0.3);
	vec3 dust_c = D.c * vec3(1.0, 1.17, 1.6);                              // фото охристое: пыль вскрыши светлее и серее
	c = mix(c, dust_c, kd * 0.8); g = mix(g, D.g * 0.7, kd * 0.8); a = mix(a, vec3(mix(1.0, D.a.r, 0.7), 0.97, max(a.b, 0.3)), kd * 0.85);
	// второй масштаб: вблизи — зерно (песчинки, крошка), дальше 15 м — комья и неровности в метры
	float mic = 1.0 - smoothstep(2.5, 6.0, dist);
	if (mic > 0.0) {
		mat2 M = mat2(vec2(0.8, 0.6), vec2(-0.6, 0.8)) * 2.9;
		vec3 md = textureGrad(dg_dst_d, M * p, M * dx, M * dy).rgb; vec2 mn = textureGrad(dg_dst_n, M * p, M * dx, M * dy).rg * 2.0 - 1.0;
		c *= mix(1.0, dot(md, vec3(0.333)) / 0.19, 0.4 * mic); g += (vec2(-mn.x, mn.y) * M) * 0.12 * mic;
	}
	float mac = smoothstep(12.0, 45.0, dist);
	if (mac > 0.0) {
		mat2 M = mat2(vec2(0.6, -0.8), vec2(0.8, 0.6)) / 11.3;             // откос и навал — глыбы 0,5–1,2 м, площадка — слабая неоднородность
		if (rub > 0.3) {
			float ml = dot(textureGrad(dg_rub_d, M * p, M * dx, M * dy).rgb, vec3(0.333)) / 0.196; vec2 mn = textureGrad(dg_rub_n, M * p, M * dx, M * dy).rg * 2.0 - 1.0;
			c *= mix(1.0, clamp(ml, 0.45, 1.5), 0.55 * mac * rub); g = mix(g, (vec2(-mn.x, mn.y) * M) * 11.3, 0.45 * mac * rub);
		} else c *= mix(1.0, clamp(dot(textureGrad(dg_pad_d, M * p, M * dx, M * dy).rgb, vec3(0.333)) / 0.19, 0.6, 1.4), 0.16 * mac);
	}
	// тон: порода участка (серая, бурая, тёмная), сырые и сухие места, пыль
	float zl = max(dot(zone, vec3(0.3, 0.59, 0.11)), 0.05); vec3 hue = mix(vec3(1.02, 0.995, 0.94), zone / zl, 0.32 + 0.3 * rub);
	c *= hue * mix(mix(0.92, 0.72, rub), mix(1.06, 1.22, rub), clamp(zl * 3.6 - 1.2, 0.0, 1.0));      // откосы — полосами вдоль линии падения (каждая разгрузка — своя порода)
	c *= mix(vec3(0.91, 0.92, 0.94), vec3(1.07, 1.055, 1.03), smoothstep(0.28, 0.72, nb));
	// непросохшие места: в низинах рельефа, кромка рваная по зерну грунта
	float damp = smoothstep(0.62, 0.72, 1.0 - nb + (0.5 - a.b) * 0.16 + (ns - 0.5) * 0.12) * (1.0 - kd * 0.6) * (1.0 - tk * 0.5) * (1.0 - rub * 0.85) * (1.0 - 0.55 * smoothstep(15.0, 60.0, dist));
	c *= mix(1.0, 0.8, damp);
	c *= mix(vec3(1.0), vec3(0.93, 0.92, 0.91), tk) * (1.0 - lug * 0.16);                       // уплотнённый накат чуть темнее россыпи
	c *= mix(0.72, 1.0, smoothstep(0.0, 0.65, a.r));                       // углубления между камнями темнее
	// мягкие неровности 0,6–2 м (следы ножа, осадка) — уклон по шуму
	float e = 0.35; float b0 = textureGrad(nz_t, w.xz * 0.052, wx.xz * 0.052, wy.xz * 0.052).r, bx = textureGrad(nz_t, (w.xz + vec2(e, 0.0)) * 0.052, wx.xz * 0.052, wy.xz * 0.052).r, bz = textureGrad(nz_t, (w.xz + vec2(0.0, e)) * 0.052, wx.xz * 0.052, wy.xz * 0.052).r;
	vec2 und = vec2(bx - b0, bz - b0) / e * 0.13 * (1.0 - smoothstep(60.0, 200.0, dist));
	g = g * mix(1.0, 0.6, tk) * (1.0 - smoothstep(80.0, 260.0, dist) * 0.6); vec2 gp = und + rut;
	vec3 gw = pT * g.x + pB * g.y + vec3(gp.x, 0.0, gp.y);
	nrm = normalize(n - (gw - n * dot(gw, n)));
	alb = clamp(c, vec3(0.015), vec3(0.62)); rough = clamp(0.86 + 0.14 * a.g - damp * 0.05, 0.85, 1.0); ao = a.r * (1.0 - occ * 0.75); hgt = a.b; alb *= 1.0 - occ * 0.5;
}
