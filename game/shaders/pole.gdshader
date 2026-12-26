shader_type spatial;
render_mode diffuse_burley, specular_schlick_ggx;
// Железобетонная стойка СВ: вибрированный бетон с порами (скан), следы воды от верха, ржавчина под прутками, битум на торце, пыль и брызги грунта у земли, редкие тонкие трещины.
// Координаты — свои у стойки: верх на y = 0; место стойки сдвигает рисунок, поэтому одинаковых стоек нет
uniform sampler2D t_d : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D t_n : hint_normal, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D t_r : hint_default_white, filter_linear_mipmap_anisotropic, repeat_enable;
uniform float gain = 2.1;
uniform float bitumen = 0.0;
global uniform float ground_wet;
instance uniform float h_gr : instance_index(0) = 8.6;
varying vec3 lp;
varying vec3 ln;
varying vec2 seed;
float h1(vec2 p) { return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
float vn(vec2 p) { vec2 i = floor(p), f = fract(p); f = f * f * (3.0 - 2.0 * f); return mix(mix(h1(i), h1(i + vec2(1, 0)), f.x), mix(h1(i + vec2(0, 1)), h1(i + vec2(1, 1)), f.x), f.y); }
void vertex() { lp = VERTEX; ln = NORMAL; seed = fract(MODEL_MATRIX[3].xz * vec2(0.173, 0.297)) * 7.0; }
void fragment() {
	vec3 n = normalize(ln), an = abs(n); float s = step(an.z, an.x); float sg = s > 0.5 ? sign(n.x) : sign(n.z);
	float u = s > 0.5 ? -lp.z * sg : lp.x * sg; vec3 tu = s > 0.5 ? vec3(0.0, 0.0, -sg) : vec3(sg, 0.0, 0.0); float side = s * 2.0 + step(0.0, sg); vec2 q = vec2(u, -lp.y);
	vec2 uv = q * 0.72 + seed + vec2(side * 0.27, side * 0.41); vec3 c = texture(t_d, uv).rgb * gain * vec3(1.0, 0.985, 0.95); vec3 nm = texture(t_n, uv).xyz * 2.0 - 1.0; float r = clamp(texture(t_r, uv).r * 0.25 + 0.68, 0.0, 1.0);
	float d = -lp.y, hg = h_gr + lp.y; vec2 so = seed * 13.0 + side * 5.3;
	float trow = (1.0 - s) * step(sg, 0.0); nm.xy += trow * vec2(vn(q * vec2(55.0, 9.0) + so) - 0.5, vn(q * vec2(40.0, 14.0) + so + 9.0) - 0.5) * 0.55; c *= 1.0 - trow * 0.07;      // открытая грань формы: следы затирки
	c *= 0.86 + 0.28 * vn(q * vec2(5.0, 1.1) + so);
	float run = smoothstep(0.52, 0.86, vn(vec2(u * 46.0, d * 0.55) + so)) * exp(-d * 0.42) + 0.6 * smoothstep(0.60, 0.92, vn(vec2(u * 75.0, d * 0.30) + so + 3.0)) * exp(-d * 0.20); c *= 1.0 - 0.42 * clamp(run, 0.0, 1.0);      // подтёки дождя
	float lm = smoothstep(0.70, 0.95, vn(vec2(u * 60.0, d * 0.8) + so + 21.0)) * smoothstep(0.2, 1.2, d) * exp(-d * 0.3); c = mix(c, vec3(0.62, 0.61, 0.58), lm * 0.22);      // высолы
	float ru = smoothstep(0.62, 0.95, vn(vec2(u * 38.0, d * 0.5) + so + 40.0)) * exp(-d * 2.6); c = mix(c, vec3(0.20, 0.085, 0.035), ru * 0.45);
	float ck = 0.0; for (int i = 0; i < 4; i++) { float y0 = (float(i) + h1(so + float(i))) * 2.1 + 0.8; float e = abs(d - y0 - (vn(vec2(u * 40.0, float(i) * 7.0) + so) - 0.5) * 0.035); ck = max(ck, (1.0 - smoothstep(0.0003, 0.0011 + fwidth(d) * 0.6, e)) * step(0.45, h1(so + float(i) + 0.5)) * smoothstep(0.12, 0.5, vn(vec2(u * 18.0, float(i)) + so))); } c *= 1.0 - 0.45 * ck / (1.0 + fwidth(d) * 900.0);
	float du = smoothstep(0.75, 0.0, hg + (vn(q * vec2(22.0, 9.0) + so) - 0.5) * 0.55), sp = smoothstep(0.60, 0.78, vn(q * 95.0 + so)) * smoothstep(1.0, 0.1, hg); c = mix(c, vec3(0.265, 0.205, 0.145), clamp(du * 0.62 + sp * 0.35, 0.0, 0.8));      // пыль и брызги грунта
	float bt = max(bitumen, smoothstep(0.004, 0.0, d - 0.012 - 0.050 * pow(vn(vec2(u * 34.0, 3.0) + so), 2.0))); c = mix(c, vec3(0.020, 0.019, 0.018), bt * 0.93); r = mix(r, 0.55, bt);
	c *= mix(1.0, 0.58, ground_wet); r = mix(r, 0.42, ground_wet * 0.8);
	vec3 N = normalize(n + (tu * nm.x + vec3(0.0, 1.0, 0.0) * nm.y) * 0.95 * (1.0 - 0.6 * bt));
	NORMAL = normalize((VIEW_MATRIX * MODEL_MATRIX * vec4(N, 0.0)).xyz); ALBEDO = clamp(c, 0.0, 0.75); ROUGHNESS = r; SPECULAR = 0.35; METALLIC = 0.0;
}
