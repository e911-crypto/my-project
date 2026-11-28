shader_type spatial;
// Рельеф: трипланарная скала на откосах, грунт/щебень на площадках, снег на ровных участках.
// Цвет вершины — порода/зона (слои по глубине), альфа — коэффициент снегонакопления.
render_mode diffuse_burley, specular_schlick_ggx;

uniform sampler2D tex_rock : filter_linear_mipmap, repeat_enable;
uniform sampler2D tex_rock_n : hint_normal, filter_linear_mipmap, repeat_enable;
uniform sampler2D tex_grain : filter_linear_mipmap, repeat_enable;
uniform sampler2D tex_ground_n : hint_normal, filter_linear_mipmap, repeat_enable;
uniform sampler2D tex_pebble : filter_linear_mipmap, repeat_enable;
uniform float snow = 0.0;

varying vec3 wpos;
varying vec3 wnrm;

void vertex() {
	wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	wnrm = normalize((MODEL_MATRIX * vec4(NORMAL, 0.0)).xyz);
}

vec3 tri(sampler2D t, vec3 p, vec3 bw, float s) {
	return texture(t, p.zy * s).rgb * bw.x + texture(t, p.xz * s).rgb * bw.y + texture(t, p.xy * s).rgb * bw.z;
}

void fragment() {
	vec3 n = normalize(wnrm);
	float slope = 1.0 - n.y;
	vec3 bw = pow(abs(n), vec3(4.0)); bw /= (bw.x + bw.y + bw.z);
	float rk = smoothstep(0.18, 0.42, slope);
	// скала: трещины + зернистость
	float cr = tri(tex_rock, wpos, bw, 0.06).r;
	float gr = tri(tex_grain, wpos, bw, 0.11).r;
	float rockv = 0.55 + (cr - 0.5) * 0.7 + (gr - 0.5) * 0.35;
	// грунт: мелкий щебень + крупные пятна
	float pb = texture(tex_pebble, wpos.xz * 0.25).r;
	float g1 = texture(tex_grain, wpos.xz * 0.15).r, g2 = texture(tex_grain, wpos.xz * 0.012).r;
	float groundv = 0.55 + (pb - 0.5) * 0.25 + (g1 - 0.5) * 0.3 + (g2 - 0.5) * 0.35;
	float v = mix(groundv, rockv, rk);
	vec3 col = COLOR.rgb * v * 1.75;
	// снег — на пологих участках, пятнами, с учётом зоны
	float patchy = texture(tex_grain, wpos.xz * 0.02).r;
	float sn = snow * COLOR.a * (1.0 - smoothstep(0.08, 0.3, slope)) * smoothstep(0.35, 0.75, patchy + snow * 0.3);
	sn = clamp(sn * 1.2, 0.0, 0.92);
	col = mix(col, vec3(0.9, 0.93, 0.97) * (0.93 + g1 * 0.1), sn);
	ALBEDO = col;
	ROUGHNESS = mix(0.95, 0.6, sn);
	// нормали: трипланарные карты для скалы, планарные для грунта
	vec3 nr = tri(tex_rock_n, wpos, bw, 0.06);
	vec3 ng = texture(tex_ground_n, wpos.xz * 0.25).rgb;
	NORMAL_MAP = mix(mix(ng, nr, rk), vec3(0.5, 0.5, 1.0), sn * 0.8);
	NORMAL_MAP_DEPTH = mix(0.6, 1.4, rk);
}
