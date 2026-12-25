shader_type spatial;
// Спёкшаяся земля между грунтозацепами: у каждого башмака своя толщина и свой рваный край, часть башмаков уже очистилась.
render_mode cull_disabled, diffuse_burley, specular_schlick_ggx;
global uniform sampler3D soil_noise : repeat_enable, filter_linear_mipmap;
uniform float deep = 0.05;                       // высота грунтозацепа над плитой, м
instance uniform vec4 trk = vec4(0.8, 0.7, 0.0, 0.0);
varying vec3 q; varying float hh; varying vec3 wn;
float hgt(vec3 p, float s, vec2 uv) {
	float a = textureLod(soil_noise, p * 0.62, 0.0).r, b = textureLod(soil_noise, p * 2.1 + 0.4, 0.0).r, c = textureLod(soil_noise, p * 7.0 + 0.8, 0.0).r;
	float e = smoothstep(0.0, 0.07, uv.x) * smoothstep(1.0, 0.93, uv.x);                                                       // по краям башмака осыпалось
	return ((a - 0.5) * 2.6 + (b - 0.5) * 1.3 + (c - 0.5) * 0.45 + (trk.y * 1.25 - 0.45) + (s - 0.5) * 0.7) * mix(0.35, 1.0, e);
}
void vertex() {
	float s = fract(float(INSTANCE_ID) * 0.6180339); q = VERTEX + vec3(s * 5.3, s * 2.1, s * 7.7); float d = 0.012;
	float h = hgt(q, s, UV), hx = hgt(q + vec3(d, 0.0, 0.0), s, UV), hz = hgt(q + vec3(0.0, 0.0, d), s, UV); hh = h; float k = deep * 0.92;
	VERTEX.y -= clamp(h, -0.2, 1.0) * k; NORMAL = normalize(vec3((h - hx) / d * -k, -1.0, (h - hz) / d * -k)); wn = normalize(mat3(MODEL_MATRIX) * NORMAL);
}
void fragment() {
	if (hh < 0.0) discard;
	float c = texture(soil_noise, q * 11.0).r, f = texture(soil_noise, q * 29.0 + 0.3).r, b = texture(soil_noise, q * 3.1 + 0.6).r;
	vec3 dry = mix(vec3(0.275, 0.222, 0.165), vec3(0.355, 0.305, 0.245), smoothstep(0.35, 0.65, b)), al = mix(dry, vec3(0.085, 0.061, 0.044), trk.z) * (0.60 + 0.50 * c + 0.35 * f);
	float w = max(trk.z * smoothstep(0.35, 0.6, b), trk.w * smoothstep(-0.6, 0.3, wn.y));
	NORMAL = normalize(NORMAL + (VIEW_MATRIX * vec4((vec3(texture(soil_noise, q * 11.0 + vec3(0.06, 0.0, 0.0)).r, 0.0, texture(soil_noise, q * 11.0 + vec3(0.0, 0.0, 0.06)).r) - vec3(c, 0.0, c)) * 1.6, 0.0)).xyz);
	ALBEDO = al; ROUGHNESS = mix(0.96, 0.24, w); SPECULAR = mix(0.25, 0.5, w);
}
