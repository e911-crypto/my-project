#ifndef RAY_TRACE_INC
#define RAY_TRACE_INC
// Трассировка лучей по геометрии мира (данные — scripts/world/ray_scene.gd). Луч идёт в настоящие треугольники: здания, деревья, машины, технику, ограды — в том числе то, чего нет в кадре;
// рельеф — по карте высот. В точке попадания свет считается заново: Солнце со своим лучом тени, небо, лампы. Блестящая поверхность отражает дальше (второй отскок).
global uniform sampler2D rt_node : repeat_disable, filter_nearest;      // узлы дерева: 4 точки на узел — коробки двух потомков
global uniform sampler2D rt_tri : repeat_disable, filter_nearest;       // треугольник: вершина и два ребра
global uniform sampler2D rt_att : repeat_disable, filter_nearest;       // по вершинам: развёртка, нормаль, цвет
global uniform sampler2D rt_ins : repeat_disable, filter_nearest;       // экземпляры: обратное преобразование, корень дерева, материалы
global uniform sampler2D rt_mat : repeat_disable, filter_nearest;
global uniform sampler2D rt_dyn : repeat_disable, filter_nearest;       // подвижная техника
global uniform sampler2D rt_lmp : repeat_disable, filter_nearest;       // лампы и фары
global uniform sampler2DArray rt_tex : repeat_enable, filter_linear_mipmap;
global uniform sampler2D rt_hgt : repeat_disable, filter_linear;
global uniform sampler2D rt_col : repeat_disable, filter_linear;
global uniform vec4 rt_a;       // включено; корень дерева сцены; число подвижных; число ламп
global uniform vec4 rt_sun;     // к Солнцу; снег на поверхностях
global uniform vec4 rt_sunc;    // цвет Солнца; w — качество рассеянного света (доля от 8 лучей)
global uniform vec4 rt_up;      // свет неба на горизонтальную площадку
global uniform vec4 rt_dn;      // свет от земли снизу
global uniform vec4 rt_hz;      // небо у горизонта
vec4 rtf(sampler2D s, int i) { return texelFetch(s, ivec2(i & 4095, i >> 12), 0); }
vec4 rt_attr(int tri, vec2 b, out vec3 n, out vec3 vc) {      // развёртка в xy; нормаль; цвет вершины
	vec4 A = rtf(rt_att, tri * 3), B = rtf(rt_att, tri * 3 + 1), C = rtf(rt_att, tri * 3 + 2); float w = 1.0 - b.x - b.y; n = vec3(0.0); vc = vec3(0.0);
	for (int k = 0; k < 3; k++) {
		vec4 q = k == 0 ? A : (k == 1 ? B : C); float m = k == 0 ? w : (k == 1 ? b.x : b.y); vec2 e = vec2(floor(q.z / 4096.0), mod(q.z, 4096.0)) / 4095.0 * 2.0 - 1.0; vec3 v = vec3(e, 1.0 - abs(e.x) - abs(e.y)); float s = max(-v.z, 0.0); v.x += v.x >= 0.0 ? -s : s; v.y += v.y >= 0.0 ? -s : s;
		n += normalize(v) * m; vc += vec3(floor(q.w / 65536.0), floor(mod(q.w, 65536.0) / 256.0), mod(q.w, 256.0)) / 255.0 * m;
	}
	return vec4(A.xy * w + B.xy * b.x + C.xy * b.y, 0.0, 0.0);
}
vec3 rt_inv(vec3 d) { return 1.0 / vec3(abs(d.x) < 1e-7 ? 1e-7 : d.x, abs(d.y) < 1e-7 ? 1e-7 : d.y, abs(d.z) < 1e-7 ? 1e-7 : d.z); }
// Обход: один цикл и один стек на оба этажа дерева (сцена → сетка) — так шейдер собирается быстро и на видеокарте не расходится по веткам.
// any — луч к Солнцу, достаточно первого попадания. Возврат: расстояние или −1; tri, uv, материал и строки преобразования — в выходных.
float rt_cast(vec3 wo, vec3 wd, float tm, bool any, out int tri, out vec2 hb, out int mat_, out vec3 r0, out vec3 r1, out vec3 r2) {
	const int END = 0x7fffffff; int st[44]; int sp = 0, cur = int(rt_a.y), di = 0, mb = 0; bool top = true, got = false; vec3 o = wo, d = wd, iv = rt_inv(wd), a0 = vec3(1, 0, 0), a1 = vec3(0, 1, 0), a2 = vec3(0, 0, 1); tri = -1; hb = vec2(0.0); mat_ = 0; r0 = a0; r1 = a1; r2 = a2;
	for (int it = 0; it < 700; it++) {
		int ins = -1; bool pop = false;
		if (cur == END) { pop = true; }
		else if (cur >= 0) {
			int n = cur * 4; vec4 a = rtf(rt_node, n), b = rtf(rt_node, n + 1), c = rtf(rt_node, n + 2), e = rtf(rt_node, n + 3); vec3 p = (a.xyz - o) * iv, r = (b.xyz - o) * iv, lo = min(p, r), hi = max(p, r);
			float x0 = max(max(lo.x, lo.y), max(lo.z, 0.0)), x1 = min(min(hi.x, hi.y), min(hi.z, tm)); p = (c.xyz - o) * iv; r = (e.xyz - o) * iv; lo = min(p, r); hi = max(p, r); float y0 = max(max(lo.x, lo.y), max(lo.z, 0.0)), y1 = min(min(hi.x, hi.y), min(hi.z, tm));
			int L = b.w > 0.5 ? -(int(a.w) * 8 + int(b.w)) - 1 : int(a.w), G = e.w > 0.5 ? -(int(c.w) * 8 + int(e.w)) - 1 : int(c.w); bool l = x0 <= x1, g = y0 <= y1;
			if (l && g) { bool nr = x0 <= y0; cur = nr ? L : G; if (sp < 44) { st[sp] = nr ? G : L; sp++; } } else if (l) cur = L; else if (g) cur = G; else pop = true;
		} else {
			int q = -cur - 1, first = q >> 3, cnt = q & 7;
			if (top) ins = first * 4;
			else {
				for (int i = first; i < first + cnt; i++) {
					vec4 V = rtf(rt_tri, i * 3); vec3 e1 = rtf(rt_tri, i * 3 + 1).xyz, e2 = rtf(rt_tri, i * 3 + 2).xyz, p = cross(d, e2); float det = dot(e1, p); if (abs(det) < 1e-12) continue;
					float f = 1.0 / det; vec3 s = o - V.xyz; float u = dot(s, p) * f; if (u < 0.0 || u > 1.0) continue; vec3 w = cross(s, e1); float v = dot(d, w) * f; if (v < 0.0 || u + v > 1.0) continue; float t = dot(e2, w) * f;
					if (t < 1e-4 || t >= tm || (det > 0.0 && t < 0.15)) continue;                                  // det > 0 вблизи — луч вышел из-под собственной упрощённой оболочки
					int fl = int(V.w) >> 6; if (any && (fl & 2) != 0) continue;                                    // стекло солнце не загораживает
					if ((fl & 1) != 0) { vec2 A = rtf(rt_att, i * 3).xy, B = rtf(rt_att, i * 3 + 1).xy, C = rtf(rt_att, i * 3 + 2).xy; float ly = rtf(rt_mat, (mb + (int(V.w) & 63)) * 3).w; if (ly >= 0.0 && textureLod(rt_tex, vec3(A * (1.0 - u - v) + B * u + C * v, ly), 1.0).a < 0.45) continue; }
					tm = t; got = true; tri = i; hb = vec2(u, v); mat_ = mb + (int(V.w) & 63); r0 = a0; r1 = a1; r2 = a2;
				}
				if (any && got) return tm;
				pop = true;
			}
		}
		if (pop) {
			if (sp > 0 && cur != END) { sp--; cur = st[sp]; if (cur != END) continue; }
			if (cur == END && !top) { top = true; o = wo; d = wd; iv = rt_inv(d); if (sp > 0) { sp--; cur = st[sp]; continue; } }
			// сцена пройдена — подвижная техника
			cur = END; if (di >= int(rt_a.z)) break;
			vec4 a = texelFetch(rt_dyn, ivec2(0, di), 0), b = texelFetch(rt_dyn, ivec2(1, di), 0); vec3 p = (a.xyz - o) * iv, r = (b.xyz - o) * iv, lo = min(p, r), hi = max(p, r); di++; if (max(max(lo.x, lo.y), max(lo.z, 0.0)) > min(min(hi.x, hi.y), min(hi.z, tm))) continue;
			ins = -1 - di;
		}
		if (ins != -1) {
			vec4 A, B, C; int root;
			if (ins >= 0) { A = rtf(rt_ins, ins); B = rtf(rt_ins, ins + 1); C = rtf(rt_ins, ins + 2); vec4 J = rtf(rt_ins, ins + 3); root = int(J.x); mb = int(J.y); }
			else { int k = -ins - 2; A = texelFetch(rt_dyn, ivec2(2, k), 0); B = texelFetch(rt_dyn, ivec2(3, k), 0); C = texelFetch(rt_dyn, ivec2(4, k), 0); root = int(texelFetch(rt_dyn, ivec2(0, k), 0).w); mb = int(texelFetch(rt_dyn, ivec2(1, k), 0).w); }
			o = vec3(dot(A.xyz, wo) + A.w, dot(B.xyz, wo) + B.w, dot(C.xyz, wo) + C.w); d = vec3(dot(A.xyz, wd), dot(B.xyz, wd), dot(C.xyz, wd)); iv = rt_inv(d); a0 = A.xyz; a1 = B.xyz; a2 = C.xyz; top = false; if (sp < 44) { st[sp] = END; sp++; } cur = root;
		}
	}
	return got ? tm : -1.0;
}
float rt_ground(vec2 p) { return textureLod(rt_hgt, (p * 0.5 + 500.5) / 1001.0, 0.0).r; }
float rt_land(vec3 o, vec3 d, float tm) {      // рельеф; −1 — мимо
	float t = 0.25, pt = 0.0; if (d.y > 0.35) tm = min(tm, 260.0);
	for (int i = 0; i < 56; i++) {
		vec3 p = o + d * t; if (t > tm || abs(p.x) > 998.0 || abs(p.z) > 998.0) return -1.0; float h = p.y - rt_ground(p.xz);
		if (h < 0.0) { float a = pt, b = t; for (int k = 0; k < 6; k++) { float m = (a + b) * 0.5; vec3 q = o + d * m; if (q.y < rt_ground(q.xz)) b = m; else a = m; } return b; }
		pt = t; t += max(h * 0.55, 0.10 + t * 0.05);
	}
	return -1.0;
}
vec3 rt_sky(vec3 d) { return mix(rt_hz.rgb, rt_up.rgb * 0.75, clamp(pow(max(d.y, 0.0), 0.55), 0.0, 1.0)) * smoothstep(-0.25, 0.02, d.y) + rt_dn.rgb * (1.0 - smoothstep(-0.25, 0.02, d.y)); }
vec3 rt_lamps(vec3 p, vec3 n) {
	vec3 L = vec3(0.0);
	for (int i = 0; i < int(rt_a.w); i++) {
		vec4 a = texelFetch(rt_lmp, ivec2(0, i), 0), b = texelFetch(rt_lmp, ivec2(1, i), 0), e = texelFetch(rt_lmp, ivec2(2, i), 0); vec3 v = a.xyz - p; float q = length(v); if (q > a.w) continue; v /= q; float k = max(dot(n, v), 0.0); if (k <= 0.0) continue;
		float nd = q / a.w; nd *= nd; nd *= nd; nd = max(1.0 - nd, 0.0); k *= nd * nd * pow(max(q, 0.1), -b.w); if (e.w > -1.0) k *= smoothstep(e.w, mix(e.w, 1.0, 0.35), dot(-v, e.xyz)); L += b.rgb * k;
	}
	return L;
}
// Отражённый свет вдоль луча. o — точка, n — её нормаль, d — направление. a = 0 — луч ушёл в небо (его берут из карты неба движка).
// Лучи идут по очереди: отражение → к Солнцу из точки попадания → второй отскок от блестящего → снова к Солнцу.
vec4 rt_reflect(vec3 o, vec3 n, vec3 d) {
	if (rt_a.x < 0.5) return vec4(0.0);
	vec3 T = vec3(1.0), S = vec3(0.0), ro = o + n * 0.012, rd = d, pc = vec3(0.0), no = ro, nd = d; bool sh = false, more = false; int bn = 0, thr = 0;
	for (int k = 0; k < 6; k++) {
		int tri, mt; vec2 hb; vec3 r0, r1, r2; float t = rt_cast(ro, rd, sh ? 120.0 : 600.0, sh, tri, hb, mt, r0, r1, r2);
		if (sh) { if (t < 0.0) S += pc; if (!more) break; sh = false; ro = no; rd = nd; continue; }
		float g = rt_land(ro, rd, t > 0.0 ? t : 900.0); vec3 p, m, c, em = vec3(0.0); float gl = 0.0, f0 = 0.04;
		if (g > 0.0 && (t < 0.0 || g < t - 0.35)) { p = ro + rd * g; m = normalize(vec3(rt_ground(p.xz - vec2(2.0, 0.0)) - rt_ground(p.xz + vec2(2.0, 0.0)), 4.0, rt_ground(p.xz - vec2(0.0, 2.0)) - rt_ground(p.xz + vec2(0.0, 2.0)))); c = textureLod(rt_col, (p.xz * 0.5 + 500.5) / 1001.0, 0.0).rgb; c *= c * 0.8; p += m * 0.05; }
		else if (t > 0.0) {
			p = ro + rd * t; vec3 on, vc; vec2 uv = rt_attr(tri, hb, on, vc).xy; m = normalize(on.x * r0 + on.y * r1 + on.z * r2); if (dot(m, rd) > 0.0) m = -m;
			if (bn == 0 && thr < 2 && t < 5.0 && ((int(rtf(rt_tri, tri * 3).w) >> 6) & 2) != 0) { thr++; float fg = 0.05 + 0.95 * pow(1.0 - abs(dot(m, rd)), 5.0); S += T * fg * rt_sky(reflect(rd, m)); T *= (1.0 - fg) * 0.70; ro = p + rd * 0.02; continue; }      // своё стекло рядом: зеркало салона видит улицу сквозь заднее окно, а не чёрную плиту
			vec4 A = rtf(rt_mat, mt * 3), B = rtf(rt_mat, mt * 3 + 1), C = rtf(rt_mat, mt * 3 + 2); int fl = int(B.w); c = A.rgb; em = B.rgb; if ((fl & 1) != 0) c *= pow(vc, vec3(2.2));
			if (A.w >= 0.0) { if ((fl & 2) != 0) { vec3 an = abs(m); uv = an.y > max(an.x, an.z) ? p.xz : (an.x > an.z ? p.zy : p.xy); } uv *= C.xy; float px = t * 0.0007 / max(abs(dot(m, rd)), 0.15) * 512.0 * C.z; vec3 tx = pow(textureLod(rt_tex, vec3(uv, A.w), clamp(log2(max(px, 1.0)), 0.0, 9.0)).rgb, vec3(2.2)); c *= tx; if ((fl & 8) != 0) em *= tx; }
			if ((fl & 4) != 0) { gl = 1.0; f0 = C.w; }
		} else { if (bn == 0 && thr == 0) return vec4(0.0); S += T * rt_sky(rd); break; }
		if (rt_sun.w > 0.01 && m.y > 0.45) c = mix(c, vec3(0.80, 0.82, 0.86), rt_sun.w * smoothstep(0.45, 0.75, m.y));
		float F = gl > 0.5 ? f0 + (1.0 - f0) * pow(1.0 - clamp(-dot(m, rd), 0.0, 1.0), 5.0) : 0.0, ns = dot(m, rt_sun.xyz); vec3 w = T * c * (1.0 - F); S += T * em + w * (mix(rt_dn.rgb, rt_up.rgb, m.y * 0.5 + 0.5) * 0.85 + rt_lamps(p, m)); T *= F; bn++;
		if (gl > 0.5 && bn > 1) S += T * rt_sky(reflect(rd, m));
		more = gl > 0.5 && bn < 2; no = p + m * 0.012; nd = reflect(rd, m); sh = ns > 0.0 && rt_sunc.r + rt_sunc.g > 0.002;
		if (sh) { pc = w * rt_sunc.rgb * ns; ro = p + m * 0.02; rd = rt_sun.xyz; } else if (more) { ro = no; rd = nd; } else break;
	}
	return vec4(min(S, vec3(60.0)), 1.0);
}
// Сколько рассеянного света доходит до точки по сравнению с открытым местом: лучи веером по полусфере. Небо закрыто соседней машиной, под дверью лежит тень — низ кузова тёмный.
// Карта неба движка этого не знает: для неё земля везде освещена Солнцем.
float rt_open(vec3 p, vec3 n, float jit_) {
	int cnt = int(rt_sunc.w * 8.0 + 0.5); if (rt_a.x < 0.5 || cnt < 1) return mix(0.45, 1.0, smoothstep(-0.7, 0.35, n.y));
	vec3 t1 = normalize(cross(n, abs(n.y) < 0.9 ? vec3(0.0, 1.0, 0.0) : vec3(1.0, 0.0, 0.0))), t2 = cross(n, t1); float a0 = 0.0, a1 = 1e-4;
	for (int i = 0; i < cnt; i++) {
		float u = (float(i) + 0.5) / float(cnt), a = jit_ * 6.2832 + float(i) * 2.39996, r = sqrt(u); vec3 d = normalize((t1 * cos(a) + t2 * sin(a)) * r + n * sqrt(1.0 - u)), e = rt_sky(d); vec4 s = rt_reflect(p, n, d);
		a0 += dot(s.a > 0.5 ? s.rgb : e, vec3(0.30, 0.55, 0.15)); a1 += dot(e, vec3(0.30, 0.55, 0.15));
	}
	return clamp(a0 / a1, 0.04, 1.1);
}
global uniform sampler2D bolt_tex : repeat_disable, filter_nearest;      // молния: видна и в воде
global uniform vec4 bolt_a; global uniform vec4 bolt_b;
#include "res://shaders/bolt.gdshaderinc"
// Мокрая земля, лужи, лёд: зеркальная часть лучом. Гасит обычное отражение неба там, где луч во что-то попал
vec3 rt_wet(vec3 p, vec3 nw, vec3 cam, float rgh, inout float spc) {
	float k = 1.0 - smoothstep(0.14, 0.30, rgh); vec3 v = p - cam; float q = length(v); if (k < 0.02 || q > 420.0 || rt_a.x < 0.5) return vec3(0.0); k *= 1.0 - smoothstep(280.0, 420.0, q); v /= q; if (dot(nw, v) > -0.02) nw = normalize(nw - v * (dot(nw, v) + 0.02));
	vec3 rv = reflect(v, nw); vec4 r = rt_reflect(p, nw, rv); vec3 bl = vec3(0.0); if (bolt_a.z > 0.002 && r.a < 0.5) bl = bolt_at(bolt_tex, bolt_a, bolt_b, rv, 0.0006 + rgh * rgh * 0.03) * k * (0.02 + 0.98 * pow(1.0 - clamp(-dot(nw, v), 0.0, 1.0), 5.0)); k *= r.a; float f0 = 0.16 * spc * spc; spc *= 1.0 - k; return bl + r.rgb * k * (f0 + (1.0 - f0) * pow(1.0 - clamp(-dot(nw, v), 0.0, 1.0), 5.0));
}
#endif
