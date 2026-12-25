shader_type spatial;
// Шерсть зверька: каждый волосок — своя лента, изогнутая и сужающаяся. Корень, наклон, цвет по длине и кости лежат в текстурах (tools/town/hamster.py), кривая строится здесь.
render_mode skip_vertex_transform, cull_disabled, shadows_disabled;
uniform sampler2D fa : filter_nearest, repeat_disable;      // 5 точек на волосок: корень мм + длина; нормаль + полутолщина; куда причёсан + угол у корня; загиб пряди + угол на кончике; случайное число
uniform sampler2D fb : filter_nearest, repeat_disable;      // 6 точек: цвет у корня, на 40 %, 70 % и на кончике (sRGB); номера костей; веса
uniform mat4 bones[64];                                     // кость → мир, уже с обратной привязкой
uniform vec3 sway = vec3(0.0);                              // отставание кончиков от движения тела, м
uniform float wide = 1.0;                                   // при малом числе волосков (издали) они шире
uniform float wet = 0.0;
const int SEG = 4;
const int TW = 3840;
varying vec3 vt; varying vec3 vc; varying vec3 vk;
vec4 ga(int i) { return texelFetch(fa, ivec2(i % TW, i / TW), 0); }
vec4 gb(int i) { return texelFetch(fb, ivec2(i % TW, i / TW), 0); }
void vertex() {
	int a = INSTANCE_ID * 5, b = INSTANCE_ID * 6; vec4 A0 = ga(a), A1 = ga(a + 1), A2 = ga(a + 2), A3 = ga(a + 3), A4 = ga(a + 4); float t = VERTEX.y, L = A0.w; int k1 = int(round(t * float(SEG)));
	vec3 p = A0.xyz, n = normalize(A1.xyz), d = A2.xyz, dr = d, last = n;
	for (int k = 0; k <= SEG; k++) {
		float q = (min(float(k), float(SEG) - 1.0) + 0.5) / float(SEG), e = A2.w + (A3.w - A2.w) * pow(q, 0.8); dr = normalize(n * sin(e) + d * cos(e) + A3.xyz * q);
		if (k == k1) { dr = k == 0 ? dr : normalize(dr + last); break; }
		p += dr * L / float(SEG); last = dr;
	}
	vec4 J = gb(b + 4) * 255.0, W = gb(b + 5); mat4 B = bones[int(J.x + 0.5)] * W.x + bones[int(J.y + 0.5)] * W.y + bones[int(J.z + 0.5)] * W.z + bones[int(J.w + 0.5)] * W.w; B /= max(W.x + W.y + W.z + W.w, 0.001);
	vec3 w = (B * vec4(p * 0.001, 1.0)).xyz, T = normalize(mat3(B) * dr), N = normalize(mat3(B) * normalize(n + dr * 0.25 * t)); w += sway * t * t * min(L / 8.0, 1.2);
	vec3 V = CAMERA_POSITION_WORLD - w; float px = length(V) * 2.0 / (PROJECTION_MATRIX[1][1] * VIEWPORT_SIZE.y), h = A1.w * 0.001 * wide * (t > 0.99 ? 0.10 : 0.75 + 0.5 * sin(PI * min(t * 1.2, 1.0))); vec3 sd = normalize(cross(T, V)); float far = smoothstep(1.0, 5.0, px * 0.65 / max(A1.w * 0.001, 1e-6)); h = max(h, t > 0.99 ? px * mix(0.1, 0.35, far) : px * mix(0.42, 0.72, far));      // волосок тоньше точки кадра: издали он шире, а разница между корнем и кончиком меньше — глаз видит сплошной мех, а не рябь
	w += sd * VERTEX.x * h; VERTEX = (VIEW_MATRIX * vec4(w, 1.0)).xyz; NORMAL = normalize((VIEW_MATRIX * vec4(N, 0.0)).xyz); vt = (VIEW_MATRIX * vec4(T, 0.0)).xyz;
	vec3 c = t < 0.4 ? mix(gb(b).rgb, gb(b + 1).rgb, t / 0.4) : (t < 0.7 ? mix(gb(b + 1).rgb, gb(b + 2).rgb, (t - 0.4) / 0.3) : mix(gb(b + 2).rgb, gb(b + 3).rgb, (t - 0.7) / 0.3)); vc = mix(pow(c, vec3(2.2)), pow(mix(gb(b + 1).rgb, gb(b + 2).rgb, 0.6), vec3(2.2)), far * 0.55); vk = vec3(t, A4.x, far);
}
void fragment() {
	float tt = clamp(vk.x, 0.0, 1.0), far_ = clamp(vk.z, 0.0, 1.0) * 0.7, in_ = mix(mix(0.30, 1.0, pow(tt, 0.75)), 0.76, far_);      // на кромке ленты t может чуть выйти за 0…1
	 ALBEDO = vc * in_ * (1.0 - 0.45 * wet); ROUGHNESS = 0.55; SPECULAR = 0.22; AO = mix(mix(0.35, 1.0, tt), 0.82, far_); AO_LIGHT_AFFECT = 0.0; NORMAL = normalize(NORMAL);      // у корней темно: свет туда не доходит
}
void light() {
	vec3 T = normalize(vt); float tl = dot(T, LIGHT), tv = dot(T, VIEW), sl = sqrt(max(1.0 - tl * tl, 0.0)), sv = sqrt(max(1.0 - tv * tv, 0.0)), nl = dot(NORMAL, LIGHT), wr = clamp((nl + 0.35) / 1.35, 0.0, 1.0), k = ATTENUATION * clamp(vk.x, 0.0, 1.0);
	DIFFUSE_LIGHT += LIGHT_COLOR / PI * ATTENUATION * wr * mix(1.0, sl, 0.55);
	float c1 = max(sl * sv - tl * tv, 0.0), sh = 0.10, tl2 = tl + sh * sl, r1 = max(sqrt(max(1.0 - tl2 * tl2, 0.0)) * sv - tl2 * tv, 0.0);      // блик сдвинут к корню, второй — окрашенный и шире
	SPECULAR_LIGHT += LIGHT_COLOR / PI * k * (0.10 * pow(r1, 60.0) * clamp(nl * 3.0 + 0.4, 0.0, 1.0) + ALBEDO * 0.55 * pow(c1, 12.0) * wr);
	DIFFUSE_LIGHT += LIGHT_COLOR / PI * k * 0.9 * pow(clamp(-dot(LIGHT, VIEW), 0.0, 1.0), 5.0) * (0.3 + 0.7 * max(nl + 0.6, 0.0));      // против света кончики светятся
}
