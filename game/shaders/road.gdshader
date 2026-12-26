shader_type spatial;
render_mode cull_back, depth_draw_opaque, diffuse_burley, specular_schlick_ggx;
// Полотно технологических дорог: укатанный щебень с пылью (те же фотосканы и функция, что у грунта отвала и обочин), колеи по полосам
// движения — геометрией (RoadSide.lift) и накатом, отпечатки грунтозацепов вблизи, продольные полосы от колёс и ножа грейдера,
// снег по обочинам, сырость и лужи в колеях. Край полотна уходит под грунт: материал по обе стороны один, шва и рваной кромки нет.
// UV — смещение от оси и путь вдоль оси, м; COLOR.r — близость к кромке (0 — край); COLOR.g — выраженность колей (0 на сопряжениях); COLOR.b — полуширина / 32.
uniform sampler2D snow_d : source_color, repeat_enable, filter_linear_mipmap_anisotropic;
uniform sampler2D noise_tex : repeat_enable, filter_linear_mipmap;
uniform vec3 tint = vec3(0.6, 0.54, 0.47);      // тон покрытия по типу дороги (шкала цвета зон рельефа)
global uniform sampler2D dust_map : repeat_disable, filter_linear;      // осевшая пыль: 0…1 (DustClouds)
uniform float sun_k = 0.0;      // доля солнца (GroundMaps.air)
#include "res://shaders/cloud_shadow.gdshaderinc"
#include "res://shaders/ray_trace.gdshaderinc"
instance uniform float near_k = 0.0;      // 1 — частая сетка у камеры (RoadNear)
uniform vec4 rn_rect = vec4(0.0);         // где она лежит: x0, z0, x1, z1 — обычная лента там не рисуется
varying vec3 wpos;
varying vec3 wnrm;
#include "res://shaders/ground_water.gdshaderinc"
#include "res://shaders/dump_ground.gdshaderinc"
#include "res://shaders/land_fields.gdshaderinc"
#include "res://shaders/land_ground.gdshaderinc"
#include "res://shaders/snow_layer.gdshaderinc"

uniform vec4 oil[24];      // пятна масла на стоянках: x, z, количество, свежесть (StallCare)
// Пятно: лужица с неровным краем и брызги капель вокруг; x — плотность, y — плёнка масла сверху
vec2 oil_at(vec2 p, float px) {
	vec2 o = vec2(0.0); if (p.x < -4.0 || p.x > 210.0 || p.y < -12.0 || p.y > 96.0) return o;
	for (int i = 0; i < 24; i++) {
		vec2 d = p - oil[i].xy; float R = 0.62 * sqrt(oil[i].z); if (dot(d, d) > 9.0 * R * R || R < 0.02) continue;
		float a = textureLod(noise_tex, p * 0.55 + float(i) * 0.31, 0.0).r, b = textureLod(noise_tex, p * 2.3 + float(i) * 0.17, 0.0).r, r = length(d * vec2(1.0, 0.78)) / R + (a - 0.5) * 1.1 + (b - 0.5) * 0.4;
		float body = smoothstep(1.05, 0.55, r) * mix(0.70, 1.0, b), halo = smoothstep(1.9, 0.9, r) * 0.35;      // вокруг — впитавшийся ореол
		vec2 c = p / 0.085, ip = floor(c); vec2 h = lf_hash2(ip + float(i) * 7.0); float dr = length(fract(c) - 0.3 - 0.4 * h), n = length(d) / R; float dots = step(h.x * 0.8 + 0.2, 0.62 * exp(-n * 0.9)) * smoothstep(0.24 + 0.10 * h.y, 0.10, dr) * smoothstep(0.045, 0.012, px);
		o.x = max(o.x, max(max(body, halo), dots * 0.8)); o.y = max(o.y, smoothstep(0.80, 0.35, r) * oil[i].w);
	}
	return o;
}
float rn_in(vec2 p) { return min(min(p.x - rn_rect.x, rn_rect.z - p.x), min(p.y - rn_rect.y, rn_rect.w - p.y)); }
void vertex() {
	wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz; wnrm = normalize((MODEL_MATRIX * vec4(NORMAL, 0.0)).xyz);
	if (near_k > 0.5) VERTEX.y += sf_height(wpos.xz) * smoothstep(0.0, 4.0, rn_in(wpos.xz)) * smoothstep(0.0, 0.8, COLOR.r);      // выбоины, просадки, наплывы — геометрией
	if (snow_state.x > 0.001) { float sb = sw_map(wpos.xz).y, u = abs(UV.x), h = COLOR.b * 32.0, t = clamp(exp(-pow(u - h * 0.28, 2.0) / 0.6) + exp(-pow(u - h * 0.66, 2.0) / 0.6), 0.0, 1.0) * COLOR.g; VERTEX.y += sw_depth(wpos.xz, 0.0, t * sb); }      // снег поднимает поверхность дороги, колеи ниже
}

