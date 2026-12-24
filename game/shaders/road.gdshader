shader_type spatial;
render_mode cull_back, depth_draw_opaque, diffuse_burley, specular_schlick_ggx;
// Полотно технологических дорог: укатанный щебень с пылью (те же фотосканы и функция, что у грунта отвала и обочин), колеи по полосам
// движения — геометрией (RoadSide.lift) и накатом, отпечатки грунтозацепов вблизи, продольные полосы от колёс и ножа грейдера,
// снег по обочинам, сырость и лужи в колеях. Край полотна уходит под грунт: материал по обе стороны один, шва и рваной кромки нет.
// UV — смещение от оси и путь вдоль оси, м; COLOR.r — близость к кромке (0 — край); COLOR.g — выраженность колей (0 на сопряжениях); COLOR.b — полуширина / 32.
uniform sampler2D snow_d : source_color, repeat_enable, filter_linear_mipmap_anisotropic;
uniform sampler2D noise_tex : repeat_enable, filter_linear_mipmap;
uniform vec3 tint = vec3(0.6, 0.54, 0.47);      // тон покрытия по типу дороги (шкала цвета зон рельефа)
global uniform float ground_snow;   // снежный покров (погода)
global uniform sampler2D dust_map : repeat_disable, filter_linear;      // осевшая пыль: 0…1 (DustClouds)
#include "res://shaders/cloud_shadow.gdshaderinc"
varying vec3 wpos;
varying vec3 wnrm;
#include "res://shaders/ground_water.gdshaderinc"
#include "res://shaders/dump_ground.gdshaderinc"
#include "res://shaders/land_fields.gdshaderinc"
#include "res://shaders/land_ground.gdshaderinc"

void vertex() {
	wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz; wnrm = normalize((MODEL_MATRIX * vec4(NORMAL, 0.0)).xyz);
}

void fragment() {
	vec3 n = normalize(wnrm), dwx = dFdx(wpos), dwy = dFdy(wpos); vec2 dux = dFdx(UV), duy = dFdy(UV);
	float dist = length(VERTEX), off = UV.x, s = UV.y, hw = COLOR.b * 32.0, lane = COLOR.g;
	// колеи: по две на полосу, ось «гуляет» на ±0,2 м, ширина отпечатка сдвоенных колёс ≈ 1,3 м
	float wob = (textureLod(noise_tex, vec2(s * 0.004, 0.3 + step(0.0, off) * 0.4), 0.0).r - 0.5) * 0.9, u = abs(off) + wob;
	float e1 = u - hw * 0.28, e2 = u - hw * 0.66; float tr = clamp(exp(-e1 * e1 / 0.4356) + exp(-e2 * e2 / 0.4356), 0.0, 1.0) * lane;
	float tkr = smoothstep(0.05, 0.7, gw_tracks(wpos));
	LgZone z = lg_zone(wpos, vec3(0.0, 1.0, 0.0), vec4(LG_ROAD, 1.0), vec2(0.0)); float mid = smoothstep(0.5, -3.0, z.sd);
	vec3 alb, nd; float rough, ao, hgt; float tk = clamp(tr * 0.85 + tkr * 0.5 + 0.22 * mid, 0.0, 1.0);
	dump_ground(wpos, dwx, dwy, n, normalize((INV_VIEW_MATRIX * vec4(VIEW, 0.0)).xyz), dist, z.rub * (1.0 - tr * 0.6), tk, mix(z.zone, tint * 1.08, mid * 0.6), noise_tex, alb, nd, rough, ao, hgt);
	// продольные полосы: колёса и нож грейдера растаскивают мелочь вдоль дороги
	float lw = lane * mid;
	if (lw > 0.01) {
		float a = textureGrad(noise_tex, vec2(off * 0.21, s * 0.0021), dux * vec2(0.21, 0.0021), duy * vec2(0.21, 0.0021)).r;
		float b = textureGrad(noise_tex, vec2(off * 0.83 + 0.4, s * 0.0067), dux * vec2(0.83, 0.0067), duy * vec2(0.83, 0.0067)).r;
		float st = smoothstep(0.25, 0.75, a * 0.55 + b * 0.45); alb *= mix(1.0, mix(0.80, 1.16, st), lw);
		vec3 dust = vec3(0.318, 0.276, 0.224) * (0.86 + 0.28 * hgt);      // перетёртая пыль: в колеях сплошь, между полосами — тонким слоем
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
	float dfall = textureLod(dust_map, wpos.xz / 2000.0 + 0.5, 0.0).r * (0.55 + 0.45 * (1.0 - hgt)); alb = mix(alb, vec3(0.330, 0.285, 0.232), dfall * 0.7); alb = max(alb, vec3(0.085, 0.076, 0.064));      // щели между камнями забиты пылью — без чёрных точек

	// снег: по обочинам и пятнами между колеями, на накате — счищен
	float nz = texture(noise_tex, wpos.xz * 0.021).r; float sn = 0.0;
	if (ground_snow > 0.001) {
		sn = clamp(smoothstep(0.45, 0.85, (1.0 - COLOR.r) * 0.9 + nz * 0.55 - tr * 0.9 + (1.0 - lane) * 0.05) * ground_snow * 1.6, 0.0, 1.0) * (1.0 - tkr * 0.6);
		alb = mix(alb, texture(snow_d, wpos.xz * 0.5).rgb * 1.02, sn);
	}
	float rgh = mix(rough, 0.86, tr * 0.6), spc = 0.3, nmk = 1.0 - sn * 0.8; vec3 nv = NORMAL, nd_v = normalize((VIEW_MATRIX * vec4(nd, 0.0)).xyz) - normalize((VIEW_MATRIX * vec4(n, 0.0)).xyz);
	// сырость: лужи в колеях и выбоинах, грязь по накату и у обочин (из-под колёс выносится на полотно)
	float pot = smoothstep(0.72, 0.92, texture(noise_tex, wpos.xz * 0.09 + vec2(0.3, 0.8)).r);
	float hollow = clamp(tr * 0.72 + tkr * 0.3 + pot * 0.55, 0.0, 1.0) * (1.0 - sn), mudk = clamp(tr * 0.55 + tkr * 0.35 + (1.0 - COLOR.r) * 0.35, 0.0, 1.0) * (1.0 - sn);
	float sfh = sf_height(wpos.xz); hollow = max(hollow, smoothstep(0.008, 0.05, -sfh) * (1.0 - sn)); mudk = max(mudk, smoothstep(0.006, 0.03, abs(sfh)) * (1.0 - sn));
	ground_water(alb, rgh, spc, nmk, nv, vec3(wpos.x, wpos.y + sfh + (hgt - 0.4) * 0.03 + sn * 0.3, wpos.z), mix(0.55, 0.3, tr), hollow, 0.0, mudk, VIEW_MATRIX);
	ALBEDO = min(clamp(alb, vec3(0.015), vec3(0.8)) * cloud_light(wpos), vec3(1.0)); ROUGHNESS = rgh; SPECULAR = spc; NORMAL = normalize(nv + nd_v * clamp(nmk, 0.0, 1.0));
	AO = max(ao, 0.45); AO_LIGHT_AFFECT = 0.25;
}
