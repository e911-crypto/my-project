shader_type spatial;
// Чёрный пористый материал домика: ячейки-поры разного размера, в глубине темно
uniform vec3 tone = vec3(0.021, 0.021, 0.022);
varying vec3 op; varying vec3 on;
vec3 h3(vec3 p) { p = vec3(dot(p, vec3(127.1, 311.7, 74.7)), dot(p, vec3(269.5, 183.3, 246.1)), dot(p, vec3(113.5, 271.9, 124.6))); return fract(sin(p) * 43758.5453); }
vec4 pore(vec3 p) { vec3 i = floor(p), f = fract(p), v = vec3(0.0); float d = 9.0, r = 0.5; for (int x = -1; x <= 1; x++) for (int y = -1; y <= 1; y++) for (int z = -1; z <= 1; z++) { vec3 g = vec3(float(x), float(y), float(z)), h = h3(i + g), o = g + h - f; float rr = 0.28 + 0.30 * h.x, q = length(o) - rr; if (q < d) { d = q; v = o; r = rr; } } return vec4(v, clamp(-d / r, 0.0, 1.0)); }
void vertex() { op = VERTEX; on = NORMAL; }
void fragment() {
	vec4 a = pore(op * 330.0), b = pore(op * 900.0 + 5.0); float ka = smoothstep(0.0, 0.35, a.w), kb = smoothstep(0.0, 0.4, b.w) * (1.0 - ka) * (1.0 - smoothstep(0.0004, 0.0012, length(fwidth(op))));
	vec3 n = normalize(on); n = normalize(n + (a.xyz / max(length(a.xyz), 0.001)) * ka * 0.80 * (1.0 - a.w) + (b.xyz / max(length(b.xyz), 0.001)) * kb * 0.5); ALBEDO = tone * (1.0 - 0.72 * a.w) * (1.0 - 0.5 * b.w * (1.0 - ka)) * (0.90 + 0.20 * sin(op.x * 310.0 + 2.0 * sin(op.y * 270.0)) * sin(op.y * 290.0 + op.z * 330.0)); ROUGHNESS = 0.92; SPECULAR = 0.25; AO = (1.0 - 0.75 * a.w) * (1.0 - 0.4 * kb * b.w); NORMAL = normalize((VIEW_MATRIX * vec4(mat3(MODEL_MATRIX) * n, 0.0)).xyz) * (FRONT_FACING ? 1.0 : -1.0);
}
