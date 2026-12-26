shader_type spatial;
// Ткань в кабине, которая колышется на ходу: шторы на струне (kind 0) и ленты ремней между креплениями (kind 1). Отклонение считает SwayCloth.
render_mode cull_disabled, diffuse_burley, specular_schlick_ggx;
uniform vec3 col = vec3(0.1);         // линейный цвет
uniform float rough = 0.85;
uniform float spec = 0.4;
uniform float metal = 0.0;
uniform vec3 back = vec3(0.0);        // просвет ткани
uniform sampler2D nrm : hint_normal, repeat_enable, filter_linear_mipmap_anisotropic;
uniform float ns = 0.0;               // сила рисунка ткани
uniform float per_m = 20.0;           // повторов рисунка на метр
uniform int kind = 0;
uniform vec4 ext = vec4(2.65, 1.80, 0.90, 3.60);      // верх, низ; |x| боковых окон, |z| заднего окна — туда ткань не пускает стекло
uniform vec2 sw0 = vec2(0.0);         // отклонение низа, м: две штормы рядом качаются не в такт
uniform vec2 sw1 = vec2(0.0);
varying vec3 op;
varying vec3 on;
void vertex() {
	op = VERTEX; on = NORMAL;
	float k = 0.5 + 0.5 * sin(VERTEX.z * 2.3 + VERTEX.x * 1.7); vec2 d = mix(sw0, sw1, k); float w;
	if (kind == 0) {
		float t = clamp((ext.x - VERTEX.y) / (ext.x - ext.y), 0.0, 1.1); w = t * t * (1.6 - 0.6 * t);
		d.x = abs(VERTEX.x) > ext.z ? -sign(VERTEX.x) * clamp(-sign(VERTEX.x) * d.x, -0.012, 0.16) : d.x;
		d.y = abs(VERTEX.z) > ext.w ? -sign(VERTEX.z) * clamp(-sign(VERTEX.z) * d.y, -0.012, 0.16) : d.y;
	} else {
		w = sin(3.14159 * clamp((ext.x - VERTEX.y) / (ext.x - ext.y), 0.0, 1.0));
		d.x = -sign(VERTEX.x) * clamp(-sign(VERTEX.x) * d.x, -0.001, 0.02);
	}
	VERTEX += vec3(d.x, dot(d, d) * 0.5 / max(ext.x - ext.y, 0.1), d.y) * w;
	NORMAL = normalize(NORMAL + vec3(0.0, dot(NORMAL.xz, d) * w * 2.0, 0.0));
}
void fragment() {
	vec3 n = normalize(on);
	if (ns > 0.0) {
		vec3 a = pow(abs(n), vec3(4.0)); a /= a.x + a.y + a.z; vec3 q = op * per_m;
		vec2 nx = texture(nrm, q.zy).xy * 2.0 - 1.0, ny = texture(nrm, q.xz).xy * 2.0 - 1.0, nz = texture(nrm, q.xy).xy * 2.0 - 1.0;
		vec3 g = vec3(0.0, nx.y, nx.x) * a.x + vec3(ny.x, 0.0, ny.y) * a.y + vec3(nz.x, nz.y, 0.0) * a.z;
		NORMAL = normalize(NORMAL + (mat3(VIEW_MATRIX) * MODEL_NORMAL_MATRIX * g) * ns);
	}
	ALBEDO = col; ROUGHNESS = rough; SPECULAR = spec; METALLIC = metal; BACKLIGHT = back;
}
