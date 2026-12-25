shader_type spatial;
// Птица: крылья в модели расправлены, здесь они машут. INSTANCE_CUSTOM: фаза взмаха 0…1, размах рад, сложенность 0…1, подъём крыльев при планировании рад (Birds, scripts/world/birds.gd).
render_mode cull_disabled, diffuse_burley, specular_schlick_ggx;
uniform float half_span = 0.46;
uniform float xs = 0.045;          // полуширина тела в плечах
uniform float gloss = 0.5;
const float WR = 0.44;             // кисть — доля длины крыла
varying float fea;
vec2 rt(vec2 v, float a) { float c = cos(a), s = sin(a); return vec2(v.x * c - v.y * s, v.x * s + v.y * c); }
void vertex() {
	vec4 k = INSTANCE_CUSTOM; float ph = k.x * TAU, A = k.y, b = half_span - xs; vec3 p = VERTEX, n = NORMAL; fea = UV.y > 0.4 ? UV.x : 0.0;
	if (UV.y > 0.9) {
		float sd = sign(p.x), s = abs(p.x) - xs, up = max(cos(ph), 0.0) * smoothstep(0.0, 0.5, A), hw = smoothstep(WR - 0.09, WR + 0.09, s / b); p.x = s; n.x *= sd;
		float tw = 0.42 * A * cos(ph) * clamp(s / b, 0.0, 1.0); p.y -= p.z * tw; n.z += n.y * tw;                      // вниз крыло идёт передней кромкой вниз, вверх — наоборот
		vec3 w = vec3(WR * b, 0.0, 0.0), h = p - w, nh = n; float sw = up * 0.62 + k.z * 1.25, el = A * 0.62 * sin(ph - 1.05) + k.w * 0.35 - up * 0.25;      // кисть отстаёт от плеча; на подъёме сложена назад и опущена
		h.xz = rt(h.xz, sw * hw); nh.xz = rt(nh.xz, sw * hw); h.xy = rt(h.xy, el * hw); nh.xy = rt(nh.xy, el * hw); p = w + h; n = nh;
		p.x *= mix(1.0, 0.34, k.z) * (1.0 - 0.10 * up);
		float ar = A * 0.80 * sin(ph) + A * 0.10 + k.w; p.xy = rt(p.xy, ar); n.xy = rt(n.xy, ar); p.x = (p.x + xs) * sd; n.x *= sd;
	}
	p.y -= sin(ph) * A * 0.085 * half_span;                                                                          // тело качается навстречу крыльям
	VERTEX = p; NORMAL = normalize(n);
}
void fragment() {
	vec3 c = COLOR.rgb * COLOR.rgb; ALBEDO = c; ROUGHNESS = mix(0.62, 0.40, gloss); SPECULAR = 0.45; BACKLIGHT = (c * 0.9 + 0.006) * fea;      // маховые перья просвечивают на солнце
}
