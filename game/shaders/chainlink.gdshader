shader_type spatial;
render_mode cull_disabled, blend_mix, depth_draw_never, specular_schlick_ggx, shadows_disabled;
// Сетка-рабица 50 × 50 × 2,5 мм с переплетением: проволока считается по формуле, вдали переходит в среднее покрытие без ряби.
global uniform float ground_wet;
const float S = 0.0707; const float W = 0.00135;
varying float up;
void vertex() { up = VERTEX.y; }
void fragment() {
	vec2 p = UV; float fw = max(length(dFdx(p)), length(dFdy(p)));
	float a = (p.x + p.y) / 1.41421, b = (p.x - p.y) / 1.41421; float s = 0.05;
	float da = (fract(a / s) - 0.5) * s, db = (fract(b / s) - 0.5) * s;
	float ov = step(0.5, fract((floor(a / s) + floor(b / s)) * 0.5 + 0.25));
	float ca = clamp((W - abs(da)) / max(fw, 1e-6) + 0.5, 0.0, 1.0), cb = clamp((W - abs(db)) / max(fw, 1e-6) + 0.5, 0.0, 1.0);
	float far = smoothstep(0.006, 0.02, fw), avg = 0.105; float al = mix(max(ca, cb), avg, far);
	bool fa = ov > 0.5 ? ca > 0.3 : cb < 0.3; vec2 dir = fa ? vec2(1.0, 1.0) : vec2(1.0, -1.0); float o = clamp((fa ? da : db) / W, -1.0, 1.0);
	vec3 n = normalize(vec3(dir / 1.41421 * o, sqrt(max(1.0 - o * o, 0.05)))); if (!FRONT_FACING) n.z = -n.z;
	NORMAL_MAP = vec3(n.xy * 0.5 + 0.5, 1.0); NORMAL_MAP_DEPTH = 1.0 - far;
	ALBEDO = vec3(0.50, 0.51, 0.52); METALLIC = 0.75; ROUGHNESS = mix(0.42, 0.25, ground_wet); ALPHA = al;
}
