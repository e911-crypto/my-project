shader_type spatial;
// Пыльный вихрь: столб крутящейся пыли ходом луча в коробке. Внутри — просвет, стенка из витков, внизу юбка из песка, верх расползается. Коробка 24 × 40 × 24 м, низ на грунте.
render_mode blend_mix, depth_draw_never, cull_front, shadows_disabled, unshaded, fog_disabled, depth_test_disabled;
uniform sampler3D vol : filter_linear, repeat_enable;
uniform sampler2D dep : hint_depth_texture, repeat_disable, filter_nearest;
global uniform float anim_time;
uniform float R = 1.2;            // радиус у земли, м
uniform float H = 18.0;           // высота столба, м
uniform float k = 1.0;            // сила сейчас, 0…1
uniform float seed = 0.0;
uniform vec3 lean = vec3(0.0);    // наклон по ветру: смещение верха, м
uniform vec3 sun = vec3(0.0, 1.0, 0.0); uniform vec3 amb = vec3(0.3); uniform vec3 lit = vec3(0.6);
const vec3 HB = vec3(12.0, 20.0, 12.0);
varying vec3 ro; varying vec3 lp;
void vertex() { lp = VERTEX; ro = (inverse(MODEL_MATRIX) * vec4(CAMERA_POSITION_WORLD, 1.0)).xyz; }
float dens(vec3 p, bool fine) {
	float y = p.y + 20.0, h = y / H, t = anim_time; if (y < 0.0 || h > 1.2) return 0.0;
	vec2 ax = lean.xz * h * h + vec2(sin(y * 0.31 + t * 0.9 + seed) + 0.5 * sin(y * 0.83 - t * 1.7 + seed), cos(y * 0.27 - t * 0.7 + seed * 1.7) + 0.5 * cos(y * 0.71 + t * 1.3)) * 0.34 * R * smoothstep(0.0, 5.0, y);      // столб изгибается, как канат
	vec2 q = p.xz - ax; float r = length(q), a = atan(q.y, q.x), rc = R * (0.55 + 1.15 * pow(h, 0.75)), out_ = r / rc; if (out_ > 2.4 && y > 3.2 * R) return 0.0;
	float tw = a + t * 3.3 / (0.6 + 0.8 * R) - 1.3 * log(r / R + 0.35); vec2 c = vec2(cos(tw), sin(tw)) * r;      // спираль крутится как целое: при разной угловой скорости узор со временем наматывался в нити
	vec3 u = vec3(c.x, y * 0.62 - t * 1.1, c.y); float n = textureLod(vol, u / (4.6 * R) + seed, 0.0).r; if (fine) n = n * 0.52 + textureLod(vol, u / (1.7 * R) + 0.37, 0.0).r * 0.30 + textureLod(vol, u / (0.62 * R) + 0.71, 0.0).r * 0.18;
	float band = 0.5 + 0.5 * sin(tw * 2.0 - y * 1.25 / R + n * 7.0);                       // два витка вдоль стенки
	float body = exp(-pow(max(out_ - 0.25, 0.0) / 0.80, 2.0)) * (0.62 + 0.75 * band * smoothstep(0.35, 0.9, out_));
	float lo = mix(0.30, 0.56, smoothstep(0.0, 1.0, h)) + 0.10 * smoothstep(0.6, 1.6, out_);      // кверху и к краю рвётся на клочья
	float col = body * smoothstep(lo, lo + 0.24, n) * mix(2.3, 0.45, smoothstep(0.0, 0.75, h)) * smoothstep(1.15, 0.55, h);
	float rs = r / R, n2 = textureLod(vol, vec3(c.x, y * 0.7 - t * 0.35, c.y) / (3.1 * R) + seed + 0.19, 0.0).r, top = R * (0.25 + 1.5 * exp(-pow((rs - 0.8) / 0.8, 2.0))) * (0.25 + 1.9 * smoothstep(0.30, 0.75, n2));             // подол: песок отбрасывает от подошвы, он встаёт валиком и оседает
	float sk = smoothstep(top, top * 0.1, y) * exp(-pow(max(rs - 0.7, 0.0) / 1.15, 2.0)) * smoothstep(0.42, 0.70, n * 0.55 + n2 * 0.45 + 0.10 * (1.0 - y / top)) * 2.4;
	return (col + sk) * k;
}
void fragment() {
	vec3 rd = normalize(lp - ro), a = (-HB - ro) / rd, b = (HB - ro) / rd, mn = min(a, b), mx = max(a, b); float t0 = max(max(mn.x, max(mn.y, mn.z)), 0.0), t1 = min(mx.x, min(mx.y, mx.z));
	vec4 q = INV_PROJECTION_MATRIX * vec4(SCREEN_UV * 2.0 - 1.0, textureLod(dep, SCREEN_UV, 0.0).r, 1.0); t1 = min(t1, q.w > 1e-7 ? length(q.xyz / q.w) : 1e9); if (t1 <= t0) discard;
	vec2 dd = rd.xz, oc = ro.xz - lean.xz * 0.4; float dl = max(dot(dd, dd), 1e-5), tc = -dot(oc, dd) / dl, rr = 3.6 * R + length(lean.xz) * 0.6 + 1.0, hh = rr * rr - (dot(oc, oc) - tc * tc * dl); if (hh <= 0.0) discard;      // только цилиндр вокруг столба
	float s = sqrt(hh / dl); t0 = max(t0, tc - s); t1 = min(t1, tc + s); if (t1 <= t0) discard;
	const int N = 72; float st = (t1 - t0) / float(N), j = fract(52.9829189 * fract(dot(FRAGCOORD.xy, vec2(0.06711056, 0.00583715)))) * 0.45 + 0.275, T = 1.0; vec3 c = vec3(0.0); float hg = 0.85 + 0.9 * pow(max(dot(rd, sun), 0.0), 5.0);
	for (int i = 0; i < N; i++) { vec3 p = ro + rd * (t0 + st * (float(i) + j)); float d = dens(p, true); if (d < 0.01) continue;
		float sh = exp(-(dens(p + sun * 0.35 * R, true) + dens(p + sun * 1.0 * R, false) * 1.4) * 0.38), al = 1.0 - exp(-d * st * 0.62 / max(R, 0.5)); c += T * al * (amb * (0.55 + 0.45 * smoothstep(0.0, 5.0, p.y + 20.0)) + lit * (sh + 0.34) * hg); T *= 1.0 - al; if (T < 0.03) break; }
	float w = 1.0 - T; if (w < 0.004) discard; ALBEDO = c / w; ALPHA = clamp(w, 0.0, 0.96);
}
