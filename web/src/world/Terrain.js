import * as THREE from 'three';
import { WORLD, PIT, PADS, SITES, FACES, PIT_BOX } from './Layout.js';
import { makeTextures } from './Textures.js';

// Простой value-noise
function hash(x, z) { let h = x * 374761393 + z * 668265263; h = (h ^ (h >>> 13)) * 1274126177; return ((h ^ (h >>> 16)) >>> 0) / 4294967295; }
function vnoise(x, z) {
  const xi = Math.floor(x), zi = Math.floor(z), xf = x - xi, zf = z - zi;
  const u = xf * xf * (3 - 2 * xf), v = zf * zf * (3 - 2 * zf);
  const a = hash(xi, zi), b = hash(xi + 1, zi), c = hash(xi, zi + 1), d = hash(xi + 1, zi + 1);
  return a + (b - a) * u + (c - a) * v + (a - b - c + d) * u * v;
}
export function fbm(x, z) { return vnoise(x / 180, z / 180) * 0.6 + vnoise(x / 60, z / 60) * 0.3 + vnoise(x / 20, z / 20) * 0.1; }
const smooth = (a, b, x) => { const t = Math.min(1, Math.max(0, (x - a) / (b - a))); return t * t * (3 - 2 * t); };

// Карта высот с разрешением 2 м — источник истины для техники, людей и объектов.
// Высоты изменяемы: отвалы растут, полигон заполняется, грейдер выравнивает дорогу.
export class Terrain {
  constructor() {
    this.res = 2;
    this.n = Math.round((WORLD.max - WORLD.min) / this.res) + 1;
    this.h = new Float32Array(this.n * this.n);
    this.zone = new Uint8Array(this.n * this.n); // 0 природа, 1 карьер, 2 площадка, 3 дорога, 4 отвал, 5 полигон
    this.mesh = null;
  }
  idx(i, j) { return j * this.n + i; }
  baseHeight(x, z) {
    let y = (fbm(x + 1000, z - 500) - 0.5) * 14;
    // овраг для полигона ТБО
    const L = SITES.LANDFILL; const dl = Math.hypot(x - L.x, (z - L.z) * 0.7);
    if (dl < L.r * 2) y = Math.min(y, -L.depth * (1 - smooth(L.r * 0.6, L.r * 1.8, dl)) + y * smooth(0, L.r * 2, dl));
    // карьер: неровный контур, уступы разной ширины, скальные выступы
    const dxp = (x - PIT.cx) / PIT.rx, dzp = (z - PIT.cz) / PIT.rz;
    const ang = Math.atan2(dzp, dxp), ca = Math.cos(ang), sa = Math.sin(ang);
    const wob = (vnoise(ca * 2.2 + 30, sa * 2.2 + 30) - 0.5) * 0.12 + (vnoise(ca * 6 + 50, sa * 6 + 50) - 0.5) * 0.05;
    const e = Math.hypot(dxp, dzp) * (1 - wob);
    if (e < 1.1) {
      const blend = smooth(1.0, 1.1, e);
      let py; const band = (1 - PIT.floorE) / PIT.benches;
      if (e <= PIT.floorE) py = -PIT.benchH * PIT.benches + (fbm(x * 0.8 + 7, z * 0.8) - 0.5) * 1.6;
      else {
        // границы уступов смещены индивидуально для каждого горизонта
        let k = 0; const shift = (kk) => (vnoise(ca * 3.5 + kk * 13, sa * 3.5 + kk * 7) - 0.5) * band * 0.5;
        while (k < PIT.benches - 1 && e < 1 - band * (k + 1) + shift(k + 1)) k++;
        const hi = 1 - band * k + shift(k), lo = 1 - band * (k + 1) + shift(k + 1);
        const wall = (lo - hi) * -1 * (0.2 + vnoise(ca * 4 + k * 9, sa * 4 + k * 5) * 0.25);
        const top = -PIT.benchH * k, bot = -PIT.benchH * (k + 1);
        if (e > hi - wall) {
          const t = smooth(hi, hi - wall, e);
          py = top + (bot - top) * t + (fbm(x * 1.7, z * 1.7) - 0.5) * 4.5 * Math.sin(t * Math.PI); // скальный откос с выступами
        } else py = bot + (fbm(x * 1.1 + 3, z * 1.1) - 0.5) * 1.4 + Math.max(0, fbm(x * 0.5, z * 0.5) - 0.62) * 6; // берма: неровности, навалы
        if (e > 1) py = 0;
      }
      y = py * (1 - blend) + y * blend;
    }
    return y;
  }
  build(roads) {
    const n = this.n, r = this.res;
    for (let j = 0; j < n; j++) for (let i = 0; i < n; i++) {
      const x = WORLD.min + i * r, z = WORLD.min + j * r;
      this.h[this.idx(i, j)] = this.baseHeight(x, z);
      const e = Math.hypot((x - PIT.cx) / PIT.rx, (z - PIT.cz) / PIT.rz);
      this.zone[this.idx(i, j)] = (e < 1.12 && this.h[this.idx(i, j)] < -1.5) || e < 0.95 ? 1 : 0;
      const L = SITES.LANDFILL; if (Math.hypot(x - L.x, (z - L.z) * 0.7) < L.r * 1.1) this.zone[this.idx(i, j)] = 5;
    }
    for (const p of PADS) this.stampRect(p.x, p.z, p.w, p.d, p.y, 14, 2);
    const D = SITES.DUMP_ZONE; for (let j = 0; j < n; j++) for (let i = 0; i < n; i++) {
      const x = WORLD.min + i * r, z = WORLD.min + j * r;
      if (x > D.x0 - 30 && x < D.x1 + 10 && z > D.z0 - 10 && z < D.z1 + 5) this.zone[this.idx(i, j)] = 4;
    }
    // рабочие площадки забоев (подрезка уступа)
    for (const F of Object.values(FACES)) if (F.pad) this.stampLocal(F, F.pad, F.level, 8);
    if (roads) roads.stampTerrain(this);
  }
  stampRect(cx, cz, w, d, y, blend, zone) {
    const r = this.res, n = this.n;
    const i0 = Math.max(0, Math.floor((cx - w / 2 - blend - WORLD.min) / r)), i1 = Math.min(n - 1, Math.ceil((cx + w / 2 + blend - WORLD.min) / r));
    const j0 = Math.max(0, Math.floor((cz - d / 2 - blend - WORLD.min) / r)), j1 = Math.min(n - 1, Math.ceil((cz + d / 2 + blend - WORLD.min) / r));
    for (let j = j0; j <= j1; j++) for (let i = i0; i <= i1; i++) {
      const x = WORLD.min + i * r, z = WORLD.min + j * r;
      const dx = Math.max(0, Math.abs(x - cx) - w / 2), dz = Math.max(0, Math.abs(z - cz) - d / 2);
      const dist = Math.hypot(dx, dz); const k = this.idx(i, j);
      const t = 1 - smooth(0, blend, dist);
      this.h[k] = this.h[k] * (1 - t) + y * t;
      if (dist === 0 && zone) this.zone[k] = zone;
    }
  }
  stampLocal(F, P, y, blend) {
    const r = this.res, n = this.n; const R = Math.max(-P.f0, P.f1, -P.s0, P.s1) + blend + 2;
    const i0 = Math.max(0, Math.floor((F.E.x - R - WORLD.min) / r)), i1 = Math.min(n - 1, Math.ceil((F.E.x + R - WORLD.min) / r));
    const j0 = Math.max(0, Math.floor((F.E.z - R - WORLD.min) / r)), j1 = Math.min(n - 1, Math.ceil((F.E.z + R - WORLD.min) / r));
    for (let j = j0; j <= j1; j++) for (let i = i0; i <= i1; i++) {
      const x = WORLD.min + i * r - F.E.x, z = WORLD.min + j * r - F.E.z;
      const fa = x * F.f.x + z * F.f.z, sa = x * F.s.x + z * F.s.z;
      const dx = Math.max(0, P.f0 - fa, fa - P.f1), dz = Math.max(0, P.s0 - sa, sa - P.s1); const d = Math.hypot(dx, dz);
      if (d > blend) continue; const k = this.idx(i, j); const t = 1 - smooth(0, blend, d);
      // подрезка: выше площадки — откос, ниже — отсыпка
      this.h[k] = this.h[k] * (1 - t) + y * t;
    }
  }
  // мягкий подъём/опускание рельефа (отсыпка отвала, засыпка полигона)
  addMound(cx, cz, radius, height) {
    const r = this.res, n = this.n;
    const i0 = Math.max(0, Math.floor((cx - radius - WORLD.min) / r)), i1 = Math.min(n - 1, Math.ceil((cx + radius - WORLD.min) / r));
    const j0 = Math.max(0, Math.floor((cz - radius - WORLD.min) / r)), j1 = Math.min(n - 1, Math.ceil((cz + radius - WORLD.min) / r));
    for (let j = j0; j <= j1; j++) for (let i = i0; i <= i1; i++) {
      const x = WORLD.min + i * r, z = WORLD.min + j * r; const d = Math.hypot(x - cx, z - cz);
      if (d < radius) { const t = 1 - d / radius; this.h[this.idx(i, j)] += height * t * t * (3 - 2 * t); }
    }
    this.dirty = true; this.dirtyBox = this._grow(this.dirtyBox, cx - radius, cz - radius, cx + radius, cz + radius);
  }
  flattenTo(cx, cz, radius, y, k = 0.5) {
    const r = this.res, n = this.n;
    const i0 = Math.max(0, Math.floor((cx - radius - WORLD.min) / r)), i1 = Math.min(n - 1, Math.ceil((cx + radius - WORLD.min) / r));
    const j0 = Math.max(0, Math.floor((cz - radius - WORLD.min) / r)), j1 = Math.min(n - 1, Math.ceil((cz + radius - WORLD.min) / r));
    for (let j = j0; j <= j1; j++) for (let i = i0; i <= i1; i++) {
      const x = WORLD.min + i * r, z = WORLD.min + j * r; const d = Math.hypot(x - cx, z - cz);
      if (d < radius) { const q = this.idx(i, j); this.h[q] += (y - this.h[q]) * k * (1 - d / radius); }
    }
    this.dirty = true; this.dirtyBox = this._grow(this.dirtyBox, cx - radius, cz - radius, cx + radius, cz + radius);
  }
  _grow(b, x0, z0, x1, z1) { if (!b) return [x0, z0, x1, z1]; return [Math.min(b[0], x0), Math.min(b[1], z0), Math.max(b[2], x1), Math.max(b[3], z1)]; }
  heightAt(x, z) {
    const r = this.res; let fx = (x - WORLD.min) / r, fz = (z - WORLD.min) / r;
    fx = Math.min(this.n - 1.001, Math.max(0, fx)); fz = Math.min(this.n - 1.001, Math.max(0, fz));
    const i = Math.floor(fx), j = Math.floor(fz), u = fx - i, v = fz - j;
    const a = this.h[this.idx(i, j)], b = this.h[this.idx(i + 1, j)], c = this.h[this.idx(i, j + 1)], d = this.h[this.idx(i + 1, j + 1)];
    return (a * (1 - u) + b * u) * (1 - v) + (c * (1 - u) + d * u) * v;
  }
  zoneAt(x, z) { const i = Math.round((x - WORLD.min) / this.res), j = Math.round((z - WORLD.min) / this.res); if (i < 0 || j < 0 || i >= this.n || j >= this.n) return 0; return this.zone[this.idx(i, j)]; }

