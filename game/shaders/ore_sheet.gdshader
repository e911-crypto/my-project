shader_type spatial;
// Мелочь в струе руды: полотно по той же параболе, рисунок едет вместе с материалом и растягивается с разгоном, книзу рвётся на пряди.
render_mode diffuse_burley, specular_schlick_ggx, cull_disabled;
uniform sampler2D rk_d : source_color, filter_linear_mipmap, repeat_enable;
uniform vec3 tint : source_color = vec3(0.90, 0.91, 0.90);
uniform float run_t = 0.0; uniform float fall_t = 1.4; uniform float v0 = 2.5; uniform float load = 1.0; uniform float sun_k = 0.0;
#include "res://shaders/cloud_shadow.gdshaderinc"
varying float tf; varying vec3 wpos;
float h2(vec2 p) { p = fract(p * vec2(0.1031, 0.1130)); p += dot(p, p.yx + 33.33); return fract((p.x + p.y) * p.x * 17.0); }
float ns(vec2 p) { vec2 i = floor(p), f = p - i; f = f * f * (3.0 - 2.0 * f); return mix(mix(h2(i), h2(i + vec2(1.0, 0.0)), f.x), mix(h2(i + vec2(0.0, 1.0)), h2(i + vec2(1.0, 1.0)), f.x), f.y); }
void vertex() {      // UV.x — поперёк −1…1, UV.y — доля времени падения, UV2.x — передняя или задняя сторона
	tf = UV.y * fall_t; float w = 0.52 * sqrt(clamp(load, 0.0, 1.0)); VERTEX = vec3(UV.x * w * (1.0 + tf * 0.5), 0.30 * (1.0 - UV.x * UV.x) * UV2.x * (1.0 - UV.y * 0.5) - 4.905 * tf * tf, v0 * tf + 0.10 * UV2.x);
	vec3 T = normalize(vec3(0.0, -9.81 * tf, v0)); NORMAL = normalize(cross(T, vec3(1.0, 0.0, 0.0)) * (UV2.x * 2.0 - 1.0) + vec3(UV.x * 0.5, 0.0, 0.0)); wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}
void fragment() {
	vec2 m = vec2(UV.x * 0.52, (run_t - tf) * v0); float d = ns(m * vec2(9.0, 5.0)) * 0.6 + ns(m * vec2(23.0, 11.0)) * 0.4;
	float k = d - mix(0.05, 0.62, smoothstep(0.0, 0.85, UV.y)) - smoothstep(0.72, 1.0, abs(UV.x)) * 0.5 - step(load, 0.03); if (k < 0.0) discard;
	vec3 c = texture(rk_d, m / 0.8).rgb * tint * mix(0.62, 1.05, clamp(k * 3.0, 0.0, 1.0)); float cl = cloud_light(wpos); ALBEDO = c * cl; ROUGHNESS = 0.95; SPECULAR = 0.25; EMISSION = c * cl * vec3(0.10, 0.092, 0.08) * sun_k;
}
