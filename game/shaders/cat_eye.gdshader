shader_type spatial;
// Глаз кошки: прозрачная роговица, радужка в глубине, зрачок-щель по освещённости, ночью в свете фар светится «зеркальце» за сетчаткой
// UV — направление от оси глаза (вправо, вверх), COLOR.r — косинус к оси, TANGENT — ось век
uniform vec3 inner = vec3(0.42, 0.50, 0.12);
uniform vec3 outer = vec3(0.62, 0.42, 0.10);
uniform vec3 shine = vec3(0.35, 1.0, 0.45);
uniform float pupil = 0.35;       // 0 — щель, 1 — круг во всю радужку
varying vec3 ax; varying vec3 pn;
void vertex() { pn = NORMAL; ax = normalize(TANGENT); }
float h1(float n) { return fract(sin(n * 127.1) * 43758.5); }
float vn(vec2 p) { vec2 i = floor(p), f = fract(p); f = f * f * (3.0 - 2.0 * f); float n = i.x + i.y * 57.0; return mix(mix(h1(n), h1(n + 1.0), f.x), mix(h1(n + 57.0), h1(n + 58.0), f.x), f.y); }
void fragment() {
	vec2 q = UV; vec3 T = normalize(TANGENT), B = normalize(cross(NORMAL, T)); vec3 rf = refract(-VIEW, normalize(NORMAL), 1.0 / 1.36); q += vec2(dot(rf, T), dot(rf, B)) * 0.20 * step(0.0, COLOR.r - 0.5);      // радужка лежит глубже роговицы
	float r = length(q), a = atan(q.y, q.x), w = mix(0.060, 0.74, pupil), hh = mix(0.70, 0.76, pupil), y = clamp(q.y / hh, -1.0, 1.0), ew = w * pow(max(1.0 - y * y, 0.0), mix(0.85, 0.5, pupil)), px = fwidth(q.x) + 0.012, pu = 1.0 - smoothstep(ew - px, ew + px, abs(q.x)); pu *= step(abs(q.y), hh);
	float fib = vn(vec2(a * 26.0, r * 5.0)) * 0.6 + vn(vec2(a * 61.0, r * 9.0)) * 0.4, rr = clamp((r - 0.15) / 0.75, 0.0, 1.0); vec3 iris = mix(inner, outer, smoothstep(0.1, 0.9, rr + (fib - 0.5) * 0.35)) * (0.62 + 0.75 * fib); iris *= 1.0 - 0.72 * smoothstep(0.84, 0.95, r); vec3 wh = vec3(0.50, 0.40, 0.34); vec3 c = mix(iris, wh, smoothstep(0.95, 0.985, r)); c *= mix(1.0, 0.75, smoothstep(0.35, 0.0, abs(q.x) - ew)); ALBEDO = mix(c * c * 1.5, vec3(0.004), pu); ROUGHNESS = 0.05; SPECULAR = 0.55; CLEARCOAT = 1.0; CLEARCOAT_ROUGHNESS = 0.015; AO = pu; AO_LIGHT_AFFECT = 0.0;
}
void light() {
	vec3 H = normalize(LIGHT + VIEW); float nl = clamp(dot(NORMAL, LIGHT), 0.0, 1.0), nh = clamp(dot(NORMAL, H), 0.0, 1.0); float in_ = 0.55 + 0.45 * nl; DIFFUSE_LIGHT += LIGHT_COLOR / PI * ATTENUATION * nl * in_; SPECULAR_LIGHT += LIGHT_COLOR / PI * ATTENUATION * 6.0 * pow(nh, 1800.0) * step(0.001, nl);
	float back = pow(clamp(dot(LIGHT, VIEW), 0.0, 1.0), 260.0); DIFFUSE_LIGHT += shine * LIGHT_COLOR * ATTENUATION * back * clamp(0.02 - ALBEDO.g, 0.0, 0.02) * 9000.0;      // отражение идёт точно назад, к источнику
}
