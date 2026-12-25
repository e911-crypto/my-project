shader_type spatial;
// Дождеприёмник: луч взгляда идёт сквозь чугунную решётку в настоящий колодец — боковины прутьев, бетонные стенки, вода на дне с кругами, труба в стенке.
// Плоскость 1,12 × 0,56 м: в середине рама 0,82 × 0,42, вокруг — заплатка асфальта с битумным швом. Оси: UV x — вдоль бордюра, y — от камня.
render_mode blend_mix, depth_draw_opaque, cull_back;
#include "res://shaders/rain_film.gdshaderinc"
global uniform float anim_time;
global uniform float ground_wet;
uniform float run = 0.0;
varying vec3 vd; varying vec3 lp; varying vec3 w;
const vec2 HF = vec2(0.41, 0.21);      // полуразмер рамы
const vec2 HO = vec2(0.365, 0.165);    // полуразмер проёма
const float PIT = 0.047, BAR = 0.019, BD = 0.045, RIB = 0.026, DEEP = 0.95;      // шаг и ширина прута, высота прута, ширина среднего ребра, глубина до воды
void vertex() { lp = VERTEX; w = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz; mat3 m = mat3(MODEL_MATRIX); vd = (w - CAMERA_POSITION_WORLD) * m; }
void fragment() {
	vec3 d = normalize(vd); vec2 p = lp.xz; vec3 nl = vec3(0.0, 1.0, 0.0); vec3 al; float r = 0.7, me = 0.0, ao = 1.0, a = 1.0; float gn = rf_n(w.xz * 90.0), g2 = rf_n(w.xz * 17.0), aa = length(fwidth(p));
	vec2 fr = abs(p) - HF; float df = max(fr.x, fr.y);
	vec3 iron = mix(vec3(0.075, 0.066, 0.058), vec3(0.150, 0.082, 0.045), smoothstep(0.45, 0.8, g2 * 0.7 + gn * 0.3)) * (0.75 + 0.5 * gn), worn = vec3(0.23, 0.225, 0.215);      // чугун: рыжина, верх натёрт колёсами
	if (df > 0.0) {      // заплатка
		vec2 pr = abs(p) - vec2(0.56, 0.28); float ed = max(pr.x, pr.y) + 0.045 * (rf_n(w.xz * 9.0) - 0.2); a = 1.0 - smoothstep(-0.02, 0.0, ed); al = vec3(0.060, 0.058, 0.056) * (0.6 + 0.8 * gn); float sm = smoothstep(-0.030, -0.018, ed) + (1.0 - smoothstep(0.003, 0.010, df)); al = mix(al, vec3(0.014), clamp(sm, 0.0, 1.0)); r = mix(0.92, 0.45, clamp(sm, 0.0, 1.0)); r = mix(r, 0.22, ground_wet * 0.8); al *= mix(1.0, 0.6, ground_wet);
		nl = normalize(vec3((gn - 0.5) * 0.5, 1.0, (rf_n(w.zx * 90.0) - 0.5) * 0.5));
	} else {
		vec2 op = abs(p) - HO; float dx = mod(p.x + PIT * 0.5, PIT) - PIT * 0.5; bool top = max(op.x, op.y) > 0.0 || abs(dx) < BAR * 0.5 || abs(p.y) < RIB * 0.5;
		if (top) { float e = max(op.x, op.y) > 0.0 ? min(-df, max(op.x, op.y)) : (abs(p.y) < RIB * 0.5 ? RIB * 0.5 - abs(p.y) : BAR * 0.5 - abs(dx)); float bv = 1.0 - smoothstep(0.0, 0.005, e); al = mix(iron, worn * (0.7 + 0.6 * gn), (1.0 - bv) * smoothstep(0.35, 0.75, g2 + 0.25)); me = 0.55; r = mix(0.42, 0.65, gn); r = mix(r, 0.12, ground_wet * 0.75);
			if (max(op.x, op.y) <= 0.0 && abs(p.y) >= RIB * 0.5) nl = normalize(vec3(sign(dx) * bv * 0.9, 1.0, 0.0)); ao = mix(1.0, 0.75, bv);
			if (max(op.x, op.y) > 0.0) { float seam = 1.0 - smoothstep(0.0015, 0.004, abs(-df - 0.020)); al *= 1.0 - 0.75 * seam; }      // щель между рамой и решёткой
		} else {
			float dn = max(-d.y, 0.02), cx = floor((p.x + PIT * 0.5) / PIT) * PIT, sx = d.x > 0.0 ? 1.0 : -1.0, slot = PIT - BAR, x0 = dx > 0.0 ? dx - BAR * 0.5 : PIT - BAR * 0.5 + dx;      // место в прозоре
			float gap = sx > 0.0 ? slot - x0 : x0, tx = abs(d.x) > 1e-4 ? gap / abs(d.x) : 1e3; float half_ = p.y > 0.0 ? 1.0 : -1.0, zz = abs(p.y), szz = d.z * half_, tz = szz > 0.0 ? (HO.y - zz) / max(szz, 1e-4) : (zz - RIB * 0.5) / max(-szz, 1e-4), tb = BD / dn, tm = min(tx, tz);
			if (tm < tb) { float h = tm * dn; nl = tx < tz ? vec3(-sx, 0.0, 0.0) : vec3(0.0, 0.0, -sign(d.z)); al = iron * 0.9; me = 0.3; r = mix(0.6, 0.16, max(ground_wet * 0.7, run)); ao = mix(0.75, 0.22, h / BD);
				if (run > 0.02) { vec2 u = tx < tz ? vec2(p.y + d.z * tm, -h) : vec2(p.x + d.x * tm, -h); float q = rf_n(vec2(u.x * 140.0, u.y * 24.0 + anim_time * 9.0)); nl = normalize(nl + vec3(0.0, 0.0, 1.0) * (q - 0.5) * run); al += vec3(0.05) * run * smoothstep(0.6, 0.85, q); } }
			else {      // ниже решётки — камера
				vec3 o = vec3(p.x, 0.0, p.y); vec2 bx = vec2(0.36, 0.19); float ta = ((d.x > 0.0 ? bx.x : -bx.x) - o.x) / (abs(d.x) > 1e-4 ? d.x : 1e-4), tc = ((d.z > 0.0 ? bx.y : -bx.y) - o.z) / (abs(d.z) > 1e-4 ? d.z : 1e-4), tw = DEEP / dn, th = min(min(ta, tc), tw); vec3 h = o + d * th; float dep = -h.y;
				if (tw <= min(ta, tc)) { vec2 rg = rf_rings(h.xz * 1.4, anim_time, 0.25 + 0.75 * run); nl = normalize(vec3(rg.x, 1.0, rg.y)); al = vec3(0.012, 0.011, 0.009); r = 0.05; ao = 0.10; }
				else { bool sd = ta < tc; vec2 u = sd ? h.zy : h.xy; nl = sd ? vec3(-sign(d.x), 0.0, 0.0) : vec3(0.0, 0.0, -sign(d.z)); float nn = rf_n(u * vec2(14.0, 5.0)) * 0.6 + rf_n(u * 60.0) * 0.4; al = vec3(0.21, 0.195, 0.175) * (0.55 + 0.7 * nn) * mix(1.0, 0.45, smoothstep(0.35, 0.8, dep)); r = mix(0.85, 0.25, run); ao = exp(-dep * 3.4) * 0.55;
					if (sd && length(vec2(h.z, h.y + 0.62)) < 0.115) { al *= 0.05; ao *= 0.3; }      // труба к следующему колодцу
					if (abs(fract(h.y / 0.30) - 0.5) > 0.485) al *= 0.55; }
			}
			al *= ao; float far = smoothstep(0.004, 0.018, aa); al = mix(al, vec3(0.020, 0.018, 0.016), far * 0.6);
		}
	}
	ALBEDO = al; ROUGHNESS = r; METALLIC = me; SPECULAR = 0.4 * mix(0.3, 1.0, ao); AO = ao; AO_LIGHT_AFFECT = 0.9; ALPHA = a;
	NORMAL = normalize((VIEW_MATRIX * vec4(normalize(mat3(MODEL_MATRIX) * nl), 0.0)).xyz);
}
