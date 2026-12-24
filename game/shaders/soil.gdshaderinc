// Загрязнение техники: пыль и грязь — тонкий слой на краске, металле и резине. Рисунок задан в осях машины (в исходном положении детали),
// поэтому не «плывёт» на ходу и поднимается вместе с кузовом. Толщина слоя → укрывистость по закону Бугера: c = 1 − exp(−k·t).
// Числа состояния считает game/scripts/sim/soiling.gd по пробегу, влажности грунта, дождю и пылевым выбросам.
global uniform sampler3D soil_noise : repeat_enable, filter_linear_mipmap;
uniform vec3 part_org = vec3(0.0);                                    // начало детали в осях машины, м
instance uniform vec4 soil = vec4(0.0);                               // x — осевшая пыль сверху, y — пыль на бортах и сзади, z — грязь из-под колёс, w — её влажность
instance uniform vec4 soil_w = vec4(0.0);                             // колёса: x — протектор, y — боковина, z — грунт в канавках; w — промоины дождя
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
	c = 1.0 - exp(-2.0 * t);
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
