import * as THREE from 'three';

// Процедурные текстуры (генерируются при загрузке, без внешних файлов):
// скальная порода с трещинами, грунт/щебень, укатанная дорога с колеёй, снег.
function rng(seed) { let s = seed >>> 0; return () => { s = (s + 0x6D2B79F5) >>> 0; let t = s; t = Math.imul(t ^ (t >>> 15), t | 1); t ^= t + Math.imul(t ^ (t >>> 7), t | 61); return ((t ^ (t >>> 14)) >>> 0) / 4294967296; }; }
function valueNoise(size, cells, seed) {
  const r = rng(seed); const g = new Float32Array((cells + 1) * (cells + 1)); for (let i = 0; i < g.length; i++) g[i] = r();
  for (let i = 0; i <= cells; i++) { g[i * (cells + 1) + cells] = g[i * (cells + 1)]; g[cells * (cells + 1) + i] = g[i]; } // бесшовность
  const out = new Float32Array(size * size);
  for (let y = 0; y < size; y++) for (let x = 0; x < size; x++) {
    const fx = x / size * cells, fy = y / size * cells; const xi = Math.floor(fx), yi = Math.floor(fy); const u = fx - xi, v = fy - yi;
    const su = u * u * (3 - 2 * u), sv = v * v * (3 - 2 * v);
    const a = g[yi * (cells + 1) + xi], b = g[yi * (cells + 1) + xi + 1], c = g[(yi + 1) * (cells + 1) + xi], d = g[(yi + 1) * (cells + 1) + xi + 1];
    out[y * size + x] = (a * (1 - su) + b * su) * (1 - sv) + (c * (1 - su) + d * su) * sv;
  }
  return out;
}
function fbm(size, seed, octaves = [[4, 0.5], [8, 0.25], [16, 0.15], [32, 0.1], [64, 0.06]]) {
  const out = new Float32Array(size * size); let tot = 0;
  octaves.forEach(([c, w], i) => { const n = valueNoise(size, c, seed + i * 101); for (let k = 0; k < out.length; k++) out[k] += n[k] * w; tot += w; });
  for (let k = 0; k < out.length; k++) out[k] /= tot; return out;
}
// трещины по Вороному (бесшовные)
function cracks(size, n, seed) {
  const r = rng(seed); const pts = []; for (let i = 0; i < n; i++) pts.push([r() * size, r() * size]);
  const out = new Float32Array(size * size);
  for (let y = 0; y < size; y++) for (let x = 0; x < size; x++) {
    let d1 = 1e9, d2 = 1e9;
    for (const [px, py] of pts) for (let ox = -1; ox <= 1; ox++) for (let oy = -1; oy <= 1; oy++) {
      const dx = x - (px + ox * size), dy = y - (py + oy * size); const d = dx * dx + dy * dy; if (d < d1) { d2 = d1; d1 = d; } else if (d < d2) d2 = d;
    }
    out[y * size + x] = Math.sqrt(d2) - Math.sqrt(d1);
  }
  return out;
}
function toTexture(size, fn, srgb = true) {
  const cv = document.createElement('canvas'); cv.width = cv.height = size; const g = cv.getContext('2d'); const img = g.createImageData(size, size);
  for (let i = 0; i < size * size; i++) { const [r, gg, b] = fn(i); img.data[i * 4] = r; img.data[i * 4 + 1] = gg; img.data[i * 4 + 2] = b; img.data[i * 4 + 3] = 255; }
  g.putImageData(img, 0, 0);
  const t = new THREE.CanvasTexture(cv); t.wrapS = t.wrapT = THREE.RepeatWrapping; t.anisotropy = 8; if (srgb) t.colorSpace = THREE.SRGBColorSpace; t.generateMipmaps = true; t.minFilter = THREE.LinearMipmapLinearFilter; return t;
}
const clamp = (v) => Math.max(0, Math.min(255, v));

export function makeTextures() {
  const S = 256;
  const n1 = fbm(S, 11), n2 = fbm(S, 23, [[16, 0.5], [32, 0.3], [64, 0.2]]), cr = cracks(S, 22, 7), cr2 = cracks(S, 70, 9);
  // скала: слоистость + трещины + зернистость (значения около 0.5 → множитель к цвету зоны)
  const rock = toTexture(S, (i) => {
    const y = Math.floor(i / S); const strata = Math.sin(y / S * Math.PI * 2 * 9 + n1[i] * 6) * 0.06;
    const c = Math.min(1, cr[i] / 2.5), c2 = Math.min(1, cr2[i] / 1.5);
    let v = 0.55 + (n1[i] - 0.5) * 0.5 + (n2[i] - 0.5) * 0.3 + strata; v *= 0.85 + 0.15 * c; v *= 0.9 + 0.1 * c2;
    return [clamp(v * 255 * 1.02), clamp(v * 255 * 0.98), clamp(v * 255 * 0.93)];
  });
  // грунт/щебень: мелкие камешки
  const r = rng(5); const pebbles = new Float32Array(S * S);
  for (let k = 0; k < 900; k++) { const cx = r() * S, cy = r() * S, rad = 0.8 + r() * 2.4, sh = r() * 0.5 - 0.15; for (let y = -3; y <= 3; y++) for (let x = -3; x <= 3; x++) { const d = Math.hypot(x, y); if (d < rad) { const px = ((Math.floor(cx + x) % S) + S) % S, py = ((Math.floor(cy + y) % S) + S) % S; pebbles[py * S + px] = sh * (1 - d / rad * 0.6); } } }
  const ground = toTexture(S, (i) => { const v = 0.52 + (n1[i] - 0.5) * 0.35 + (n2[i] - 0.5) * 0.3 + pebbles[i]; return [clamp(v * 255), clamp(v * 250), clamp(v * 238)]; });
  // дорога: укатанный щебень, вдоль оси V — две колеи (тёмные полосы) и следы протектора
  const road = toTexture(S, (i) => {
    const x = i % S, y = Math.floor(i / S); const u = x / S;
    const rut = Math.exp(-Math.pow((u - 0.3) / 0.06, 2)) + Math.exp(-Math.pow((u - 0.7) / 0.06, 2));
    const tread = (Math.sin(y / S * Math.PI * 2 * 40) > 0.6 ? 1 : 0) * rut * 0.06;
    const edge = Math.min(1, Math.min(u, 1 - u) * 8);
    let v = 0.56 + (n2[i] - 0.5) * 0.35 + pebbles[i] * 0.7 - rut * 0.12 - tread; v = v * (0.75 + 0.25 * edge);
    return [clamp(v * 255), clamp(v * 247), clamp(v * 235)];
  });
  road.wrapS = THREE.ClampToEdgeWrapping;
  return { rock, ground, road };
}
