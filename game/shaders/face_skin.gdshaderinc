uniform sampler2D photo : source_color, filter_linear_mipmap_anisotropic;
uniform sampler2D mask : hint_default_white, filter_linear;
uniform vec3 tone : source_color = vec3(0.84, 0.67, 0.55);
uniform sampler2D pores : hint_normal, filter_linear_mipmap_anisotropic, repeat_enable;
uniform float pores_k = 14.0;
uniform float pores_depth = 0.18;
uniform float sss = 0.1;
uniform float sharpen = 0.7;           // сила повышения резкости фото
uniform float fill = 0.0;              // мягкая заливка: кожа просвечивает, тени лица не уходят в черноту
uniform float philtrum_lift = 0.0;     // 0..1: убрать запечённую на фото тень под носом над верхней губой (не «усы»)
uniform sampler2D phil_mask : hint_default_black, filter_linear;
uniform float liner_k = 0.0;           // окантовка век: тонкая тёмная кромка у глазного яблока (верхнее веко — плотнее)
uniform vec3 eye_cl = vec3(0.031, 0.0026, 0.064);
uniform vec3 eye_cr = vec3(-0.031, 0.0026, 0.064);
uniform float eye_rad = 0.0125;
varying vec3 hp;
void vertex() { hp = VERTEX; }
void fragment() {
	vec2 ts = max(1.0 / vec2(textureSize(photo, 0)), fwidth(UV) * 0.75);
	vec3 c = texture(photo, UV, -0.5).rgb;
	vec3 blur = (texture(photo, UV + vec2(ts.x, 0.0)).rgb + texture(photo, UV - vec2(ts.x, 0.0)).rgb
		+ texture(photo, UV + vec2(0.0, ts.y)).rgb + texture(photo, UV - vec2(0.0, ts.y)).rgb) * 0.25;
	vec3 ph = clamp(c + (c - blur) * sharpen, 0.0, 1.0);
	float m = smoothstep(0.08, 0.92, texture(mask, UV).r);
	vec3 base = mix(tone, ph, m);
	float pw = 0.0;
	if (philtrum_lift > 0.0) {
		// губной желобок и низ носа (оси головы): ровный тон кожи вместо тени и растянутых ноздрей с фото (без «усов»);
		// мелкая фактура фото сохраняется (отношение к размытому)
		float w = texture(phil_mask, UV).r * philtrum_lift;   // маска по фото: кожа между носом и губой (губы не входят)
		float det = clamp(dot(c, vec3(0.333)) / max(dot(blur, vec3(0.333)), 0.03), 0.9, 1.1);
		base = mix(base, mix(base * 1.25, tone * 0.97 * det, 0.6), w);
		pw = w;
	}

	if (liner_k > 0.0) {
		float ln = 0.0;
		for (int k = 0; k < 2; k++) {
			vec3 ec = k == 0 ? eye_cl : eye_cr;
			vec3 dv = hp - ec;
			float d = length(dv) - eye_rad;
			float up = smoothstep(-0.004, 0.003, dv.y);                       // верхнее веко
			float wdt = mix(0.0007, 0.0024, up);
			float a = (1.0 - smoothstep(wdt * 0.5, wdt, d)) * step(-0.0006, d) * smoothstep(0.004, 0.009, dv.z);
			// к внешнему уголку линия на верхнем веке чуть длиннее и плотнее
			ln = max(ln, a * mix(0.6, 1.0, up));
		}
		// под нижним веком — чистая кожа (нарисованные на фото ресницы и тушь размазывались по 3D-веку)
		float lowc = 0.0;
		for (int k = 0; k < 2; k++) {
			vec3 ec = k == 0 ? eye_cl : eye_cr;
			vec3 dv = hp - ec;
			float d = length(dv) - eye_rad;
			float below = smoothstep(0.001, -0.003, dv.y);
			lowc = max(lowc, below * (1.0 - smoothstep(0.0035, 0.0065, d)) * step(-0.0006, d) * smoothstep(0.004, 0.009, dv.z));
		}
		vec3 clean = mix(tone, blur, 0.35) * 1.02;
		base = mix(base, clean, lowc * 0.85);
		base = mix(base, vec3(0.035, 0.025, 0.022), clamp(ln * liner_k, 0.0, 1.0));
	}
	ALBEDO = base;
	float rr = (base.r - base.g) / max(base.r, 0.05);
	float lips = smoothstep(0.30, 0.42, rr) * m;
	ROUGHNESS = mix(0.8, 0.6, lips);       // матовая кожа; губы — чуть глаже
	SPECULAR = mix(0.18, 0.26, lips);
	if (pw > 0.0) {                       // под носом поверхность освещается как щёки (нормаль — вперёд и вверх)
		vec3 nf = normalize((VIEW_MATRIX * vec4(normalize((MODEL_MATRIX * vec4(0.0, 0.55, 1.0, 0.0)).xyz), 0.0)).xyz);
		NORMAL = normalize(mix(NORMAL, nf, pw * 0.7));
		AO = 1.0; AO_LIGHT_AFFECT = 0.0;
	}
	NORMAL_MAP = texture(pores, UV * pores_k).rgb;
	NORMAL_MAP_DEPTH = pores_depth * (1.0 - 0.7 * lips);
	SSS_STRENGTH = sss;
	EMISSION = base * fill;
}