void fragment() {
	if (near_k < 0.5 && rn_in(wpos.xz) > 0.0) discard;
	vec3 n = normalize(wnrm), dwx = dFdx(wpos), dwy = dFdy(wpos); vec2 dux = dFdx(UV), duy = dFdy(UV);
	float dist = length(VERTEX), off = UV.x, s = UV.y, hw = COLOR.b * 32.0, lane = COLOR.g;
	// колеи: по две на полосу, ось «гуляет» на ±0,2 м, ширина отпечатка сдвоенных колёс ≈ 1,3 м
	float wob = (textureLod(noise_tex, vec2(s * 0.004, 0.3 + step(0.0, off) * 0.4), 0.0).r - 0.5) * 0.9, u = abs(off) + wob;
	float e1 = u - hw * 0.28, e2 = u - hw * 0.66; float tr = clamp(exp(-e1 * e1 / 0.4356) + exp(-e2 * e2 / 0.4356), 0.0, 1.0) * lane;
	float tkr = smoothstep(0.05, 0.7, gw_tracks(wpos));
	LgZone z = lg_zone(wpos, vec3(0.0, 1.0, 0.0), vec4(LG_ROAD, 1.0), vec2(0.0)); float mid = smoothstep(0.5, -3.0, z.sd);
	vec3 alb, nd; float rough, ao, hgt; float tk = clamp(tr * 0.85 + tkr * 0.5 + 0.22 * mid, 0.0, 1.0);
	dump_ground(wpos, dwx, dwy, n, normalize((INV_VIEW_MATRIX * vec4(VIEW, 0.0)).xyz), dist, z.rub * (1.0 - tr * 0.6), tk, mix(z.zone, tint * 1.08, mid * 0.6), noise_tex, alb, nd, rough, ao, hgt);
	// кромка рваная: щебень полотна сходит на грунт языками и отдельными камнями, прямой линии обреза нет даже там, где рельеф за кромкой уходит вниз
	{ float en = textureLod(noise_tex, wpos.xz * 0.043 + 0.37, 0.0).r * 0.55 + textureLod(noise_tex, wpos.xz * 0.21 + 0.11, 0.0).r * 0.45; if (COLOR.r < clamp(0.10 + smoothstep(0.30, 0.72, en) * 0.72 + (0.5 - hgt) * 0.34, 0.02, 0.47)) discard; }      // не дальше линии, где полотно выходит из грунта: выше обрезанный край висел бы в воздухе чёрной щелью
	// продольные полосы: колёса и нож грейдера растаскивают мелочь вдоль дороги
	float lw = lane * mid;
	if (lw > 0.01) {
		// пятна и короткие языки мелочи, вытянутые вдоль хода лишь в 3–4 раза: длинные полосы смотрелись растянутой картинкой
		float a = textureGrad(noise_tex, vec2(off * 0.110, s * 0.031), dux * vec2(0.110, 0.031), duy * vec2(0.110, 0.031)).r;
		float b = textureGrad(noise_tex, vec2(off * 0.47 + 0.4, s * 0.140), dux * vec2(0.47, 0.140), duy * vec2(0.47, 0.140)).r;
		float st = smoothstep(0.25, 0.75, a * 0.5 + b * 0.5); alb *= mix(1.0, mix(0.84, 1.12, st), lw);
		vec3 dust = vec3(0.302, 0.263, 0.206) * (0.86 + 0.28 * hgt);      // перетёртая пыль: в колеях сплошь, между полосами — тонким слоем
		alb = mix(alb, dust, lw * clamp(tr * (0.30 + 0.45 * st) + 0.10, 0.0, 1.0) * (1.0 - 0.7 * ground_wet));
		// рыхлые гребни между колеями и по оси: россыпь темнее в промежутках
		alb *= 1.0 - 0.10 * lw * (1.0 - tr) * (1.0 - hgt);
		// отпечатки грунтозацепов: «ёлочка» с шагом 0,36 м, видна участками вблизи
		float nr = (1.0 - smoothstep(12.0, 34.0, dist)) * tr * smoothstep(0.45, 0.6, textureLod(noise_tex, wpos.xz * 0.011 + vec2(0.13, 0.77), 0.0).r);
		if (nr > 0.01) {
			float le = abs(e1) < abs(e2) ? e1 : e2; float ph = (s + abs(abs(le) - 0.33) * 0.9 + (hgt - 0.5) * 0.03) / 0.36;
			float tw = sin(ph * 6.2831853), wd = 1.0 - smoothstep(0.62, 0.78, abs(le)); float aa = 1.0 - smoothstep(0.25, 0.6, fwidth(ph));
			float h = smoothstep(-0.35, 0.35, tw), dh = (1.0 - smoothstep(0.0, 0.5, abs(tw))) * cos(ph * 6.2831853);
			vec2 al = normalize((dwy.xz * dux.x - dwx.xz * duy.x) * sign(dux.x * duy.y - duy.x * dux.y) + vec2(1e-7));      // направление «вдоль» на местности — из производных UV
			alb *= mix(1.0, 0.90 + 0.12 * h, nr * wd * aa); nd = normalize(nd - vec3(al.x, 0.0, al.y) * dh * 0.30 * nr * wd * aa);
		}
	}
	float dfall = textureLod(dust_map, wpos.xz / 2000.0 + 0.5, 0.0).r * (0.55 + 0.45 * (1.0 - hgt)); alb = mix(alb, vec3(0.330, 0.285, 0.232), dfall * 0.7); alb = max(alb, vec3(0.135, 0.121, 0.103)); nd = normalize(mix(n, nd, 0.85));      // щели между камнями забиты пылью — без чёрных точек

	if (sf_in(wpos.xz)) {      // стенки и дно выбоин: наклон — по живому грунту, в глубине темнее
		float eg = max(0.125, length(dwx) * 0.7); vec2 sg = vec2(sf_height(wpos.xz + vec2(eg, 0.0)) - sf_height(wpos.xz - vec2(eg, 0.0)), sf_height(wpos.xz + vec2(0.0, eg)) - sf_height(wpos.xz - vec2(0.0, eg))) / (2.0 * eg);
		nd = normalize(nd - vec3(sg.x, 0.0, sg.y) * nd.y); ao *= 1.0 - clamp(-sf_height(wpos.xz) * 3.5, 0.0, 0.35);
	}
	vec2 ol = oil_at(wpos.xz, max(length(dwx), length(dwy))); alb = mix(alb, alb * vec3(0.16, 0.145, 0.13) + vec3(0.006, 0.005, 0.004), ol.x * 0.88);
	// снег: по обочинам и пятнами между колеями, на накате — счищен
	float sn = 0.0, pxm = max(length(dwx), length(dwy)), lin = lane * mid, wtr = clamp(tr * 0.9 + tkr * 0.4, 0.0, 1.0);      // укатано колёсами
	SnowMark smk; smk.g = vec2(0.0); smk.press = 0.0; smk.berm = 0.0; smk.lug = 0.0;
	float sdp = 0.0; if (snow_state.x > 0.001) {      // свежий снег лежит сплошь; колёса прикатывают колеи — после многих проездов и ножа видно полотно
		vec3 sm = sw_map(wpos.xz); float im = smoothstep(0.15, 0.6, abs(sf_cell(wpos.xz).a)) * (sf_in(wpos.xz) ? 1.0 : 0.0); wtr = clamp(max(wtr * sm.y, im), 0.0, 1.0); smk = sf_snow(wpos.xz, sw_depth(wpos.xz, 0.0, 0.0), pxm); sdp = sw_depth(wpos.xz, 0.0, wtr * 0.9) + smk.berm;
		sn = smoothstep(0.0, 0.030, sdp * (1.0 + 0.5 * sw_wave(wpos.xz * 1.7)) - (hgt - 0.35) * 0.030 - wtr * sm.y * 0.016 - 0.004) * (1.0 - wtr * sm.y * 0.45 * smoothstep(0.35, 0.6, textureLod(noise_tex, vec2(off * 0.09, s * 0.03), 0.0).r));
	}
	float rgh = mix(rough, 0.86, tr * 0.6), spc = 0.3, nmk = 1.0; rgh = mix(mix(rgh, 0.62, ol.x), 0.12, ol.y); spc = mix(spc, 0.5, ol.y); nmk = 1.0 - 0.7 * ol.y;
	if (snow_state.y > 0.01) ice_look(wpos.xz, 1.0 - sn, pxm, alb, rgh, spc, nd, n);
	if (sn > 0.003) snow_look(wpos.xz, sdp, sn, pxm, clamp(sw_map(wpos.xz).y * 0.35 + wtr, 0.0, 1.0), sw_dust(wpos.xz) + (0.10 + 0.40 * wtr * hgt + 0.25 * (1.0 - mid)) * sw_map(wpos.xz).y, normalize((INV_VIEW_MATRIX * vec4(VIEW, 0.0)).xyz), texture(snow_d, wpos.xz * 0.5).rgb, alb, rgh, spc, nd, n, 0.0);
	if (sn > 0.003) { nd = normalize(nd - vec3(smk.g.x, 0.0, smk.g.y) * sn); alb *= 1.0 - sn * (0.10 * smk.press + 0.14 * smk.lug); }      // отпечаток протектора в снегу
	{ float st = sw_stream(wpos.xz, anim_time, dist); alb = mix(alb, vec3(0.86, 0.88, 0.91), st); rgh = mix(rgh, 0.9, st); }
	 vec3 nv = NORMAL, nd_v = normalize((VIEW_MATRIX * vec4(nd, 0.0)).xyz) - normalize((VIEW_MATRIX * vec4(n, 0.0)).xyz);
	// сырость: лужи в колеях и выбоинах, грязь по накату и у обочин (из-под колёс выносится на полотно)
	float pot = smoothstep(0.72, 0.92, texture(noise_tex, wpos.xz * 0.09 + vec2(0.3, 0.8)).r);
	float hollow = clamp(tr * 0.72 + tkr * 0.3 + pot * 0.55, 0.0, 1.0) * (1.0 - sn), mudk = clamp(tr * 0.55 + tkr * 0.35 + (1.0 - COLOR.r) * 0.35, 0.0, 1.0) * (1.0 - sn);
	float sfh = sf_height(wpos.xz); hollow = max(hollow, smoothstep(0.008, 0.05, -sfh) * (1.0 - sn)); mudk = max(mudk, smoothstep(0.006, 0.03, abs(sfh)) * (1.0 - sn));
	ground_water(alb, rgh, spc, nmk, nv, vec3(wpos.x, wpos.y + sfh + (hgt - 0.4) * 0.03 + sn * 0.3, wpos.z), mix(0.55, 0.3, tr), hollow, 0.0, mudk, VIEW_MATRIX);
	EMISSION = cloud_light(wpos) * (lg_bounce(clamp(alb, vec3(0.015), vec3(0.8)), nd, ao, sun_k * (1.0 - sn)) + lg_sky(clamp(alb, vec3(0.015), vec3(0.8)), nd, ao, sun_k * (1.0 - sn)));
	ALBEDO = min(clamp(alb, vec3(0.015), vec3(0.8)) * cloud_light(wpos), vec3(1.0)); if (rgh < 0.30) { vec3 rn_ = normalize(mat3(INV_VIEW_MATRIX) * normalize(nv + nd_v * clamp(nmk, 0.0, 1.0))); EMISSION += rt_wet(wpos, rn_, CAMERA_POSITION_WORLD, rgh, spc); }
	ROUGHNESS = rgh; SPECULAR = spc; NORMAL = normalize(nv + nd_v * clamp(nmk, 0.0, 1.0));
	AO = max(ao, 0.45); AO_LIGHT_AFFECT = 0.25;
}
