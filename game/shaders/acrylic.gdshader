shader_type spatial;
// Прозрачный акрил: почти не окрашивает, под углом отражает; тонкие царапины видны лишь рядом с бликом, пыль — редкие мелкие соринки
render_mode blend_premul_alpha, depth_draw_never, cull_disabled, specular_schlick_ggx, shadows_disabled;
uniform vec3 tint = vec3(0.80, 0.88, 0.90);
uniform float edge = 0.0;      // торец листа: светится зеленоватым
varying vec3 op;
varying vec3 on;
float h1(vec2 p) { p = fract(p * vec2(123.34, 456.21)); p += dot(p, p + 45.32); return fract(p.x * p.y); }
// царапины: слабые дуги разной длины, к концам сходят на нет
float scr(vec2 p, float a, float s, float k) {
	p = mat2(vec2(cos(a), sin(a)), vec2(-sin(a), cos(a))) * p; p.y += 0.9 * p.x * p.x * (k - 1.0); p *= s; float r = floor(p.y), l = 10.0 + 26.0 * h1(vec2(r, k)), u = p.x / l + h1(vec2(k, r)) * 7.0, i = floor(u), on_ = step(0.90, h1(vec2(r + 3.1, i))), w = fwidth(p.y);
	float taper = smoothstep(0.0, 0.3, fract(u)) * smoothstep(1.0, 0.6, fract(u)); return on_ * taper * (1.0 - smoothstep(0.0, 0.006 + w, abs(fract(p.y) - 0.5))) * min(1.0, 0.012 / max(w, 0.0005)); }
// соринки: круглые, в случайном месте ячейки
float mote(vec2 p, float cell, float keep) { vec2 q = p / cell, i = floor(q); float a = h1(i), b = h1(i + 17.3), c = h1(i + 41.7), r = 0.03 + 0.07 * c * c, w = max(fwidth(q.x) + fwidth(q.y), 0.0001) * 0.5; float d = length(fract(q) - vec2(0.2 + 0.6 * a, 0.2 + 0.6 * b)); return step(keep, h1(i + 5.9)) * (1.0 - smoothstep(r - w, r + w, d)) * min(1.0, r / w); }
void vertex() { op = VERTEX; on = NORMAL; }
void fragment() {
	vec3 an = abs(on); vec2 p = an.z > an.x ? (an.z > an.y ? op.xy : op.xz) : (an.x > an.y ? op.zy : op.xz); float s = clamp(scr(p, 0.35, 260.0, 1.3) + scr(p, -0.7, 210.0, 0.6) + scr(p, 1.3, 240.0, 1.8), 0.0, 1.0), m = mote(p, 0.0021, 0.86) + mote(p + 3.7, 0.0050, 0.90);
	float a = clamp(0.0025 + 0.020 * s + 0.16 * m + edge * 0.55, 0.0, 1.0); ALBEDO = tint * a * (1.0 + 0.6 * edge); ALPHA = clamp(a + 0.004, 0.0, 1.0); ROUGHNESS = 0.05 + 0.25 * s; SPECULAR = 0.4; BACKLIGHT = tint * 0.5 * edge;
}
