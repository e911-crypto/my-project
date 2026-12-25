// Помещения: рассеянный свет рассчитан заранее (Cycles) отдельно для светильников («эл») и небосвода («небо») —
// крупные поверхности берут его из карт света (UV2), мелкие предметы — из вершин (CUSTOM0/1). Прямое солнце и отражения — в реальном времени.
// Плитка строится расчётом: у каждой плитки свой сдвиг рисунка, тон и наклон, шов с фаской — без повторов и размытия.
uniform vec4 tint : source_color = vec4(1.0);
uniform sampler2D t_d : source_color, filter_linear_mipmap_anisotropic, repeat_enable, hint_default_white;
uniform sampler2D t_n : hint_normal, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D t_q : filter_linear_mipmap_anisotropic, repeat_enable, hint_default_white;
uniform int uv_mode = 0;             // 0 — по осям здания, 1 — развёртка, 2 — развёртка скана (t_q: r — затенение, g — шероховатость, b — металл)
uniform float scale = 1.0;
uniform float nk = 1.0;
uniform float rough = 0.5;
uniform float metal = 0.0;
uniform int grain = 0;
uniform vec4 tile = vec4(0.0);       // ширина, высота, шов, фаска
uniform vec2 tile_o = vec2(0.0);
uniform vec3 grout : source_color = vec3(0.5);
uniform float tile_var = 0.0;
uniform float tile_tilt = 0.0;
uniform float piece_var = 0.0;
uniform float glow_k = 0.0;          // свечение: доля от k_lamp
uniform float dark = 1.0;
uniform float trans = 0.0;
#ifdef FROST
uniform float frost_a = 0.86;      // матовое стекло: непрозрачность
#endif
uniform sampler2D lm_e : filter_linear, repeat_disable, hint_default_black;
uniform sampler2D lm_s : filter_linear, repeat_disable, hint_default_black;
uniform vec3 k_el = vec3(1.0);       // сила светильников
uniform vec3 k_sky = vec3(0.5);      // яркость неба сейчас
uniform float e_avg = 0.05;          // средняя освещённость помещения (для затенения отражений)
uniform float k_lamp = 10.0;
uniform vec2 mx = vec2(1.0);         // наибольший свет в вершинах (эл, небо) — распаковка
uniform int src_mode = 0;            // 0 — свет в вершинах, 1 — карта света, 2 — подвижный предмет (средний свет помещения)
uniform vec2 e_dyn = vec2(0.03, 0.05);
uniform bool rough_only = false;
varying vec3 lp; varying vec3 ln; varying vec3 ve; varying vec3 vs;

