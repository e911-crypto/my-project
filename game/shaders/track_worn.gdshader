shader_type spatial;
// Башмак гусеницы: изношенная сталь с ржавчиной, пыль и грунт между грунтозацепами и на звеньях, концы грунтозацепов отполированы о скалу.
render_mode cull_back, diffuse_burley, specular_schlick_ggx;
global uniform sampler3D soil_noise : repeat_enable, filter_linear_mipmap;
uniform vec4 albedo : source_color = vec4(0.09, 0.08, 0.075, 1.0);
uniform float y_plate = -0.105;                  // наружная грань плиты
uniform float y_tip = -0.155;                    // конец грунтозацепа
instance uniform vec4 trk = vec4(0.8, 0.7, 0.0, 0.0);      // пыль, забитость, влажность грунта, вода сверху
varying vec3 lp; varying vec3 ln; varying flat float sid; varying vec3 wn;
void vertex() { lp = VERTEX; ln = NORMAL; sid = fract(float(INSTANCE_ID) * 0.6180339); wn = normalize(mat3(MODEL_MATRIX) * NORMAL); }
void fragment() {
	vec3 q = lp + vec3(sid * 5.3, sid * 2.1, sid * 7.7); float a = texture(soil_noise, q * 0.55).r, b = texture(soil_noise, q * 2.3 + 0.37).r, c = texture(soil_noise, q * 9.0 + 0.71).r, n = a * 0.4 + b * 0.35 + c * 0.25;
	vec3 al = mix(albedo.rgb * 1.15, vec3(0.150, 0.078, 0.042) * (0.7 + 0.7 * c), smoothstep(0.38, 0.62, a * 0.5 + b * 0.5) * 0.75); float r = mix(0.62, 0.92, smoothstep(0.4, 0.6, b)), me = 0.55;
	float tip = smoothstep(mix(y_plate, y_tip, 0.62), mix(y_plate, y_tip, 0.93), lp.y);  tip = 1.0 - tip; tip *= 0.30 + 0.55 * smoothstep(0.35, 0.6, c); tip *= 1.0 - 0.65 * trk.z;      // сточенный конец: светлый металл с царапинами
	al = mix(al, vec3(0.30, 0.285, 0.265) * (0.70 + 0.6 * c), tip * 0.85); r = mix(r, 0.44 + 0.25 * b, tip); me = mix(me, 0.85, tip);
	float in_ = smoothstep(y_plate - 0.004, y_plate + 0.05, lp.y);                                                            // звенья и изнанка плиты: набито грунтом
	float t = trk.x * (0.55 + 1.5 * n) * mix(1.0, 0.75, in_) + trk.y * in_ * smoothstep(0.62, 0.30, abs(n - 0.42) * 2.0) * 0.9; float m = 1.0 - exp(-2.1 * t); m = clamp(m * (1.0 - 0.92 * tip), 0.0, 0.96);
	vec3 du = mix(vec3(0.300, 0.250, 0.195), vec3(0.090, 0.066, 0.048), trk.z) * (0.72 + 0.62 * c);
	al = mix(al, du, m); r = mix(r, mix(0.96, 0.42, trk.z), m); me *= 1.0 - m;
	float w = trk.w * smoothstep(-0.6, 0.3, wn.y); al *= mix(1.0, 0.62, w); r = mix(r, 0.30 + 0.22 * c, w * 0.8); me *= 1.0 - 0.5 * w;
	ALBEDO = al; ROUGHNESS = r; METALLIC = me; SPECULAR = 0.45;
}
