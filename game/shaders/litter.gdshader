shader_type spatial;
render_mode cull_disabled, diffuse_burley, specular_schlick_ggx, alpha_to_coverage;
// Мелкий мусор у бордюров: листья, окурки, фантики, стаканчик
#include "res://shaders/litter_common.gdshaderinc"
void fragment() {
	vec3 c = vec3(0.5); float r = 0.85, a = 1.0, s = 0.3, mt = 0.0;
	if (kind == 0) { vec4 t = texture(tx_d, UV); a = t.a; float l = dot(t.rgb, vec3(0.3, 0.55, 0.15)); vec3 dry = mix(vec3(0.34, 0.20, 0.085), vec3(0.46, 0.33, 0.12), ic.x); dry = mix(dry, vec3(0.20, 0.115, 0.055), step(0.72, ic.y)); c = l / 0.10 * dry * mix(0.75, 1.15, ln2(UV * 90.0)); c = mix(c, t.rgb * vec3(1.15, 1.0, 0.7), step(ic.y, 0.10)); vec3 n = texture(tx_n, UV).rgb; NORMAL_MAP = vec3(n.xy, 1.0); NORMAL_MAP_DEPTH = 0.8; BACKLIGHT = c * 0.25; }
	else if (kind == 1) { c = COLOR.rgb * COLOR.rgb * mix(0.75, 1.05, ic.x); r = 0.9; }
	else if (kind == 3) { vec3 b = ic.x < 0.35 ? vec3(0.42, 0.030, 0.028) : (ic.x < 0.6 ? vec3(0.60, 0.38, 0.05) : (ic.x < 0.8 ? vec3(0.045, 0.12, 0.36) : vec3(0.70, 0.69, 0.66))); float w = step(0.32, UV.y) * step(UV.y, 0.66) * step(0.18, UV.x) * step(UV.x, 0.82), tx = step(0.52, ln2(UV * vec2(46.0, 14.0))); c = FRONT_FACING ? mix(b, vec3(0.72), w * tx) : vec3(0.56, 0.57, 0.58); r = FRONT_FACING ? 0.30 : 0.22; s = 0.6; c *= mix(0.7, 1.0, ln2(UV * 7.0 + ic.y * 9.0)); }
	else if (kind == 5) { c = mix(vec3(0.70, 0.69, 0.66), vec3(0.62, 0.56, 0.45), step(0.7, ic.x)); float ln = step(0.42, fract(UV.y * 21.0)) * step(0.10, UV.x) * step(UV.x, 0.62 + 0.3 * lh(vec2(floor(UV.y * 21.0), ic.y))) * step(0.25, lh(floor(vec2(UV.x * 70.0, UV.y * 21.0)))) * step(ic.x, 0.55); c *= 1.0 - 0.62 * ln * (1.0 - smoothstep(0.0008, 0.0035, fwidth(UV.y))); if (!FRONT_FACING) c *= 0.96; r = 0.86; }
	else if (kind == 6) { vec3 lb = ic.x < 0.4 ? vec3(0.45, 0.018, 0.022) : (ic.x < 0.7 ? vec3(0.020, 0.075, 0.26) : vec3(0.03, 0.20, 0.07)); float body = smoothstep(0.215, 0.225, UV.y) * (1.0 - smoothstep(0.765, 0.775, UV.y)), wv = step(abs(UV.y - 0.5 - 0.10 * sin(UV.x * 12.566)), 0.055); c = mix(vec3(0.80, 0.80, 0.81), mix(lb, vec3(0.78), wv * 0.92), body); mt = 0.92; r = mix(0.30, 0.24, body) + 0.10 * ln2(wpos.xz * 300.0); s = 0.5; }
	else if (kind == 8) { c = ic.x < 0.55 ? vec3(0.018, 0.085, 0.34) : (ic.x < 0.8 ? vec3(0.70, 0.70, 0.69) : vec3(0.42, 0.03, 0.02)); r = 0.42; s = 0.45; }
	else if (kind == 9 || kind == 13) { c = COLOR.rgb * (0.7 + 0.6 * ln2(UV * vec2(7.0, 5.0) + ic.x * 9.0)) * mix(0.8, 1.15, ic.x); r = 0.93; s = 0.2; }
	else if (kind == 10) { c = COLOR.rgb * mix(0.75, 1.2, ic.x) * (0.85 + 0.3 * ln2(UV * vec2(1.0, 9.0))); r = 0.62; s = 0.35; }
	else if (kind == 11) { c = COLOR.rgb * (0.82 + 0.36 * ln2(wpos.xz * 240.0)) * (1.0 - 0.18 * step(0.5, fract(UV.x * 26.0)) * step(0.62, lh(floor(UV * 3.0) + ic.y))); r = 0.94; s = 0.15; }
	else if (kind == 12) { float ln = step(0.45, fract(UV.y * 17.0)) * step(0.12, UV.x) * step(UV.x, 0.55 + 0.35 * lh(vec2(floor(UV.y * 17.0), ic.y))) * step(0.28, lh(floor(vec2(UV.x * 60.0, UV.y * 17.0)))) * step(ic.x, 0.7); c = COLOR.rgb * (0.9 + 0.2 * ln2(UV * 11.0 + ic.y * 7.0)); c *= 1.0 - 0.6 * ln * (1.0 - smoothstep(0.001, 0.004, fwidth(UV.y))); if (!FRONT_FACING) c *= 0.94; r = 0.86; s = 0.2; }
	else { float band = smoothstep(0.30, 0.32, UV.y) * (1.0 - smoothstep(0.72, 0.74, UV.y)); c = mix(vec3(0.68, 0.66, 0.62), vec3(0.26, 0.11, 0.05), band * step(0.5, fract(UV.y * 9.0 + ln2(UV * vec2(20.0, 5.0)) * 0.3) + 0.35)); if (!FRONT_FACING) c = vec3(0.50, 0.44, 0.36); c *= mix(0.6, 1.0, ln2(UV * vec2(9.0, 4.0))); r = 0.7; }
	c = mix(c, vec3(0.24, 0.20, 0.155), 0.22 * ln2(wpos.xz * 60.0)); c *= mix(1.0, 0.55, ground_wet); r = mix(r, 0.25, ground_wet * 0.8);
	ALPHA = a; ALPHA_SCISSOR_THRESHOLD = 0.4; ALPHA_ANTIALIASING_EDGE = 0.3; ALPHA_TEXTURE_COORDINATE = UV * 1024.0; ALBEDO = c * cloud_light(wpos); ROUGHNESS = r; SPECULAR = s; METALLIC = mt * (1.0 - 0.35 * ln2(wpos.xz * 90.0)); if (!FRONT_FACING) NORMAL = -NORMAL;
}
