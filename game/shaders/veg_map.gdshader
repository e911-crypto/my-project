shader_type canvas_item;
render_mode blend_disabled, unshaded;
// Карта густоты растений и камней, 1 м (VegMap): считается один раз. what 0 — трава, полынь, зелень, ковыль; 1 — кусты, сухостой, камни, голый грунт;
// 2 и 3 — наибольшее по клеткам 8 м из карт 0 и 1: по нему процессор решает, сколько кустиков вообще рисовать на участке.
#include "res://shaders/land_fields.gdshaderinc"
uniform int what = 0;
uniform sampler2D src : filter_nearest, repeat_disable;
#include "res://shaders/work_pads.gdshaderinc"

void fragment() {
	if (what > 1) { ivec2 b = ivec2(UV * 250.0) * 8; vec4 m = vec4(0.0); for (int i = -1; i < 9; i++) for (int j = -1; j < 9; j++) m = max(m, texelFetch(src, clamp(b + ivec2(i, j), ivec2(0), ivec2(1999)), 0)); COLOR = m; }
	else {
		vec2 p = (floor(UV * 2000.0) + 0.5) - 1000.0, g = lf_grad(p), geo = lf_geol(p), dm = textureLod(lf_aux, lf_uv(p), 0.0).rg; vec4 zc = textureLod(lf_col, lf_uv(p), 0.0); float road = lf_road(p), gl = length(g), tb = lf_trail_bare(p, 0.0), cov0 = lf_cover(p, road);
		if (what == 0) {
			float cov = cov0 * (1.0 - tb) * (0.55 + 0.75 * smoothstep(0.3, 0.65, lf_noise(p / 2.4 + 13.0) * 0.6 + lf_noise(p / 1.2 + 2.0) * 0.4)), sg = lf_sage(p); cov *= (1.0 - smoothstep(0.03, 0.17, 1.0 - 1.0 / sqrt(1.0 + dot(g, g))) * 0.75) * smoothstep(0.80, 0.94, zc.a) * step(dm.x, 0.02);
			float ps = (1.0 - step(0.9, zc.a)) * (1.0 - step(0.45, zc.a) * step(zc.a, 0.8)) * step(dm.x, 0.02) * smoothstep(2.5, 6.0, road) * (1.0 - smoothstep(0.55, 0.95, gl)) * smoothstep(-84.0, -50.0, lf_height(p));      // чем дольше уступ не трогали, тем гуще
			float pc = lf_noise(p / 17.0 + 71.0) * 0.45 + lf_noise(LF_R1 * p / 5.1 + 9.0) * 0.35 + lf_noise(p / 1.5 + 27.0) * 0.20; cov = max(cov, ps * smoothstep(0.34, 0.56, pc) * 0.95);
			COLOR = vec4(cov * (1.0 - sg * 0.35), cov * smoothstep(0.1, 0.7, sg), lf_green(p), smoothstep(0.45, 0.6, lf_noise(p / 19.0 + 55.0)));
		} else {
			float st = step(0.9, zc.a), dump = smoothstep(0.3, 0.7, dm.x), pad = step(0.45, zc.a) * step(zc.a, 0.8) * (1.0 - dump), nest = lf_noise(p / 11.0 + 31.0) * 0.55 + lf_noise(p / 37.0 + 12.0) * 0.45;
			float shr = st * (smoothstep(0.46, 0.66, nest + geo.y * 0.34 - geo.x * 0.10) * (0.42 + 0.58 * geo.y) + 0.03) * smoothstep(7.0, 14.0, road) * (1.0 - smoothstep(0.55, 0.9, gl)) * (1.0 - tb);
			float verge = smoothstep(1.6, 3.5, road) * (1.0 - smoothstep(6.0, 15.0, road)), berm = (1.0 - st) * (1.0 - dump) * (1.0 - pad) * smoothstep(0.36, 0.64, nest) * 0.90;
			float cl = lf_noise(p / 4.3 + 77.0) * 0.6 + lf_noise(p / 1.9 + 5.0) * 0.4, clk = 0.12 + 1.5 * smoothstep(0.44, 0.74, cl);      // бурьян растёт куртинами в 2–5 м
			float wd = (verge * (0.06 + 0.64 * smoothstep(0.42, 0.66, nest)) * (1.0 - pad * 0.6) + st * (0.02 + 0.33 * smoothstep(0.56, 0.74, nest)) + berm + dump * (1.0 - dm.y) * smoothstep(0.50, 0.70, nest) * 0.35) * clk * smoothstep(1.2, 2.6, road) * (1.0 - smoothstep(0.75, 1.15, gl));
			float ns = lf_noise(p / 9.0 + 3.0) * 0.55 + lf_noise(p / 31.0 + 8.0) * 0.45, up = lf_height(p + g / max(gl, 0.01) * 6.0) - lf_height(p), pit = 0.22 + 0.78 * smoothstep(0.34, 0.62, ns) + 0.9 * smoothstep(1.5, 5.0, up - gl * 3.0);      // гнёзда; осыпь под уступом
			float open = smoothstep(0.8, 3.0, road) * (1.0 - smoothstep(0.85, 1.35, gl)) * (1.0 - pad), sn = mix(pit, geo.x * geo.x * smoothstep(0.35, 0.7, ns) * 0.9 + 0.03, st); sn = mix(sn, 0.15 + 0.85 * dm.y, dump) * open;
			float yd = pad * smoothstep(0.2, 1.4, road) * (0.28 + 0.34 * smoothstep(0.30, 0.72, lf_noise(p / 3.1 + 41.0) * 0.65 + lf_noise(p / 9.0 + 7.0) * 0.35));      // стоянка техники: дресва и щебень поверх укатанного грунта (эталон 25.12.2026)
			COLOR = vec4(shr, wd, sn, max(st * open * (1.0 - cov0), yd));
		}
		COLOR *= 1.0 - lf_town(p);
		COLOR *= smoothstep(1.0, 1.25, lf_roof(p));
		if (what == 0) COLOR *= 1.0 - wp_worked(p, lf_height(p));
		else { float wk = wp_worked(p, lf_height(p)); COLOR.rg *= 1.0 - wk; COLOR.b *= 1.0 - 0.93 * wk; }      // камни с площадки забоя сгребает бульдозер, остаётся редкая мелочь
		if (max(abs(p.x), abs(p.y)) > 994.0) COLOR = vec4(0.0);
	}
}
