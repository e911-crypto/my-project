uniform int kind = 0;      // 0 — лист, 1 — окурок, 2 — целлофан, 3 — фантик, 4 — стаканчик, 5 — смятая бумага, 6 — банка, 7 — бутылка ПЭТ, 8 — крышка
uniform sampler2D tx_d : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D tx_n : hint_normal, filter_linear_mipmap_anisotropic, repeat_enable;
global uniform float ground_wet;
global uniform float anim_time;
#include "res://shaders/cloud_shadow.gdshaderinc"
#include "res://shaders/snow_layer.gdshaderinc"
varying vec3 wpos;
varying vec4 ic;
float lh(vec2 p) { return fract(sin(dot(p, vec2(12.9898, 78.233))) * 43758.5453); }
float ln2(vec2 p) { vec2 i = floor(p), f = fract(p); f = f * f * (3.0 - 2.0 * f); return mix(mix(lh(i), lh(i + vec2(1, 0)), f.x), mix(lh(i + vec2(0, 1)), lh(i + vec2(1, 1)), f.x), f.y); }
void vertex() {
	ic = INSTANCE_CUSTOM; vec3 v = VERTEX; float ws = min(length(wind_vec.xz), 14.0);
	if (kind == 2) { // целлофан шевелится
		 float a = anim_time * (3.0 + ws) + ic.x * 40.0; v += NORMAL * (sin(a + v.x * 38.0) + sin(a * 1.31 + v.z * 47.0)) * 0.0011 * ws * smoothstep(0.004, 0.06, v.y) * (1.0 - ground_wet * 0.8); }
	if (snow_state.x > 0.03) v = vec3(0.0);
	VERTEX = v; wpos = (MODEL_MATRIX * vec4(v, 1.0)).xyz;
}
