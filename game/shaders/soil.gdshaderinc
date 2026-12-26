// Загрязнение техники: пыль и грязь — тонкий слой на краске, металле и резине. Рисунок задан в осях машины (в исходном положении детали),
// поэтому не «плывёт» на ходу и поднимается вместе с кузовом. Толщина слоя → укрывистость по закону Бугера: c = 1 − exp(−k·t).
// Числа состояния считает game/scripts/sim/soiling.gd по пробегу, влажности грунта, дождю и пылевым выбросам.
global uniform sampler3D soil_noise : repeat_enable, filter_linear_mipmap;
uniform vec3 part_org = vec3(0.0);                                    // начало детали в осях машины, м
instance uniform vec4 soil : instance_index(9) = vec4(0.0);                               // x — осевшая пыль сверху, y — пыль на бортах и сзади, z — грязь из-под колёс, w — её влажность
instance uniform vec4 soil_w : instance_index(10) = vec4(0.0);                             // колёса: x — протектор, y — боковина, z — грунт в канавках; w — промоины дождя
instance uniform float soil_film : instance_index(11) = 0.0;                                // вода на колесе: 0 — сухое, 1 — только что из лужи (Soiling.film)
const vec3 DUST = vec3(0.330, 0.285, 0.232);                          // высохшая пыль дороги, линейное альбедо
const vec3 MUD_DRY = vec3(0.215, 0.175, 0.135);
const vec3 MUD_WET = vec3(0.075, 0.056, 0.041);
const float AX_F = 2.85; const float AX_R = -2.10; const float AX_Y = 1.345;

vec3 soil_n(vec3 p) { return vec3(texture(soil_noise, p * 0.21).r, texture(soil_noise, p * 0.93 + 0.37).r, texture(soil_noise, p * 4.3 + 0.71).r); }

void soil_mix(float c, float m, float grain, inout vec3 o_al, inout float o_rg, inout float o_mt, inout float o_sp) {
	o_al = mix(o_al, DUST * (0.86 + 0.28 * grain), c); o_rg = mix(o_rg, 0.96, c); o_mt *= 1.0 - c; o_sp = mix(o_sp, 0.22, c);
	float w = soil.w; vec3 md = mix(MUD_DRY, MUD_WET, w) * (0.8 + 0.4 * grain);
	o_al = mix(o_al, md, m); o_rg = mix(o_rg, mix(0.95, 0.38, w), m); o_mt *= 1.0 - m; o_sp = mix(o_sp, mix(0.25, 0.5, w), m);
}

// кузов, рама, кабина, агрегаты: p, n — в осях машины
void soil_hull(vec3 p, vec3 n, out float c, out float m, out float grain) {
	vec3 q = soil_n(p); float nz = q.x * 0.45 + q.y * 0.35 + q.z * 0.2; grain = q.z;
	float up = smoothstep(0.12, 0.95, n.y); float back = smoothstep(0.15, -0.9, n.z);                           // верх; задние стенки — зона разрежения за машиной
	float hd = exp(-max(p.y - 0.7, 0.0) / 2.1);                                                                  // чем выше, тем меньше пыли в воздухе
	float side = (0.22 + 0.78 * hd) * (0.40 + 0.75 * back + 0.15 * abs(n.x));
	float run = smoothstep(0.42, 0.60, texture(soil_noise, vec3(p.x * 1.9, p.y * 0.07, p.z * 1.9)).r) * (1.0 - abs(n.y));  // промоины вниз по стенке
	float t = soil.x * up * (0.35 + 1.5 * nz) + soil.y * side * (0.25 + 1.5 * nz); t *= 1.0 - 0.75 * soil_w.w * run;
	c = 1.0 - exp(-4.2 * t);
	float ra = min(length(vec2(p.y - AX_Y, p.z - AX_F)), length(vec2(p.y - AX_Y, p.z - AX_R)));                  // брызги летят от колёс: чем дальше от шины, тем реже
	float s = soil.z * exp(-max(ra - 1.35, 0.0) / 0.8) * (1.0 - 0.4 * up);
	m = smoothstep(1.02 - s, 1.22 - s, q.y * 0.75 + q.z * 0.45) * (1.0 - 0.6 * soil_w.w * run);
}

