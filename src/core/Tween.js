// Плавные переходы для сценариев (yield tween(...)). Сглаживание smoothstep — без рывков.
export function tween(obj, key, to, dur, ease = true) {
  const from = obj[key]; let t = 0;
  return (dt) => {
    t += dt; const k = Math.min(1, t / dur); const e = ease ? k * k * (3 - 2 * k) : k;
    obj[key] = from + (to - from) * e; return k >= 1;
  };
}
// несколько параметров одновременно: [[obj,key,to], ...]
export function tweenMany(list, dur, ease = true) {
  const from = list.map(([o, k]) => o[k]); let t = 0;
  return (dt) => {
    t += dt; const k = Math.min(1, t / dur); const e = ease ? k * k * (3 - 2 * k) : k;
    list.forEach(([o, key, to], i) => { o[key] = from[i] + (to - from[i]) * e; }); return k >= 1;
  };
}
export function angleTo(obj, key, to, dur) {
  let from = obj[key]; let d = to - from; while (d > Math.PI) d -= 2 * Math.PI; while (d < -Math.PI) d += 2 * Math.PI;
  return tween(obj, key, from + d, dur);
}
export function both(...conds) { const done = conds.map(() => false); return (dt) => { conds.forEach((c, i) => { if (!done[i]) done[i] = c(dt); }); return done.every(Boolean); }; }
