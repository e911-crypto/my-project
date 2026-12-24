shader_type spatial;
render_mode blend_mix, depth_draw_never, cull_disabled, diffuse_burley, specular_schlick_ggx;
// Дорожная разметка: краска, стёртая колёсами до зёрен асфальта; под снегом не видна.
uniform vec3 paint : source_color = vec3(0.86, 0.86, 0.83);
uniform sampler2D tx_a : filter_linear_mipmap_anisotropic, repeat_enable;
#include "res://shaders/cloud_shadow.gdshaderinc"
#include "res://shaders/land_fields.gdshaderinc"
#include "res://shaders/snow_layer.gdshaderinc"
global uniform float ground_wet;
varying vec3 wpos;
void vertex() { wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz; }
void fragment() {
	vec2 p = wpos.xz; float gr = texture(tx_a, p / 3.2).r, w = lf_noise(p / 1.1 + 7.0) * 0.55 + lf_noise(p / 0.23) * 0.45; float al = smoothstep(0.24, 0.42, w * 0.75 + gr * 0.35);
	al *= 1.0 - smoothstep(0.004, 0.02, snow_state.x > 0.001 ? sw_depth(p, 0.0, 0.0) : 0.0);
	ALBEDO = min(paint * mix(0.72, 1.0, w) * mix(1.0, 0.75, ground_wet) * cloud_light(wpos), vec3(1.0)); ALPHA = al * 0.94; ROUGHNESS = mix(0.62, 0.25, ground_wet); SPECULAR = 0.4; NORMAL = normalize((VIEW_MATRIX * vec4(0.0, 1.0, 0.0, 0.0)).xyz);
}
