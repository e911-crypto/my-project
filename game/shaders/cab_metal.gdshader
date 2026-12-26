shader_type spatial;
render_mode diffuse_burley, specular_schlick_ggx;
// Серебристые и хромированные накладки внутри салона. Обычный металл брал отражение неба со всех сторон, хотя сверху — крыша,
// снизу — пол: накладка выходила ровной белёсой полосой. Здесь отражение остаётся только в сторону окон, остальное — полутьма салона.
uniform vec3 tone = vec3(0.50, 0.51, 0.53);      // линейный цвет
uniform float rough = 0.34;
uniform float brush = 0.0;                        // 1 — шлифованный: тонкие продольные риски
uniform float dust = 0.10;
varying vec3 on;
varying vec3 op;
varying vec3 ev;
float h1(vec2 p) { p = fract(p * vec2(0.1031, 0.1130)); p += dot(p, p.yx + 33.33); return fract((p.x + p.y) * p.x); }
void vertex() {
	op = VERTEX; on = NORMAL;
	ev = (inverse(MODEL_MATRIX) * vec4(CAMERA_POSITION_WORLD, 1.0)).xyz - VERTEX;
}
void fragment() {
	vec3 n = normalize(on) * (FRONT_FACING ? 1.0 : -1.0), v = normalize(ev), r = reflect(-v, n);
	float s = 0.10 + rough * 0.55;                // чем грубее, тем мягче край окна в отражении
	float w = smoothstep(-0.06 - s, -0.06 + s, r.y) * (1.0 - smoothstep(0.46 - s, 0.46 + s, r.y));      // от подоконника до крыши
	float a = abs(r.x) / max(length(r.xz), 0.05);
	w *= 1.0 - 0.55 * smoothstep(0.62 - s, 0.62, a) * (1.0 - smoothstep(0.80, 0.80 + s, a));      // стойки кузова между лобовым и боковым
	float px = max(length(dFdx(op)), length(dFdy(op)));
	float b = brush * (h1(floor(vec2(op.y * 9000.0, op.z * 9000.0))) - 0.5) * (1.0 - smoothstep(0.00006, 0.00025, px));
	float d = dust * clamp(n.y, 0.0, 1.0);
	ALBEDO = mix(tone * mix(0.42, 1.0, w) * (1.0 + 0.25 * b), vec3(0.16, 0.14, 0.115), d);
	METALLIC = mix(0.55, 0.92, w) * (1.0 - d);
	ROUGHNESS = clamp(rough + 0.10 * b + 0.3 * d, 0.05, 1.0);
	SPECULAR = 0.5 * mix(0.25, 1.0, w);
}