// колёсный диск и резина: p — в осях колеса (ось — X), deep — 1 на дне канавки, wall — 1 на боковине
void soil_wheel(vec3 p, float tread, float deep, out float c, out float m, out float grain) {
	vec3 q = soil_n(p * 1.7); float nz = q.x * 0.4 + q.y * 0.35 + q.z * 0.25; grain = q.z; float r = length(p.yz);
	float ring = texture(soil_noise, vec3(r * 1.3, 0.2, 0.6)).r;                                                 // кольцевые натёртости боковины
	float t = mix(soil_w.y * (0.30 + 1.3 * nz + 0.5 * (ring - 0.5)), soil_w.x * mix(0.45 + 0.9 * nz, 1.6, deep), tread);
	c = 1.0 - exp(-1.9 * max(t, 0.0));
	float s = mix(soil_w.z * 0.45 * smoothstep(0.75, 1.25, r), soil_w.z * mix(0.55, 1.15, deep), tread);
	m = smoothstep(1.02 - s, 1.20 - s, q.y * 0.7 + q.z * 0.5);
}

// Вода на резине и диске: p — в осях колеса, dn — вниз в осях колеса, c, m — укрывистость пыли и грязи под плёнкой.
// Мокрая пыль и резина темнеют (свет уходит в поры), поверхность плёнки гладкая и отражает небо; к ободу — радиальные потёки: воду разбрасывает вращением.
// g — уклон плёнки (капли, потёки) в осях колеса.
void soil_water(vec3 p, vec3 dn, float tread, float deep, float c, float m, inout vec3 al, inout float rg, inout float mt, inout float sp, out vec3 g, out float w) {
	g = vec3(0.0); w = 0.0; if (soil_film < 0.01) return;
	float r = length(p.yz); vec2 d = p.yz / max(r, 0.01); float low = dot(d, normalize(dn.yz + vec2(1e-4)));
	float run = texture(soil_noise, vec3(d * 1.55, r * 0.10)).r * 0.6 + texture(soil_noise, vec3(d * 4.1, r * 0.22 + 0.4)).r * 0.4;      // потёки по радиусу
	float reach = mix(0.62, 1.10, smoothstep(0.55, 1.20, r)) + 0.25 * low;                                                                // у обода воды меньше, внизу — больше
	w = max(tread, smoothstep(0.62, 0.30, run - (soil_film * reach - 0.55) * 0.9)) * smoothstep(0.0, 0.25, soil_film);
	float th = w * clamp(0.35 + 0.65 * soil_film + 0.3 * low, 0.0, 1.0);                                                                   // толщина плёнки
	float dirt = clamp(c + m, 0.0, 1.0);
	al *= mix(1.0, mix(0.40, 0.20, dirt), w); al = mix(al, vec3(0.060, 0.046, 0.034), 0.30 * w * deep);                                 // в канавках стоит мутная вода
	rg = mix(rg, mix(0.10, 0.20, dirt) * mix(1.35, 0.85, th), w); mt *= 1.0 - 0.5 * w; sp = mix(sp, 0.60, w);
	vec3 q = vec3(p.x * 1.6, d * r * 1.6); float e = 0.05; float h0 = texture(soil_noise, q).r;                                              // плёнка почти гладкая: пологие натёки
	g = (vec3(texture(soil_noise, q + vec3(e, 0.0, 0.0)).r, texture(soil_noise, q + vec3(0.0, e, 0.0)).r, texture(soil_noise, q + vec3(0.0, 0.0, e)).r) - h0) * 0.35 * w;
	vec3 u = p * 26.0; vec3 id = floor(u); vec3 f = fract(u) - 0.5; float rn = fract(sin(dot(id, vec3(12.9898, 78.233, 37.719))) * 43758.5453);      // редкие капли 6–15 мм
	float R = 0.18 + 0.24 * fract(rn * 37.0); float dr = length(f); float b = step(0.80, rn) * (1.0 - smoothstep(R * 0.8, R, dr)) * w * (1.0 - tread * 0.7);
	g -= f / max(R, 0.01) * 0.55 * b; rg = mix(rg, 0.07, b);
}

// Дождь на краске, стекле и металле: сплошная плёнка сверху, по стенкам — струйки вниз; пыль под водой темнеет.
void soil_rain(vec3 p, vec3 n, float c, float m, inout vec3 al, inout float rg, inout float sp) {
	if (soil_film < 0.01) return;
	float run = texture(soil_noise, vec3(p.x * 2.6, p.y * 0.16, p.z * 2.6)).r * 0.6 + texture(soil_noise, p * 2.1 + 0.2).r * 0.4;
	float w = soil_film * mix(smoothstep(0.62, 0.38, run) * 0.75 + 0.25, 1.0, smoothstep(0.2, 0.8, n.y)) * smoothstep(-0.9, -0.2, n.y); float d = clamp(c + m, 0.0, 1.0);
	al *= mix(1.0, mix(0.90, 0.56, d), w); rg = mix(rg, mix(0.10, 0.28, d), w); sp = mix(sp, 0.5, w);
}
