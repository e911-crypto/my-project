#ifndef WIND_GLOBAL_INC
#define WIND_GLOBAL_INC
global uniform vec3 wind_vec;      // ветер с порывами в этот миг, м/с
global uniform vec3 wind_run;      // xy — путь воздуха с начала игры, м (порыв бежит по земле вместе с ним); z — накопленная фаза трепета листа, рад
float wd_h(vec2 p) { vec3 q = fract(vec3(p.xyx) * 0.1031); q += dot(q, q.yzx + 33.33); return fract((q.x + q.y) * q.z); }
// Порыв в точке 0…1: одна и та же волна проходит по траве, кустам и деревьям
float wd_gust(vec2 p) { vec2 s = (p - wind_run.xy) / 11.0, i = floor(s), f = s - i; f = f * f * (3.0 - 2.0 * f); return mix(mix(wd_h(i), wd_h(i + vec2(1.0, 0.0)), f.x), mix(wd_h(i + vec2(0.0, 1.0)), wd_h(i + vec2(1.0, 1.0)), f.x), f.y); }
// Нагрузка ветра на крону, 1 — при 10 м/с: сперва растёт с квадратом скорости, в сильный ветер ветви складываются по потоку и рост замедляется
float wd_load(float ws) { float q = ws * ws / 100.0; return 1.5 * q / (1.0 + 0.5 * q); }
#endif
