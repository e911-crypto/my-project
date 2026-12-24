shader_type spatial;
// Скала из фотосканов настоящих стен (Poly Haven, CC0): геометрия и трещины — со скана; цвет приведён к породе карьера, пласты идут сквозь все куски по высоте
// в мире, поэтому одинаковые куски выглядят по-разному. Пыль и мелочь на полках, сырость, снег, гололёд, тень облаков — как у остальной земли.
render_mode cull_disabled, diffuse_burley, specular_schlick_ggx;
#include "res://shaders/ground_water.gdshaderinc"
#include "res://shaders/dump_ground.gdshaderinc"
#include "res://shaders/land_fields.gdshaderinc"
#include "res://shaders/snow_layer.gdshaderinc"
#include "res://shaders/cloud_shadow.gdshaderinc"
global uniform float ground_snow;
uniform sampler2D s_d : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D s_n : hint_normal, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D s_a : filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D det_n : hint_normal, filter_linear_mipmap_anisotropic, repeat_enable;      // мелкая шероховатость вблизи
uniform sampler2D det_d : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform float lum = 0.2;         // средняя светлота скана
uniform float sun_k = 0.0;
uniform vec3 haze_col = vec3(0.45, 0.52, 0.58);
uniform float haze_d = 0.0002;
varying vec3 wp;
varying vec3 wn;
varying flat float mir;      // зеркальный кусок: движок считает его лицевую сторону изнанкой
uniform float keep = 0.38;     // сколько своего цвета остаётся у скана

void vertex() { wp = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz; wn = normalize(mat3(MODEL_MATRIX) * NORMAL); mir = sign(determinant(mat3(MODEL_MATRIX))); }

