shader_type spatial;
// Кожа лица по фото: внутри маски кожи (tools/heads/skin_mask.py) — фото, за её пределами (пряди, фон, рука на снимке) —
// ровный тон кожи. Текстура — без потерь, с повышением резкости (нерезкая маска) и чётким выбором мип-уровня.
// Кожа матовая (без бликов); микрорельеф пор — едва заметный. Форма губ исправляется в генераторе голов (heads2.py).
render_mode diffuse_burley, specular_schlick_ggx, sss_mode_skin;

uniform sampler2D photo : source_color, filter_linear_mipmap_anisotropic;
uniform sampler2D mask : hint_default_white, filter_linear;
uniform vec3 tone : source_color = vec3(0.84, 0.67, 0.55);
uniform sampler2D pores : hint_normal, filter_linear_mipmap_anisotropic, repeat_enable;
uniform float pores_k = 14.0;
uniform float pores_depth = 0.18;
uniform float sss = 0.1;
uniform float sharpen = 0.7;           // сила повышения резкости фото
void fragment() {
	vec2 ts = max(1.0 / vec2(textureSize(photo, 0)), fwidth(UV) * 0.75);
	vec3 c = texture(photo, UV, -0.5).rgb;
	vec3 blur = (texture(photo, UV + vec2(ts.x, 0.0)).rgb + texture(photo, UV - vec2(ts.x, 0.0)).rgb
		+ texture(photo, UV + vec2(0.0, ts.y)).rgb + texture(photo, UV - vec2(0.0, ts.y)).rgb) * 0.25;
	vec3 ph = clamp(c + (c - blur) * sharpen, 0.0, 1.0);
	float m = smoothstep(0.08, 0.92, texture(mask, UV).r);
	vec3 base = mix(tone, ph, m);
	ALBEDO = base;
	float rr = (base.r - base.g) / max(base.r, 0.05);
	float lips = smoothstep(0.30, 0.42, rr) * m;
	ROUGHNESS = mix(0.8, 0.6, lips);       // матовая кожа; губы — чуть глаже
	SPECULAR = mix(0.18, 0.26, lips);
	NORMAL_MAP = texture(pores, UV * pores_k).rgb;
	NORMAL_MAP_DEPTH = pores_depth * (1.0 - 0.7 * lips);
	SSS_STRENGTH = sss;
}
