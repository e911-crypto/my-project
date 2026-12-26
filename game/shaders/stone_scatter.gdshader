shader_type spatial;
// Россыпь камня вокруг камеры (StoneField): место, размер и поворот каждого обломка считаются здесь по картам местности — в карьере густо и гнёздами,
// у подошвы откосов осыпью, на отвале по рыхлости, в степи только на щебнистых гребнях; дороги, колеи и площадки чистые.
render_mode diffuse_burley, specular_schlick_ggx;
#include "res://shaders/ground_water.gdshaderinc"
#include "res://shaders/dump_ground.gdshaderinc"
#include "res://shaders/land_fields.gdshaderinc"
#include "res://shaders/land_ground.gdshaderinc"
#include "res://shaders/stone_look.gdshaderinc"
#include "res://shaders/road_rough.gdshaderinc"
uniform vec4 ring;          // появление и исчезновение по расстоянию, м
uniform vec2 size_m;        // размер от и до, м
uniform float jitter;
uniform float inv_n = 0.001;
uniform float bare_k = 0.0;      // мелкие камни и на голом грунте степи
uniform float road_k = 0.0;      // дресва 1–5 см: лежит и на дороге — у кромки и между колеями, где колёса её не раскатали
uniform sampler2D vm_b : filter_linear, repeat_disable, hint_default_black;      // VegMap: кусты, сухостой, камни, голый грунт
uniform vec4 nr_area = vec4(0.0);
uniform vec4 nr_hole = vec4(1e9);

// Случайные числа камня — целочисленные (Jarzynski, Olano, pcg2d): на любой видеокарте и на процессоре (StoneSense.hash2) выходят одни и те же, поэтому колесо наезжает на тот камень, который виден
uvec2 ss_hash(ivec2 k, int id) {
	uvec2 v = uvec2(k) + uvec2(uint(id) * 7919u, 0u); v = v * 1664525u + 1013904223u; v.x += v.y * 1664525u; v.y += v.x * 1664525u; v ^= v >> uvec2(16u); v.x += v.y * 1664525u; v.y += v.x * 1664525u; v ^= v >> uvec2(16u); return v;
}

void vertex() {
	vec4 mv = INSTANCE_CUSTOM;      // что сделали колёса: сдвиг x, высота, сдвиг z, поворот (> 0,5 — камня здесь больше нет); нетронутый камень — нули
	vec2 o = MODEL_MATRIX[3].xz; uvec2 hw = ss_hash(ivec2(floor(o * 64.0 + 0.5)), INSTANCE_ID); vec2 r = vec2(float(hw.x & 65535u), float(hw.x >> 16u)) / 65535.0, r2 = vec2(float(hw.y & 65535u) / 65535.0, float((hw.y >> 16u) & 255u) / 255.0);
	vec2 p = o + (r - 0.5) * jitter; float r3 = float(hw.y >> 24u) / 255.0, d = distance(p, MAIN_CAM_INV_VIEW_MATRIX[3].xz);
	float fade = smoothstep(ring.x, ring.y, d + 0.05) * (1.0 - smoothstep(ring.z, ring.w, d)); bool on = fade > 0.02 && max(abs(p.x), abs(p.y)) < 990.0 && !(p.x > nr_hole.x && p.y > nr_hole.y && p.x < nr_hole.z && p.y < nr_hole.w);
	vec2 g = vec2(0.0), dm = vec2(0.0); float h = 0.0; vec4 zc = vec4(0.0); wp = vec3(0.0); wn = vec3(0.0, 1.0, 0.0); rel = 0.0; tone = stone_tone(o);
	if (on) { vec4 vm = textureLod(vm_b, (p + 1000.0) / 2000.0, 0.0); float dn = vm.b + vm.a * bare_k;
		if (road_k > 0.0) { float e = -lf_road(p), nz = 0.35 + 1.1 * smoothstep(0.38, 0.68, lf_noise(p / 1.7 + 19.0) * 0.6 + lf_noise(p / 5.1 + 4.0) * 0.4); dn = max(dn, road_k * nz * max(smoothstep(-5.0, -0.5, e) * (1.0 - smoothstep(1.2, 3.0, e)), 0.38 * smoothstep(4.6, 5.3, e) * (1.0 - smoothstep(6.2, 7.0, e)))); }
		on = (float(INSTANCE_ID) + 0.5) * inv_n < dn * (1.0 - lf_town(p)) * (dot(abs(mv), vec4(1.0)) > 0.0 ? 1.0 : 1.0 - smoothstep(0.08, 0.3, gw_tracks(vec3(p.x, 0.0, p.y)))); on = on && mv.w < 0.5; p += mv.xz; r.x += mv.w; }
	if (on) {
		g = lf_grad(p); h = lf_height(p); zc = textureLod(lf_col, lf_uv(p), 0.0); dm = textureLod(lf_aux, lf_uv(p), 0.0).rg;
	}
	if (!on) VERTEX = vec3(0.0, -1000.0, 0.0);
	else {
		float sz = mix(size_m.x, size_m.y, pow(r2.x, 2.0)) * fade; vec3 up3 = normalize(vec3(-g.x, 1.6, -g.y)), fx = normalize(vec3(cos(r.x * 6.283), (r2.y - 0.5) * 0.7, sin(r.x * 6.283))); fx = normalize(fx - up3 * dot(fx, up3) * 0.8);
		vec3 uy = normalize(up3 - fx * dot(up3, fx)), fz = cross(fx, uy), L = VERTEX * vec3(0.8 + 0.5 * r.y, 0.62 + 0.4 * r2.y, 0.8 + 0.45 * r3); mat3 R = mat3(fx, uy, fz); vec3 nw = normalize(vec3(-g.x, 1.0, -g.y));
		float near = nr_area.z > 0.0 ? 1.0 - smoothstep(0.6, 0.92, max(abs(p.x - nr_area.x), abs(p.y - nr_area.y)) / nr_area.z) : 0.0, dy = near > 0.0 ? lg_relief(vec3(p.x, h, p.y), nw, zc, dm, 0.25) * near : 0.0;
		wp = vec3(p.x, h, p.y) + nw * dy + vec3(0.0, sf_height(p) + sz * 0.10 + (road_k > 0.0 ? max(0.0, mix(-0.10, 0.13, smoothstep(0.0, 1.6, -lf_road(p))) + rr_h(p) * smoothstep(0.6, 1.2, -lf_road(p))) : 0.0) + mv.y, 0.0) + R * L * sz; wn = normalize(R * (NORMAL / vec3(1.0, 0.8, 1.0))); rel = L.y + 0.16;
		float lum = max(dot(zc.rgb, vec3(0.3, 0.59, 0.11)), 0.1); COLOR = vec4(mix(vec3(1.0), zc.rgb / lum, 0.80) * mix(0.70, 1.12, r2.y) * mix(1.0, clamp(lum / 0.46, 0.72, 1.2), 0.7), 1.0);
		VERTEX = inverse(mat3(MODEL_MATRIX)) * (wp - MODEL_MATRIX[3].xyz); NORMAL = wn;
	}
}