  // Визуальные сетки: общий рельеф (шаг 6 м) + детальная сетка карьера (шаг 2 м) — уступы чёткие, FPS стабильный.
  createMesh() {
    const tex = makeTextures(); this.tex = tex; this.uSnow = { value: 0 };
    const mat = new THREE.MeshStandardMaterial({ vertexColors: true, roughness: 0.95, metalness: 0 });
    mat.onBeforeCompile = (sh) => {
      sh.uniforms.tRock = { value: tex.rock }; sh.uniforms.tGround = { value: tex.ground }; sh.uniforms.uSnow = this.uSnow;
      sh.vertexShader = sh.vertexShader.replace('#include <common>', '#include <common>\nattribute float aSnow; varying float vSnow; varying vec3 vWPos; varying vec3 vWN;')
        .replace('#include <begin_vertex>', '#include <begin_vertex>\n vWPos = (modelMatrix * vec4(transformed, 1.0)).xyz; vWN = normalize(mat3(modelMatrix) * objectNormal); vSnow = aSnow;');
      sh.fragmentShader = sh.fragmentShader.replace('#include <common>', '#include <common>\nuniform sampler2D tRock; uniform sampler2D tGround; uniform float uSnow; varying float vSnow; varying vec3 vWPos; varying vec3 vWN;')
        .replace('#include <color_fragment>', `#include <color_fragment>
  vec3 nW = normalize(vWN); float slope = 1.0 - nW.y;
  vec3 bw = pow(abs(nW), vec3(4.0)); bw /= (bw.x + bw.y + bw.z);
  vec3 rockT = texture2D(tRock, vWPos.zy * 0.09).rgb * bw.x + texture2D(tRock, vWPos.xz * 0.07).rgb * bw.y + texture2D(tRock, vWPos.xy * 0.09).rgb * bw.z;
  vec3 gT = texture2D(tGround, vWPos.xz * 0.12).rgb * 0.55 + texture2D(tGround, vWPos.xz * 0.017).rgb * 0.45;
  float rk = smoothstep(0.2, 0.45, slope);
  diffuseColor.rgb *= mix(gT, rockT, rk) * 1.85;
  float patchy = texture2D(tGround, vWPos.xz * 0.021).r;
  float sn = uSnow * vSnow * (1.0 - smoothstep(0.12, 0.45, slope)) * smoothstep(0.2, 0.55, patchy + uSnow * 0.35);
  diffuseColor.rgb = mix(diffuseColor.rgb, vec3(0.9, 0.93, 0.97) * (0.92 + gT.r * 0.16), clamp(sn * 1.3, 0.0, 1.0));`);
    };
    this.mat = mat;
    const group = new THREE.Group(); group.name = 'terrain';
    this.patches = [
      this._patch(WORLD.min, WORLD.min, WORLD.max, WORLD.max, 3, PIT_BOX),
      this._patch(PIT_BOX.x0, PIT_BOX.z0, PIT_BOX.x1, PIT_BOX.z1, 1, null),
    ];
    for (const p of this.patches) group.add(p.mesh);
    this.mesh = group; this.snow = 0; this.setSeason(0);
    return group;
  }
  _patch(x0, z0, x1, z1, step, hole) {
    const r = this.res; const i0 = Math.round((x0 - WORLD.min) / r), j0 = Math.round((z0 - WORLD.min) / r);
    const ni = Math.floor((Math.round((x1 - WORLD.min) / r) - i0) / step) + 1, nj = Math.floor((Math.round((z1 - WORLD.min) / r) - j0) / step) + 1;
    const N = ni * nj; const pos = new Float32Array(N * 3), col = new Float32Array(N * 3), snow = new Float32Array(N);
    const idx = [];
    for (let b = 0; b < nj - 1; b++) for (let a = 0; a < ni - 1; a++) {
      if (hole) { // пропускаем ячейки, полностью закрытые детальной сеткой
        const cx0 = WORLD.min + (i0 + a * step) * r, cz0 = WORLD.min + (j0 + b * step) * r, cx1 = cx0 + step * r, cz1 = cz0 + step * r;
        if (cx0 >= hole.x0 + 6 && cx1 <= hole.x1 - 6 && cz0 >= hole.z0 + 6 && cz1 <= hole.z1 - 6) continue;
      }
      const k = b * ni + a; idx.push(k, k + ni, k + 1, k + 1, k + ni, k + ni + 1);
    }
    const geo = new THREE.BufferGeometry();
    geo.setAttribute('position', new THREE.BufferAttribute(pos, 3)); geo.setAttribute('color', new THREE.BufferAttribute(col, 3)); geo.setAttribute('aSnow', new THREE.BufferAttribute(snow, 1));
    geo.setIndex(idx);
    const P = { i0, j0, ni, nj, step, geo, pos, col, snow, x0: WORLD.min + i0 * r, z0: WORLD.min + j0 * r, x1: WORLD.min + (i0 + (ni - 1) * step) * r, z1: WORLD.min + (j0 + (nj - 1) * step) * r };
    this._fill(P, 0, 0, ni - 1, nj - 1);
    geo.computeVertexNormals(); geo.computeBoundingSphere();
    P.mesh = new THREE.Mesh(geo, this.mat); P.mesh.receiveShadow = true;
    return P;
  }
  // цвет: в карьере — слои пород по глубине (окисленные рыжие сверху → серые/сизые внизу)
  _fill(P, a0, b0, a1, b1) {
    const c = new THREE.Color(); const n = this.n;
    for (let b = b0; b <= b1; b++) for (let a = a0; a <= a1; a++) {
      const k = b * P.ni + a; const i = P.i0 + a * P.step, j = P.j0 + b * P.step; const q = this.idx(i, j);
      const y = this.h[q]; const x = WORLD.min + i * this.res, z = WORLD.min + j * this.res;
      P.pos[k * 3] = x; P.pos[k * 3 + 1] = y; P.pos[k * 3 + 2] = z;
      const zone = this.zone[q];
      const sl = Math.abs(this.h[this.idx(Math.min(i + 1, n - 1), j)] - y) + Math.abs(this.h[this.idx(i, Math.min(j + 1, n - 1))] - y);
      const nz = fbm(x * 2.3, z * 2.3);
      if (zone === 1 || (zone === 3 && y < -2)) {
        const d = -y + (fbm(x * 0.7, z * 0.7) - 0.5) * 10; // глубина с «волной» пластов
        const strata = Math.sin(d * 0.9 + fbm(x * 0.4, z * 0.4) * 8) * 0.04;
        if (d < 14) c.setRGB(0.74, 0.43, 0.26); else if (d < 30) c.setRGB(0.70, 0.5, 0.33).lerp(new THREE.Color(0.74, 0.43, 0.26), (30 - d) / 16 * 0.5);
        else if (d < 55) c.setRGB(0.6, 0.52, 0.42); else if (d < 78) c.setRGB(0.5, 0.48, 0.46); else c.setRGB(0.42, 0.45, 0.5);
        c.r += strata + (nz - 0.5) * 0.08; c.g += strata * 0.8 + (nz - 0.5) * 0.06; c.b += strata * 0.6 + (nz - 0.5) * 0.05;
        if (sl < 0.6) c.lerp(new THREE.Color(0.66, 0.6, 0.52), 0.35); // пыльные бермы и площадки
      } else if (zone === 4) c.setRGB(0.68 + nz * 0.08, 0.5 + nz * 0.05, 0.36);
      else if (zone === 2) c.setRGB(0.52 + nz * 0.05, 0.49 + nz * 0.05, 0.45);
      else if (zone === 3) c.setRGB(0.55, 0.5, 0.44);
      else if (zone === 5) c.setRGB(0.42, 0.37, 0.3);
      else { c.setRGB(0.55 + nz * 0.12, 0.5 + nz * 0.1, 0.32 + nz * 0.05); if (sl > 2) c.lerp(new THREE.Color(0.6, 0.45, 0.33), 0.5); }
      P.col[k * 3] = c.r; P.col[k * 3 + 1] = c.g; P.col[k * 3 + 2] = c.b;
      P.snow[k] = zone === 0 ? 1 : zone === 1 ? (sl > 3 ? 0.12 : 0.5) : zone === 3 ? 0.25 : zone === 4 ? 0.5 : 0.6;
    }
  }
  setSeason(snow) { this.snow = snow; if (this.uSnow) this.uSnow.value = snow; }
  refresh() {
    if (!this.dirty || !this.patches) return; this.dirty = false;
    const b = this.dirtyBox; this.dirtyBox = null; const r = this.res;
    for (const P of this.patches) {
      if (b[2] < P.x0 || b[0] > P.x1 || b[3] < P.z0 || b[1] > P.z1) continue;
      const cell = r * P.step;
      const a0 = Math.max(0, Math.floor((b[0] - P.x0) / cell) - 1), a1 = Math.min(P.ni - 1, Math.ceil((b[2] - P.x0) / cell) + 1);
      const b0 = Math.max(0, Math.floor((b[1] - P.z0) / cell) - 1), b1 = Math.min(P.nj - 1, Math.ceil((b[3] - P.z0) / cell) + 1);
      this._fill(P, a0, b0, a1, b1);
      P.geo.attributes.position.needsUpdate = true; P.geo.attributes.color.needsUpdate = true; P.geo.attributes.aSnow.needsUpdate = true;
      P.geo.computeVertexNormals();
    }
  }
  serialize() {
    // сохраняем только отличия от исходного рельефа в изменяемых зонах (отвал, полигон)
    const out = []; if (!this._orig) return out;
    for (let k = 0; k < this.h.length; k++) if (Math.abs(this.h[k] - this._orig[k]) > 0.01) out.push(k, +this.h[k].toFixed(2));
    return out;
  }
  snapshotOriginal() { this._orig = this.h.slice(); }
  load(arr) { if (!arr) return; for (let q = 0; q < arr.length; q += 2) this.h[arr[q]] = arr[q + 1]; }
}
