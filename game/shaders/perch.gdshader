shader_type spatial;
// Птица на проводе. INSTANCE_CUSTOM: x — поворот головы рад, y — наклон тела вперёд рад, z — провис в этой точке м, w — стрела провиса пролёта м.
// Провод качается в wire.gdshader; здесь та же формула, поэтому лапы не отрываются от него. UV.y — доля поворота головы, UV.x — просвет пера
render_mode cull_disabled, diffuse_burley, specular_schlick_ggx;
#include "res://shaders/wind_global.gdshaderinc"
global uniform float anim_time;
varying float fea;
varying float neck;
varying vec3 tone;
void vertex() {
	vec4 k = INSTANCE_CUSTOM; float id = fract(float(INSTANCE_ID) * 0.61803); vec3 p = VERTEX, n = NORMAL; fea = UV.x; neck = smoothstep(0.140, 0.160, p.y) * (1.0 - smoothstep(0.198, 0.212, p.y));
	float a = k.x * UV.y, c = cos(a), s = sin(a); vec2 o = vec2(0.0, -0.043); p.xz = o + mat2(vec2(c, s), vec2(-s, c)) * (p.xz - o); n.xz = mat2(vec2(c, s), vec2(-s, c)) * n.xz;
	float up = smoothstep(0.0, 0.05, p.y), b = k.y * up; c = cos(b); s = sin(b); p.yz = mat2(vec2(c, -s), vec2(s, c)) * p.yz; n.yz = mat2(vec2(c, -s), vec2(s, c)) * n.yz;
	p.xz *= 1.0 + 0.06 * sin(id * 40.0) * up; tone = id < 0.12 ? vec3(1.9, 1.85, 1.75) : (id < 0.26 ? vec3(0.42, 0.42, 0.46) : (id < 0.34 ? vec3(1.25, 0.85, 0.62) : vec3(0.92 + 0.16 * fract(id * 7.0))));      // светлые, тёмные и бурые — реже сизых
	vec3 w = (MODEL_MATRIX * vec4(0.0, 0.0, 0.0, 1.0)).xyz; float ws = min(length(wind_vec.xz), 25.0); vec2 d = ws > 0.1 ? wind_vec.xz / ws : vec2(1.0, 0.0); float g = wd_gust(w.xz), ld = ws * ws / 100.0;
	float m = k.z * clamp(ld * (0.25 + 0.55 * g), 0.0, 0.9) + k.z * 0.05 * min(ws / 5.0, 1.5) * sin(anim_time * 1.9 + w.x * 0.03 + w.z * 0.05); vec3 q = (MODEL_MATRIX * vec4(p, 1.0)).xyz;
	q.xz += d * m; q.y += m * m * 0.25 / max(k.w, 0.05); VERTEX = (inverse(MODEL_MATRIX) * vec4(q, 1.0)).xyz; NORMAL = normalize(n);
}
void fragment() {
	vec3 c = COLOR.rgb * COLOR.rgb; bool grey = max(c.r, max(c.g, c.b)) - min(c.r, min(c.g, c.b)) < 0.075; c = grey ? c * tone : c; float f = pow(1.0 - abs(dot(NORMAL, VIEW)), 2.0);
	c = mix(c, mix(vec3(0.02, 0.10, 0.055), vec3(0.11, 0.035, 0.095), f), neck * 0.55);      // шея переливается от зелёного к лиловому
	ALBEDO = c; ROUGHNESS = mix(0.66, 0.38, neck); SPECULAR = 0.45; BACKLIGHT = c * 0.5 * fea;
}
