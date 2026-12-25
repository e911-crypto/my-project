shader_type spatial;
render_mode blend_mix, depth_draw_always, cull_back, diffuse_burley, specular_schlick_ggx, shadows_disabled;
// Вода плавательного бассейна: прозрачная, дно видно через преломление, красный свет гаснет по длине пути, по дну и стенкам ходит
// световая сетка. Отражения: луч по глубине кадра, а где он вышел за край — снимок помещения (зонд отражений). Поверхность ставит SportCenter.
uniform vec3 absorb = vec3(0.34, 0.060, 0.030);      // ослабление чистой воды, 1/м
uniform vec3 scatter : source_color = vec3(0.10, 0.36, 0.42);      // слабая голубизна рассеяния
uniform float amp : hint_range(0.0, 3.0) = 1.0;      // высота ряби: 1 — плавают 2–3 человека
uniform float caustic : hint_range(0.0, 3.0) = 1.0;
global uniform float anim_time;
uniform sampler2D scr : hint_screen_texture, repeat_disable, filter_linear_mipmap;
uniform sampler2D dep : hint_depth_texture, repeat_disable, filter_nearest;
varying vec3 wpos;

void vertex() { wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz; }

float h1(float n) { return fract(sin(n * 127.1) * 43758.5453); }
// Уклоны ряби: волны всех направлений (отражаются от бортов); волны мельче точки кадра уходят в шероховатость (z)
vec3 waves(vec2 p, float px) {
	vec2 g = vec2(0.0);
	float lost = 0.0;
	vec2 q = p + 0.22 * vec2(sin(p.y * 1.9 + anim_time * 0.31), sin(p.x * 1.6 - anim_time * 0.27));
	for (int i = 0; i < 12; i++) {
		float fi = float(i);
		float a = h1(fi + 1.0) * 6.2832;
		float l = 1.70 * pow(0.80, fi);
		float k = 6.2832 / l;
		float w = sqrt(9.81 * k + 0.000074 * k * k * k);
		vec2 d = vec2(cos(a), sin(a));
		float keep = 1.0 - smoothstep(0.20, 0.55, px / l);
		float am = 0.0165 * pow(0.965, fi) * amp * (0.65 + 0.35 * sin(dot(p, vec2(d.y, -d.x)) * 0.9 + fi));
		g += d * cos(dot(q, d) * k - anim_time * w + fi * 2.1) * am * keep;
		lost += am * am * (1.0 - keep * keep) * 0.5;
	}
	return vec3(g, lost);
}
// Световая сетка: свет, собранный волнами, — тонкие яркие прожилки и тёмные ячейки
float net(vec2 p, float t) {
	vec2 i = p;
	float c = 1.0;
	for (int n = 0; n < 4; n++) {
		float s = t * (1.0 - 3.2 / float(n + 1));
		i = p + vec2(cos(s - i.x) + sin(s + i.y), sin(s - i.y) + cos(s + i.x));
		c += 1.0 / length(vec2(p.x / (sin(i.x + s) / 0.005), p.y / (cos(i.y + s) / 0.005)));
	}
	c = 1.17 - pow(c / 4.0, 1.4);
	return pow(abs(c), 8.0);
}
vec3 vpos(vec2 uv, float d, mat4 inv) {
	vec4 q = inv * vec4(uv * 2.0 - 1.0, d, 1.0);
	return q.xyz / q.w;
}
void fragment() {
	vec3 toc = CAMERA_POSITION_WORLD - wpos;
	float dist = length(toc);
	vec3 V = toc / dist;
	float px = length(fwidth(wpos.xz));
	vec3 wv = waves(wpos.xz, px);
	vec3 n = normalize(vec3(-wv.x, 1.0, -wv.y));
	vec3 nv = normalize((VIEW_MATRIX * vec4(n, 0.0)).xyz);
	// преломление: точка дна в кадре, сдвинутая уклоном волны; если там предмет ближе воды — без сдвига
	vec3 p0 = vpos(SCREEN_UV, texture(dep, SCREEN_UV).r, INV_PROJECTION_MATRIX);
	float t0 = max(length(p0) - length(VERTEX), 0.0);
	vec2 of = (VIEW_MATRIX * vec4(n - vec3(0.0, 1.0, 0.0), 0.0)).xy * clamp(t0, 0.0, 1.8) * 0.30 / max(dist * 0.55, 0.7);
	vec2 uv = clamp(SCREEN_UV + of * vec2(1.0, -1.0) * vec2(VIEWPORT_SIZE.y / VIEWPORT_SIZE.x, 1.0), vec2(0.001), vec2(0.999));
	vec3 p1 = vpos(uv, texture(dep, uv).r, INV_PROJECTION_MATRIX);
	float t1 = length(p1) - length(VERTEX);
	if (t1 <= 0.0) {
		uv = SCREEN_UV;
		t1 = t0;
		p1 = p0;
	}
	vec3 wb = (INV_VIEW_MATRIX * vec4(p1, 1.0)).xyz;
	float deep = clamp(wpos.y - wb.y, 0.0, 4.0);
	float path = min(t1, deep / max(0.66, V.y));
	vec3 T = exp(-absorb * (path + deep * 1.1));
	vec3 behind = textureLod(scr, uv, 0.0).rgb;
	// световая сетка в точке дна: мельче и резче у поверхности, крупнее и мягче на глубине
	vec2 cp = wb.xz + vec2(0.35, 0.22) * deep;
	float c1 = net(mod(cp * 3.1, 6.2832) - 250.0, anim_time * 0.55 + 23.0);
	float c2 = net(mod(cp.yx * 2.3 + 1.7, 6.2832) - 250.0, anim_time * 0.42 + 5.0);
	float ca = (min(c1, 1.6) * 0.6 + min(c2, 1.6) * 0.5) * smoothstep(0.02, 0.30, deep) * (1.0 - smoothstep(0.02, 0.10, length(fwidth(cp)))) ;
	behind *= 1.0 + caustic * (ca * 0.85 - 0.16) * smoothstep(0.02, 0.30, deep);
	// отражение лучом по кадру
	vec3 vd = normalize(VERTEX);
	vec3 rd = reflect(vd, nv);
	float hit = 0.0;
	vec3 rc = vec3(0.0);
	float st = 0.10 + dist * 0.012;
	vec3 rp = VERTEX + nv * 0.01;
	for (int i = 0; i < 40; i++) {
		rp += rd * st;
		st *= 1.115;
		vec4 c = PROJECTION_MATRIX * vec4(rp, 1.0);
		vec2 u2 = c.xy / c.w * 0.5 + 0.5;
		if (c.w <= 0.0 || u2.x < 0.0 || u2.x > 1.0 || u2.y < 0.0 || u2.y > 1.0) {
			break;
		}
		float zs = vpos(u2, textureLod(dep, u2, 0.0).r, INV_PROJECTION_MATRIX).z;
		float dz = zs - rp.z;
		if (dz > 0.0 && dz < st * 1.6 + 0.12) {
			vec3 lo = rp - rd * st;
			vec3 hi = rp;
			for (int k = 0; k < 5; k++) {
				vec3 md = (lo + hi) * 0.5;
				vec4 cm = PROJECTION_MATRIX * vec4(md, 1.0);
				u2 = cm.xy / cm.w * 0.5 + 0.5;
				if (vpos(u2, textureLod(dep, u2, 0.0).r, INV_PROJECTION_MATRIX).z > md.z) {
					hi = md;
				} else {
					lo = md;
				}
			}
			vec2 e = smoothstep(vec2(0.0), vec2(0.08), u2) * (1.0 - smoothstep(vec2(0.92), vec2(1.0), u2));
			hit = e.x * e.y * step((INV_VIEW_MATRIX * vec4(hi, 1.0)).y + 0.0, 1000.0) * step(wpos.y + 0.004, (INV_VIEW_MATRIX * vec4(hi, 1.0)).y);
			rc = textureLod(scr, u2, 0.0).rgb;
			break;
		}
	}
	float F = 0.02 + 0.98 * pow(1.0 - clamp(dot(n, V), 0.0, 1.0), 5.0);
	F = min(F, 0.80);
	ROUGHNESS = clamp(sqrt(0.0003 + wv.z * 2.0), 0.02, 0.22);
	SPECULAR = 0.25 * (1.0 - hit);
	NORMAL = nv;
	ALBEDO = scatter * scatter * (1.0 - T) * 0.30;
	EMISSION = behind * T * (1.0 - F) + rc * hit * F;
	ALPHA = smoothstep(0.0, 0.012, max(t0 * V.y, deep));
}
