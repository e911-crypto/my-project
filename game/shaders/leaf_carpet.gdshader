shader_type spatial;
#ifdef PSHADOW
render_mode blend_mul, depth_draw_never, cull_disabled, ambient_light_disabled, fog_disabled, specular_disabled;
stencil_mode read, write, compare_not_equal, 1;
uniform vec3 sun_dir = vec3(0.35, 0.45, -0.3);      // своя тень листа (ParticleShadows)
#else
render_mode cull_disabled, diffuse_burley, specular_schlick_ggx, alpha_to_coverage;
#endif
// Опавшая листва вокруг камеры: у каждого листа своё место в мире, густота — из карты LeafFall (сколько упало с крон и куда нанёс ветер). Рыхлые листья ветер гонит, мокрые лежат.
uniform sampler2D lay_map : filter_linear, repeat_disable;      // листьев на м² / 400
uniform sampler2D near_map : filter_linear, repeat_disable;     // R — близость борта, G — близость стены, ограды, изгороди
uniform sampler2D hgt_map : filter_nearest, repeat_disable;     // верх покрытия, м
uniform sampler2D tx_d : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D tx_n : hint_normal, filter_linear_mipmap_anisotropic, repeat_enable;
uniform vec4 win = vec4(88.0, 82.0, 330.0, 170.0);
uniform float size = 24.0;            // сторона ковра вокруг камеры, м
uniform float total = 60000.0;
uniform vec2 ring = vec2(0.0, 12.0);  // видно от и до, м
uniform float grow = 1.0;
uniform float mesh_h = 0.0;           // высота чашечки листа, м: перевёрнутый лежит на краях, а не под асфальтом
uniform vec2 drift = vec2(0.0);       // накопленный снос ветром, м
global uniform float ground_wet;
global uniform float anim_time;
#include "res://shaders/cloud_shadow.gdshaderinc"
#include "res://shaders/snow_layer.gdshaderinc"
varying vec3 wpos; varying flat vec4 id;
float h1(float n) { return fract(sin(n * 12.9898) * 43758.5453); }
vec3 h3(float n) { vec3 p = fract(vec3(n) * vec3(0.1031, 0.1030, 0.0973)); p += dot(p, p.yzx + 33.33); return fract((p.xxy + p.yzz) * p.zyx); }
void vertex() {
	float i = float(INSTANCE_ID); vec3 a = h3(i + 1.0), b = h3(i * 1.7 + 913.0); float loose = b.z * b.z * (1.0 - 0.95 * ground_wet), ws = length(wind_vec.xz);
	vec2 cam = MAIN_CAM_INV_VIEW_MATRIX[3].xz, p = a.xy * size + drift * smoothstep(0.55, 1.0, b.z); p = p - size * floor((p - cam) / size + 0.5); vec2 cell = floor(p / size + 0.5); vec3 e = h3(i * 3.1 + dot(cell, vec2(17.0, 131.0)) + 57.0);
	vec2 u = (p - win.xy) / win.zw; bool out_ = min(u.x, u.y) < 0.002 || max(u.x, u.y) > 0.998; float d = out_ ? 0.0 : textureLod(lay_map, u, 0.0).r * 400.0; vec2 k = out_ ? vec2(0.0) : textureLod(near_map, u, 0.0).rg;
	d *= 0.45 + 2.6 * k.r * k.r + 1.8 * k.g * k.g; d *= 0.35 + 1.3 * smoothstep(0.30, 0.75, sw_h(p * 0.55) * 0.6 + sw_h(p * 2.3) * 0.4);      // сбивает в кучки
	float have = total / (size * size), want = d / (grow * grow), r = distance(p, cam), vis = step(e.x * have, want) * step(ring.x + (e.y - 0.5) * 3.0, r) * step(r, ring.y + (e.y - 0.5) * 3.0) * (snow_state.x > 0.04 ? 0.0 : 1.0);
	id = vec4(a.z, b.x, e.z, b.y);
	if (vis < 0.5) { VERTEX = vec3(0.0, -1e4, 0.0); POSITION = vec4(2.0, 2.0, 2.0, 1.0); }
	else {
		float pile = clamp(d / 260.0, 0.0, 1.0), an = b.x * 6.2831, tl = mix(0.10, 0.75, e.z * mix(0.45, 1.0, pile)), ta = e.y * 6.2831, s = grow * mix(0.7, 1.25, b.y); vec3 v = VERTEX * s; if (a.z > 0.55) v = vec3(v.x, mesh_h * s - v.y, -v.z);
		float fl = loose * smoothstep(1.5, 7.0, ws) * max(0.0, sin(anim_time * (2.0 + 5.0 * e.x) + e.z * 40.0)); tl += fl * 0.9;      // край листа подрагивает на ветру
		mat3 ry = mat3(vec3(cos(an), 0.0, -sin(an)), vec3(0.0, 1.0, 0.0), vec3(sin(an), 0.0, cos(an))); vec3 ax = vec3(cos(ta), 0.0, sin(ta)); float c = cos(tl), q = sin(tl); mat3 K = mat3(vec3(0.0, ax.z, -ax.y), vec3(-ax.z, 0.0, ax.x), vec3(ax.y, -ax.x, 0.0)), R = (mat3(1.0) + q * K + (1.0 - c) * K * K) * ry;
		v = R * v; NORMAL = R * (a.z > 0.55 ? vec3(NORMAL.x, -NORMAL.y, -NORMAL.z) : NORMAL); TANGENT = R * TANGENT; BINORMAL = R * BINORMAL;
		float y = textureLod(hgt_map, u, 0.0).r + 0.003 + 0.018 * q * s + pile * 0.05 * e.x + fl * 0.02; wpos = vec3(p.x, y, p.y) + v; VERTEX = wpos;
#ifdef PSHADOW
		float fy = textureLod(hgt_map, u, 0.0).r; vec3 sn = normalize(sun_dir);
		wpos.xz -= sn.xz / max(sn.y, 0.25) * max(wpos.y - fy, 0.0); wpos.y = fy + 0.0015; wpos += normalize(MAIN_CAM_INV_VIEW_MATRIX[3].xyz - wpos) * 0.002;
		NORMAL = vec3(0.0, 1.0, 0.0); VERTEX = sn.y < 0.02 ? vec3(0.0, -1e4, 0.0) : wpos;
#endif
	}
}
#ifdef PSHADOW
#define PSH_CUT
#include "res://shaders/particle_shadow_common.gdshaderinc"
#else
void fragment() {
	vec4 t = texture(tx_d, UV); float l = dot(t.rgb, vec3(0.3, 0.55, 0.15)) / 0.10; vec3 c = mix(vec3(0.42, 0.275, 0.060), vec3(0.50, 0.36, 0.075), id.x); c = mix(c, vec3(0.30, 0.165, 0.065), smoothstep(0.45, 0.62, id.y)); c = mix(c, vec3(0.155, 0.092, 0.048), smoothstep(0.80, 0.90, id.y)); c = mix(c, vec3(0.19, 0.21, 0.05), smoothstep(0.93, 0.97, id.z));
	c *= clamp(l, 0.35, 1.7) * mix(0.72, 1.05, sw_h(UV * 80.0)); float sp = smoothstep(0.62, 0.75, sw_h(UV * 34.0 + id.w * 50.0)); c *= 1.0 - 0.45 * sp;
	vec3 n = texture(tx_n, UV).rgb; NORMAL_MAP = vec3(n.xy, 1.0); NORMAL_MAP_DEPTH = 0.9; BACKLIGHT = c * 0.22; float w = ground_wet; c *= mix(1.0, 0.50, w); c = mix(c, vec3(0.75, 0.79, 0.84), snow_state.y * 0.35);
	ALPHA = t.a; ALPHA_SCISSOR_THRESHOLD = 0.4; ALPHA_ANTIALIASING_EDGE = 0.3; ALPHA_TEXTURE_COORDINATE = UV * 1024.0; ALBEDO = c * cloud_light(wpos); ROUGHNESS = mix(0.80, 0.22, w * 0.85); SPECULAR = 0.35; if (!FRONT_FACING) NORMAL = -NORMAL;
}
#endif
