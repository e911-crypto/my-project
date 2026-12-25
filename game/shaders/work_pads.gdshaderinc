#ifndef WORK_PADS_INC
#define WORK_PADS_INC
// Рабочие площадки забоев (WorkPads): бульдозер их планирует, самосвалы укатывают — нет ни бугров, ни травы. Подключать после land_fields.gdshaderinc.
global uniform vec4 work_pad1;      // место экскаватора x, z и направление на забой
global uniform vec4 work_pad2;
global uniform vec4 work_lvl;       // отметки площадок; z — 1: данные есть
float wp_one(vec2 p, vec4 e, float lvl, float h) {
	vec2 d = p - e.xy, q = vec2(dot(d, e.zw), dot(d, vec2(-e.w, e.z)));
	float o = length(max(vec2(0.0), abs(q - vec2(-22.0, 10.0)) - vec2(68.0, 58.0)));
	return o > 14.0 ? 0.0 : smoothstep(10.0, 0.0, o + (lf_noise(p / 5.0) - 0.5) * 6.0) * smoothstep(3.0, 1.2, abs(h - lvl));
}
float wp_worked(vec2 p, float h) { return work_lvl.z < 0.5 ? 0.0 : max(wp_one(p, work_pad1, work_lvl.x, h), wp_one(p, work_pad2, work_lvl.y, h)); }
#endif