void vertex() {
	lp = VERTEX; ln = NORMAL;
	if (src_mode == 0) { ve = CUSTOM0.rgb * CUSTOM0.a * CUSTOM0.a * mx.x; vs = CUSTOM1.rgb * CUSTOM1.a * CUSTOM1.a * mx.y; }
	else if (src_mode == 2) { float u = 0.72 + 0.42 * normalize(mat3(MODEL_MATRIX) * NORMAL).y; ve = vec3(e_dyn.x * u); vs = vec3(e_dyn.y * u); }
}
float h21(vec2 p) { vec3 q = fract(vec3(p.xyx) * 0.1031); q += dot(q, q.yzx + 33.33); return fract((q.x + q.y) * q.z); }
void fragment() {
	vec3 an = abs(ln); vec3 T; vec3 B; vec2 uv; vec3 n0 = normalize(ln); float w = 1.0; vec3 alb = tint.rgb; float ao = 1.0; float r = rough; float m = metal; vec3 nd = n0;
	if (uv_mode == 0) {
		// главная ось грани; u — вдоль волокна
		if (an.y >= an.x && an.y >= an.z) { uv = (grain == 2) ? lp.zx : lp.xz; T = (grain == 2) ? vec3(0, 0, 1) : vec3(1, 0, 0); B = (grain == 2) ? vec3(1, 0, 0) : vec3(0, 0, 1); }
		else if (an.x >= an.z) { uv = (grain == 1) ? lp.yz : lp.zy; T = (grain == 1) ? vec3(0, 1, 0) : vec3(0, 0, 1); B = (grain == 1) ? vec3(0, 0, 1) : vec3(0, 1, 0); }
		else { uv = (grain == 1) ? lp.yx : lp.xy; T = (grain == 1) ? vec3(0, 1, 0) : vec3(1, 0, 0); B = (grain == 1) ? vec3(1, 0, 0) : vec3(0, 1, 0); }
	} else {
		uv = UV; vec3 dp1 = dFdx(lp); vec3 dp2 = dFdy(lp); vec2 d1 = dFdx(UV); vec2 d2 = dFdy(UV);
		vec3 a = cross(dp2, n0); vec3 b = cross(n0, dp1); T = a * d1.x + b * d2.x; B = a * d1.y + b * d2.y; float dm = max(dot(T, T), dot(B, B)); float k = dm > 1e-16 ? inversesqrt(dm) : 0.0; T *= k; B *= -k;
	}
	vec2 tuv = uv / scale; vec2 gx = dFdx(tuv); vec2 gy = dFdy(tuv);
	if (tile.x > 0.0) {
		vec2 q = (uv - tile_o) / tile.xy; vec2 id = floor(q); vec2 f = (q - id) * tile.xy; vec2 e = min(f, tile.xy - f); float d = min(e.x, e.y) - tile.z * 0.5; float px = max(fwidth(uv.x) + fwidth(uv.y), 1e-5) * 0.7;
		vec2 h = vec2(h21(id + 3.7), h21(id.yx + 11.3)); tuv += h * 7.0; if (h.x > 0.5) { tuv = -tuv; gx = -gx; gy = -gy; }
		float body = clamp(d / px + 0.5, 0.0, 1.0); alb *= 1.0 + (h.y - 0.5) * 2.0 * tile_var;
		vec2 s = sign(f - tile.xy * 0.5); float bev = (1.0 - smoothstep(0.0, tile.w, d)) * step(0.0, d) * clamp(tile.w / px, 0.0, 1.0);
		vec3 bd = (e.x < e.y) ? T * s.x : B * s.y; nd = normalize(nd + bd * bev * 0.9 + (T * (h.x - 0.5) + B * (h.y - 0.5)) * 2.0 * tile_tilt * body);
		vec4 c = textureGrad(t_d, tuv, gx, gy); alb = mix(grout, alb * c.rgb, body); r = mix(0.92, r, body); w = body; ao = mix(0.72, 1.0, body);
	} else {
		vec4 c = textureGrad(t_d, tuv, gx, gy); alb *= c.rgb;
	}
	vec3 q3 = textureGrad(t_q, tuv, gx, gy).rgb;
	if (uv_mode == 2) { r = clamp(q3.g * rough * 2.0, 0.05, 1.0); if (rough_only) m = 0.0; else { ao = q3.r; m = q3.b * metal; } }
	else if (uv_mode == 0) r = clamp(r * mix(1.0, sqrt(q3.r / 0.70), w), 0.02, 1.0);
	vec3 tn = textureGrad(t_n, tuv, gx, gy).xyz * 2.0 - 1.0; tn.xy *= nk * w; tn.z = sqrt(max(1.0 - dot(tn.xy, tn.xy), 0.05));
	nd = normalize(nd * tn.z + T * tn.x + B * tn.y);
	if (piece_var > 0.0) { alb *= 1.0 + (UV.x - 0.5) * 2.0 * piece_var; }
	vec3 e_l; vec3 e_s;
	if (src_mode == 1) { e_l = texture(lm_e, UV2).rgb; e_s = texture(lm_s, UV2).rgb; } else { e_l = ve; e_s = vs; }
	vec3 irr = e_l * k_el + e_s * k_sky;
	// рельеф: свет в помещении идёт в основном сверху
	irr *= clamp(1.0 + dot(nd - n0, vec3(0.0, 0.75, 0.0)) + (dot(nd, n0) - 1.0) * 0.5, 0.25, 1.6);
	float occ = clamp(dot(irr, vec3(0.333)) / max(dot(k_el, vec3(0.333)) * e_avg, 1e-4), 0.0, 1.4); occ = mix(0.3, 1.0, clamp(occ / 0.45, 0.0, 1.0));      // гасим отражение только в глубокой тени: стоящие грани и так темнее пола
	ALBEDO = alb * mix(1.0, occ, m) * dark; ROUGHNESS = r; METALLIC = m; SPECULAR = 0.5 * occ;
	if (!FRONT_FACING) nd = -nd;
	NORMAL = normalize((VIEW_MATRIX * MODEL_MATRIX * vec4(nd, 0.0)).xyz);
	IRRADIANCE = vec4(irr, 1.0); AO = ao; AO_LIGHT_AFFECT = 0.4;
	if (glow_k > 0.0) EMISSION = alb * glow_k * k_lamp;
	if (trans > 0.0) { BACKLIGHT = alb * trans; IRRADIANCE.rgb += k_sky * trans * 0.6; }      // ткань просвечивает: небо за шторой
#ifdef FROST
	ALPHA = frost_a;
#endif
}