void fragment() {
	vec3 c = texture(s_d, UV).rgb, a = texture(s_a, UV).rgb, nm = texture(s_n, UV).rgb; vec3 nt = nm * 2.0 - 1.0; nt.z = sqrt(max(1.0 - dot(nt.xy, nt.xy), 0.0));
	vec3 N0 = NORMAL * mir, nw0 = normalize((INV_VIEW_MATRIX * vec4(N0, 0.0)).xyz); float dist = length(VERTEX), nr = 1.0 - smoothstep(6.0, 28.0, dist);
	vec3 nv = normalize(TANGENT * nt.x + BINORMAL * nt.y + N0 * nt.z);
	float dl = 1.0; float cut = step(4.0, UV.x);
	if (cut > 0.5) {      // торец куска: видна только щель между глыбами — порода по осям мира, в тени
		vec3 bw = pow(abs(nw0), vec3(5.0)); bw /= bw.x + bw.y + bw.z; vec3 q = wp / 2.4; c = (texture(det_d, q.zy).rgb * bw.x + texture(det_d, q.xz).rgb * bw.y + texture(det_d, q.xy).rgb * bw.z) * lum / 0.30; a = vec3(0.55, 0.95, 0.0); nv = N0;
	}
	if (nr > 0.01) {      // вблизи — зерно камня по трём осям
		vec3 bw = pow(abs(nw0), vec3(5.0)); bw /= bw.x + bw.y + bw.z; vec3 q = wp / 1.1;
		vec2 gx = texture(det_n, q.zy).rg * 2.0 - 1.0, gy = texture(det_n, q.xz).rg * 2.0 - 1.0, gz = texture(det_n, q.xy).rg * 2.0 - 1.0;
		vec3 g = vec3(0.0, gx.y, -gx.x) * bw.x + vec3(-gy.x, 0.0, gy.y) * bw.y + vec3(-gz.x, gz.y, 0.0) * bw.z; nv = normalize(nv - (VIEW_MATRIX * vec4(g, 0.0)).xyz * 0.45 * nr);
		dl = dot(texture(det_d, q.zy).rgb * bw.x + texture(det_d, q.xz).rgb * bw.y + texture(det_d, q.xy).rgb * bw.z, vec3(0.333)) / 0.30; dl = mix(1.0, clamp(dl, 0.6, 1.5), 0.55 * nr);
	}
	vec3 n = normalize((INV_VIEW_MATRIX * vec4(nv, 0.0)).xyz); float l = dot(c, vec3(0.30, 0.55, 0.15));
	// мох и ржавый загар → порода карьера: свой цвет скана остаётся на треть
	c = mix(vec3(l) * vec3(1.10, 1.0, 0.86), c, keep) * clamp(0.265 / lum, 0.6, 2.2); c.g = min(c.g, c.r * 0.985);
	// пласты: мощность 0,8–4 м, пологая волна, прослои аргиллита темнее; пятна выветривания
	float sy = wp.y + (lf_noise(wp.xz / 120.0) - 0.5) * 7.0 + (lf_noise(wp.xz / 23.0) - 0.5) * 1.1, band = lf_noise(vec2(sy * 0.42, 7.0)) * 0.6 + lf_noise(vec2(sy * 1.35, 3.0)) * 0.4;
	vec3 st = mix(vec3(0.74, 0.75, 0.77), vec3(1.20, 1.16, 1.08), smoothstep(0.28, 0.72, band)); st *= mix(vec3(0.96, 1.0, 1.04), vec3(1.08, 1.0, 0.88), smoothstep(0.35, 0.75, lf_noise(wp.xz / 37.0 + 11.0)));
	st = mix(st, vec3(0.46, 0.47, 0.50), smoothstep(0.76, 0.84, lf_noise(vec2(sy * 0.55, 41.0))) * 0.7); st *= 0.80 + 0.40 * lf_noise(vec2(wp.x + wp.z, wp.y * 1.6) / 9.0 + 31.0);
	st *= mix(1.0, 0.66, smoothstep(0.62, 0.80, lf_noise(vec2((wp.x - wp.z) / 1.7, wp.y / 9.0 + 3.0))) * smoothstep(0.35, 0.0, n.y));      // потёки воды сверху вниз
	c *= st * dl;
	float hg = wp.y - lf_height(wp.xz), foot = 1.0 - smoothstep(0.0, 0.9, hg + (l / lum - 1.0) * 0.5);      // у грунта — налёт и мелочь
	float led = smoothstep(0.45, 0.88, n.y + (0.5 - a.r) * 0.35); c = mix(c, vec3(0.30, 0.262, 0.212) * (0.7 + 0.6 * clamp(l / lum, 0.4, 1.6)), max(led * 0.72, foot * 0.45));
	c *= mix(0.45, 1.0, smoothstep(0.05, 0.75, a.r));
	float wet = clamp(ground_wet, 0.0, 1.0), rgh = mix(clamp(a.g, 0.72, 1.0), 0.42, wet); c *= mix(1.0, 0.55, wet);
	float sn = 0.0; if (snow_state.x > 0.001) { sn = smoothstep(0.42, 0.72, n.y + (0.5 - a.r) * 0.3 + sw_base(wp.xz) * 0.25) * smoothstep(0.01, 0.08, sw_base(wp.xz)); c = mix(c, vec3(0.80, 0.82, 0.86), sn); rgh = mix(rgh, 0.85, sn); nv = normalize(mix(nv, N0, sn * 0.7)); }
	float ic = snow_state.y * (1.0 - sn) * smoothstep(-0.2, 0.5, n.y); c *= mix(1.0, 0.7, ic); rgh = mix(rgh, 0.12, ic); c = clamp(c, vec3(0.015), vec3(0.85));
	float cl = cloud_light(wp); ALBEDO = min(c * cl, vec3(1.0)); ROUGHNESS = rgh; SPECULAR = 0.35; NORMAL = nv; AO = a.r; AO_LIGHT_AFFECT = 0.35;
	EMISSION = cl * c * vec3(0.27, 0.235, 0.195) * (0.12 + 0.88 * clamp(1.0 - n.y, 0.0, 1.0)) * a.r * sun_k * (1.0 - sn);
	float od = dist * haze_d + max(dist - 900.0, 0.0) * 0.00010; FOG = vec4(haze_col, 1.0 - exp(-od));
}
