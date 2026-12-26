#ifndef WIPERS_INC
#define WIPERS_INC
// Работа стеклоочистителя на лобовом стекле (Wipers): где и сколько секунд назад прошла щётка. Там капли смыты и набираются заново.
instance uniform vec4 wz_o : instance_index(0) = vec4(0.0);      // середина нижней кромки стекла в осях сетки, м; w — полуширина
instance uniform vec4 wz_n : instance_index(1) = vec4(0.0);      // нормаль наружу; w — высота по стеклу, 0 — дворника нет
instance uniform vec4 wz_o2 : instance_index(2) = vec4(0.0);     // соседние грани фонаря кабины (бульдозер): те же данные
instance uniform vec4 wz_n2 : instance_index(3) = vec4(0.0);
instance uniform vec4 wz_o3 : instance_index(4) = vec4(0.0);
instance uniform vec4 wz_n3 : instance_index(5) = vec4(0.0);
instance uniform vec4 wz_a : instance_index(6) = vec4(0.0);      // ось первой щётки (вправо, вверх по стеклу), радиусы от и до
instance uniform vec4 wz_b : instance_index(7) = vec4(0.0);      // шаг осей, число щёток, углы покоя и дальнего края
instance uniform vec4 wz_t : instance_index(8) = vec4(0.0);      // секунда цикла, ход туда-обратно, цикл с паузой, 1 — включён
// x — секунд после щётки (1000 — не достаёт), y — 1 на этом стекле, z — валик воды и грязи у края сектора, w — протёртый сектор 0…1. ra — радиус и угол от оси щётки
vec4 wz_wipe(vec3 p, float px, out vec2 ra) {
	ra = vec2(0.0); if (wz_n.w < 0.01) return vec4(1000.0, 0.0, 0.0, 0.0);
	vec4 O = wz_o, Q = wz_n; if (wz_n2.w > 0.01 && abs(dot(p - wz_o.xyz, wz_n.xyz)) + max(abs(p.x - wz_o.x) - wz_o.w, 0.0) > 0.05) { O = wz_o2; Q = wz_n2; if (abs(dot(p - O.xyz, Q.xyz)) + step(0.0, -O.x * p.x) > 0.05) { O = wz_o3; Q = wz_n3; } }
	vec3 n = Q.xyz, d = p - O.xyz, up = normalize(vec3(0.0, 1.0, 0.0) - n * n.y); vec2 q = vec2(dot(d, cross(up, n)), dot(d, up)), ax0 = vec2(wz_a.x, wz_a.y > 0.3 ? wz_a.y + Q.w - wz_n.w : wz_a.y);
	if (abs(dot(d, n)) > 0.16 || abs(q.x) > O.w + 0.06 || q.y < -0.06 || q.y > Q.w + 0.06) return vec4(1000.0, 0.0, 0.0, 0.0);
	if (wz_b.y < 0.0) {      // пантограф: щётка всегда стоит прямо, конец рычага идёт по дуге; половины стекла зеркальны
		vec2 v = vec2(abs(q.x), q.y) - wz_a.xy; float L = wz_a.z, h = wz_a.w, w = 0.0025 + px, x0 = L * cos(max(wz_b.z, wz_b.w)), x1 = L * cos(min(wz_b.z, wz_b.w)), cx = clamp(v.x, x0, x1), a = acos(clamp(cx / L, -1.0, 1.0)), y = v.y - L * sin(a), f = (a - wz_b.z) / (wz_b.w - wz_b.z);
		float ix = smoothstep(x0 - w, x0 + w, v.x) * (1.0 - smoothstep(x1 - w, x1 + w, v.x)), iy = 1.0 - smoothstep(h - w, h + w, abs(y)), k = ix * iy, s = 1000.0; ra = vec2(y + h + 0.2, a);
		if (k > 0.5) { if (wz_t.w > 0.5) { float t1 = acos(clamp(1.0 - 2.0 * f, -1.0, 1.0)) / 6.2832 * wz_t.y; s = min(mod(wz_t.x - t1, wz_t.z), mod(wz_t.x - wz_t.y + t1, wz_t.z)); } else s = 900.0; }
		float e = (abs(y) - h - 0.004) / (0.0045 + px), g = min(abs(v.x - x0), abs(v.x - x1)) / (0.0060 + px), rim = max(exp(-e * e) * ix, 0.8 * exp(-g * g) * iy); return vec4(s, 1.0, rim * (1.0 - 0.7 * k), k);
	}
	float s = 1000.0, rim = 0.0, sec = 0.0, a0 = min(wz_b.z, wz_b.w), a1 = max(wz_b.z, wz_b.w), w = 0.0025 + px;
	for (int i = 0; i < int(wz_b.y); i++) {
		vec2 v = q - ax0 - vec2(wz_b.x * float(i), 0.0); float r = length(v), a = atan(v.y, v.x), f = (a - wz_b.z) / (wz_b.w - wz_b.z), da = w / max(r, 0.05);
		float ir = smoothstep(wz_a.z - w, wz_a.z + w, r) * (1.0 - smoothstep(wz_a.w - w, wz_a.w + w, r)), ia = smoothstep(a0 - da, a0 + da, a) * (1.0 - smoothstep(a1 - da, a1 + da, a)), k = ir * ia;
		if (k > sec) { sec = k; ra = vec2(r, a); }
		if (k > 0.5) {
			if (wz_t.w > 0.5) { float t1 = acos(clamp(1.0 - 2.0 * f, -1.0, 1.0)) / 6.2832 * wz_t.y; s = min(s, min(mod(wz_t.x - t1, wz_t.z), mod(wz_t.x - wz_t.y + t1, wz_t.z))); }
			else s = min(s, 900.0);
		}
		float e = (r - wz_a.w - 0.004) / (0.0045 + px), g = (min(abs(a - a0), abs(a - a1)) * r) / (0.0060 + px); rim = max(rim, exp(-e * e) * ia); rim = max(rim, 0.8 * exp(-g * g) * ir);
	}
	return vec4(s, 1.0, rim * (1.0 - 0.7 * sec), sec);
}
#endif
