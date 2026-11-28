shader_type spatial;
render_mode cull_back, depth_draw_opaque;
// Покрытие технологических дорог: щебень с рельефом, накатанные колеи, россыпь по кромке,
// неровный естественный край (отсечение по шуму), снег по обочинам.
// COLOR.r — близость к кромке (0 — край, 1 — полотно); COLOR.g — выраженность колей (0 на сопряжениях).

uniform sampler2D gravel : repeat_enable, filter_linear_mipmap_anisotropic;
uniform sampler2D gravel_n : hint_normal, repeat_enable, filter_linear_mipmap_anisotropic;
uniform sampler2D noise_tex : repeat_enable, filter_linear_mipmap;
uniform vec3 tint : source_color = vec3(0.6, 0.54, 0.47);
uniform vec3 track_tint : source_color = vec3(0.4, 0.36, 0.32);
uniform float snow = 0.45;
uniform float wet = 0.0;
varying vec3 wpos;

void vertex() {
	wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	vec2 uvw = wpos.xz * 0.16;
	float g1 = texture(gravel, uvw).r;
	float g2 = texture(gravel, uvw * 0.27 + vec2(0.37, 0.11)).r;
	float n = texture(noise_tex, wpos.xz * 0.021).r;      // крупные пятна
	float n2 = texture(noise_tex, wpos.xz * 0.13 + vec2(0.5)).r;   // мелкая неровность края
	float edge = COLOR.r;
	float across = UV.x;
	// четыре колеи (по две на полосу), размытые и слегка «гуляющие»
	float wob = (texture(noise_tex, vec2(UV.y * 0.05, 0.3)).r - 0.5) * 0.02;
	float tr = 0.0;
	tr += exp(-pow((across - 0.17 - wob) / 0.04, 2.0));
	tr += exp(-pow((across - 0.36 - wob) / 0.04, 2.0));
	tr += exp(-pow((across - 0.64 + wob) / 0.04, 2.0));
	tr += exp(-pow((across - 0.83 + wob) / 0.04, 2.0));
	tr = clamp(tr, 0.0, 1.0) * COLOR.g;
	float stone = mix(g1, g2, 0.45);
	vec3 col = tint * (0.72 + stone * 0.5) * (0.88 + n * 0.24);
	// накат: темнее, плотнее, меньше щебня
	col = mix(col, track_tint * (0.85 + stone * 0.2), tr * (0.55 + 0.35 * n));
	// между колеями и у кромки — рыхлая светлая россыпь
	float loose = (1.0 - tr) * COLOR.g * smoothstep(0.4, 0.75, g2);
	col = mix(col, col * 1.18, loose * 0.35);
	// снег: по обочинам и пятнами между колеями, на накате — счищен
	float sn = smoothstep(0.45, 0.85, (1.0 - edge) * 0.9 + n * 0.55 - tr * 0.9 + (1.0 - COLOR.g) * 0.05) * snow * 1.6;
	sn = clamp(sn, 0.0, 1.0);
	col = mix(col, vec3(0.86, 0.88, 0.92), sn);
	ALBEDO = col;
	ROUGHNESS = mix(mix(0.96, 0.78, tr * 0.6), 0.55, wet * 0.8);
	NORMAL_MAP = texture(gravel_n, uvw).rgb;
	NORMAL_MAP_DEPTH = 1.1 * (1.0 - sn * 0.8) * (1.0 - tr * 0.5);
	// естественная неровная кромка
	ALPHA = edge * 1.25 + (n2 - 0.5) * 0.9;
	ALPHA_SCISSOR_THRESHOLD = 0.5;
}
