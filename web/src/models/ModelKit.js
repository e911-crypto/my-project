import * as THREE from 'three';
import { mergeGeometries } from 'three/addons/BufferGeometryUtils.js';

// Общие материалы (переиспользуются всеми моделями — экономия draw calls и памяти)
const M = (o) => new THREE.MeshStandardMaterial(o);
export const MAT = {
  yellow: M({ color: 0xe8b210, roughness: 0.55, metalness: 0.25 }),
  yellowDirty: M({ color: 0xc69a2a, roughness: 0.8, metalness: 0.15 }),
  steel: M({ color: 0x3a3d42, roughness: 0.6, metalness: 0.6 }),
  steelLight: M({ color: 0x8b9096, roughness: 0.45, metalness: 0.7 }),
  rubber: M({ color: 0x18191b, roughness: 0.95 }),
  rim: M({ color: 0x6c6f73, roughness: 0.5, metalness: 0.6 }),
  glass: M({ color: 0x1d2d3a, roughness: 0.1, metalness: 0.4, emissive: 0x05090c }),
  white: M({ color: 0xe9ecef, roughness: 0.6 }),
  red: M({ color: 0xb3261e, roughness: 0.55 }),
  orange: M({ color: 0xe86a10, roughness: 0.6 }),
  green: M({ color: 0x4b5d3a, roughness: 0.7 }),
  khaki: M({ color: 0x6b6a45, roughness: 0.8 }),
  blue: M({ color: 0x2e5c9a, roughness: 0.55 }),
  grey: M({ color: 0x9aa0a6, roughness: 0.8 }),
  darkGrey: M({ color: 0x4a4f55, roughness: 0.85 }),
  concrete: M({ color: 0xa7a59f, roughness: 0.95 }),
  wood: M({ color: 0x8a6a45, roughness: 0.9 }),
  rock: M({ color: 0x7d6e5e, roughness: 1, flatShading: true }),
  ore: M({ color: 0x5c4a3f, roughness: 1, flatShading: true }),
  soil: M({ color: 0x8b7a62, roughness: 1, flatShading: true }),
  trash: M({ color: 0x6e6a5e, roughness: 1, flatShading: true }),
  rust: M({ color: 0x7b4a2c, roughness: 0.9, metalness: 0.3 }),
  oilBarrel: M({ color: 0x1f4f8a, roughness: 0.5, metalness: 0.4 }),
  wasteBarrel: M({ color: 0x2b2b2b, roughness: 0.6, metalness: 0.4 }),
  skin: M({ color: 0xd9a27e, roughness: 0.8 }),
  hiviz: M({ color: 0xff7a00, roughness: 0.7 }),
  workwear: M({ color: 0x23395a, roughness: 0.85 }),
  helmetW: M({ color: 0xf2f2f2, roughness: 0.4 }),
  helmetO: M({ color: 0xff8c00, roughness: 0.4 }),
  reflect: M({ color: 0xd8dde0, roughness: 0.3, metalness: 0.8, emissive: 0x222222 }),
  lightOn: new THREE.MeshStandardMaterial({ color: 0xfff6d5, emissive: 0xfff2c0, emissiveIntensity: 0 }),
  tailLight: new THREE.MeshStandardMaterial({ color: 0x7a1010, emissive: 0xff2010, emissiveIntensity: 0 }),
  beacon: new THREE.MeshStandardMaterial({ color: 0xff9a00, emissive: 0xff8800, emissiveIntensity: 0.6 }),
  roof: M({ color: 0x5b6670, roughness: 0.7, metalness: 0.4 }),
  wallBlue: M({ color: 0x3e6e9e, roughness: 0.7, metalness: 0.2 }),
  wallWhite: M({ color: 0xd9dcd6, roughness: 0.75 }),
  wallBeige: M({ color: 0xc8b896, roughness: 0.85 }),
  sandwich: M({ color: 0xb9c2c8, roughness: 0.6, metalness: 0.3 }),
  door: M({ color: 0x55606b, roughness: 0.6, metalness: 0.4 }),
  windowLit: new THREE.MeshStandardMaterial({ color: 0x334455, emissive: 0xffd890, emissiveIntensity: 0, roughness: 0.2 }),
  tank: M({ color: 0xc9ccce, roughness: 0.35, metalness: 0.7 }),
  hazard: null, // заполняется ниже текстурой «зебра»
  logo: null,   // общий материал логотипа (обновляется без пересборки моделей)
};

function makeStripeTex(c1, c2) {
  const cv = document.createElement('canvas'); cv.width = 64; cv.height = 64; const g = cv.getContext('2d');
  g.fillStyle = c1; g.fillRect(0, 0, 64, 64); g.fillStyle = c2;
  for (let i = -64; i < 128; i += 32) { g.beginPath(); g.moveTo(i, 0); g.lineTo(i + 16, 0); g.lineTo(i + 16 - 64, 64); g.lineTo(i - 64, 64); g.fill(); }
  const t = new THREE.CanvasTexture(cv); t.wrapS = t.wrapT = THREE.RepeatWrapping; t.colorSpace = THREE.SRGBColorSpace; return t;
}
MAT.hazard = new THREE.MeshStandardMaterial({ map: makeStripeTex('#f2c200', '#111'), roughness: 0.6 });
MAT.hazardRW = new THREE.MeshStandardMaterial({ map: makeStripeTex('#ffffff', '#c41e1e'), roughness: 0.6 });

// Конструктор моделей: собирает примитивы, затем сливает их по материалам в минимум мешей.
export class Kit {
  constructor() { this.parts = new Map(); }
  _add(mat, geo) { if (!this.parts.has(mat)) this.parts.set(mat, []); this.parts.get(mat).push(geo); return geo; }
  _xf(geo, x, y, z, rx = 0, ry = 0, rz = 0) { if (rx || ry || rz) geo.applyMatrix4(new THREE.Matrix4().makeRotationFromEuler(new THREE.Euler(rx, ry, rz))); geo.translate(x, y, z); return geo; }
  box(mat, w, h, d, x = 0, y = 0, z = 0, rx, ry, rz) { return this._add(mat, this._xf(new THREE.BoxGeometry(w, h, d), x, y, z, rx, ry, rz)); }
  cyl(mat, rt, rb, h, x = 0, y = 0, z = 0, rx, ry, rz, seg = 12) { return this._add(mat, this._xf(new THREE.CylinderGeometry(rt, rb, h, seg), x, y, z, rx, ry, rz)); }
  sph(mat, r, x = 0, y = 0, z = 0, seg = 8) { return this._add(mat, this._xf(new THREE.SphereGeometry(r, seg, Math.max(4, seg * 0.6 | 0)), x, y, z)); }
  cone(mat, r, h, x = 0, y = 0, z = 0, rx, ry, rz, seg = 8) { return this._add(mat, this._xf(new THREE.ConeGeometry(r, h, seg), x, y, z, rx, ry, rz)); }
  geo(mat, g, x = 0, y = 0, z = 0, rx, ry, rz) { return this._add(mat, this._xf(g, x, y, z, rx, ry, rz)); }
  // плоскость с логотипом; ry — поворот, нормаль по +Z до поворота
  logo(w, h, x, y, z, ry = 0) { return this._add(MAT.logo, this._xf(new THREE.PlaneGeometry(w, h), x, y, z, 0, ry, 0)); }
  // пластина с текстом (бортовой номер, табличка)
  build(target, { cast = true, receive = true } = {}) {
    const g = target || new THREE.Group();
    for (const [mat, geos] of this.parts) {
      const norm = geos.map(x => { const y = x.index ? x.toNonIndexed() : x; for (const k of Object.keys(y.attributes)) if (!['position', 'normal', 'uv'].includes(k)) y.deleteAttribute(k); return y; });
      const merged = mergeGeometries(norm, false);
      const m = new THREE.Mesh(merged, mat); m.castShadow = cast && mat !== MAT.logo; m.receiveShadow = receive; g.add(m);
    }
    this.parts.clear();
    return g;
  }
}

// Текстура с текстом (номера, таблички, знаки)
const texCache = new Map();
export function textTexture(text, { w = 256, h = 64, bg = '#ffffff', fg = '#111111', font = 'bold 40px Arial', border = null } = {}) {
  const key = [text, w, h, bg, fg, font, border].join('|'); if (texCache.has(key)) return texCache.get(key);
  const cv = document.createElement('canvas'); cv.width = w; cv.height = h; const g = cv.getContext('2d');
  g.fillStyle = bg; g.fillRect(0, 0, w, h);
  if (border) { g.strokeStyle = border; g.lineWidth = Math.max(4, h * 0.06); g.strokeRect(g.lineWidth / 2, g.lineWidth / 2, w - g.lineWidth, h - g.lineWidth); }
  g.fillStyle = fg; g.font = font; g.textAlign = 'center'; g.textBaseline = 'middle';
  const lines = String(text).split('\n'); const lh = h / (lines.length + 0.3);
  lines.forEach((l, i) => g.fillText(l, w / 2, h / 2 + (i - (lines.length - 1) / 2) * lh));
  const t = new THREE.CanvasTexture(cv); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 4; texCache.set(key, t); return t;
}
export function textPlate(text, w, h, opts = {}) {
  const tex = textTexture(text, opts); const m = new THREE.Mesh(new THREE.PlaneGeometry(w, h), new THREE.MeshStandardMaterial({ map: tex, roughness: 0.6 }));
  return m;
}

// ---- Логотип компании ----
// Один общий материал: при загрузке настоящего логотипа (assets/logo.png или через меню)
// он автоматически появляется на всей технике, зданиях, стендах и спецодежде.
function placeholderLogo() {
  const cv = document.createElement('canvas'); cv.width = 256; cv.height = 128; const g = cv.getContext('2d');
  g.fillStyle = '#ffffff'; g.fillRect(0, 0, 256, 128);
  g.fillStyle = '#1b3f73'; g.beginPath(); g.moveTo(20, 104); g.lineTo(64, 24); g.lineTo(108, 104); g.fill();
  g.fillStyle = '#f4b400'; g.beginPath(); g.moveTo(52, 104); g.lineTo(84, 50); g.lineTo(116, 104); g.fill();
  g.fillStyle = '#1b3f73'; g.font = 'bold 34px Arial'; g.textBaseline = 'middle'; g.fillText('ЛОГО', 128, 64);
  const t = new THREE.CanvasTexture(cv); t.colorSpace = THREE.SRGBColorSpace; return t;
}
MAT.logo = new THREE.MeshStandardMaterial({ map: placeholderLogo(), roughness: 0.5, transparent: true, alphaTest: 0.05, side: THREE.DoubleSide, polygonOffset: true, polygonOffsetFactor: -1 });
// Логотип вписывается в фирменную плашку 2:1 с сохранением пропорций и цветов оригинала.
export function setLogoImage(src) {
  return new Promise((res, rej) => {
    const img = new Image();
    img.onload = () => {
      const W = 1024, H = 512; const cv = document.createElement('canvas'); cv.width = W; cv.height = H; const g = cv.getContext('2d');
      const k = Math.min(W / img.width, H / img.height); const w = img.width * k, h = img.height * k;
      g.clearRect(0, 0, W, H); g.drawImage(img, (W - w) / 2, (H - h) / 2, w, h);
      const t = new THREE.CanvasTexture(cv); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8;
      MAT.logo.map = t; MAT.logo.needsUpdate = true; res(t);
    };
    img.onerror = rej; img.src = src;
  });
}

// Профиль, выдавленный по ширине (детали сложной формы: стрела, рукоять, борта кузова).
// pts — точки контура в плоскости (z, y); depth — толщина по X.
export function profileGeo(pts, depth, bevel = 0.04) {
  const sh = new THREE.Shape(); sh.moveTo(pts[0][0], pts[0][1]); for (let i = 1; i < pts.length; i++) sh.lineTo(pts[i][0], pts[i][1]); sh.closePath();
  const g = new THREE.ExtrudeGeometry(sh, { depth, bevelEnabled: bevel > 0, bevelThickness: bevel, bevelSize: bevel, bevelSegments: 1, curveSegments: 4 });
  g.translate(0, 0, -depth / 2); g.rotateY(-Math.PI / 2); // контур (z,y) → локальные Z,Y; толщина по X
  return g;
}
// Крупногабаритная шина с протектором (LatheGeometry): r — наружный радиус, w — ширина
const tireCache = new Map();
export function tireGeo(r, w) {
  const key = r + '|' + w; if (tireCache.has(key)) return tireCache.get(key);
  const pts = []; const rim = r * 0.58, sh = w * 0.5;
  const prof = [[rim, -sh * 0.85], [r * 0.8, -sh], [r * 0.95, -sh * 0.95], [r, -sh * 0.75], [r, sh * 0.75], [r * 0.95, sh * 0.95], [r * 0.8, sh], [rim, sh * 0.85]];
  for (const [x, y] of prof) pts.push(new THREE.Vector2(x, y));
  const g = new THREE.LatheGeometry(pts, 28); g.rotateZ(Math.PI / 2); // ось колеса — X
  tireCache.set(key, g); return g;
}
// Гидроцилиндр между двумя точками в разных узлах — пересчитывается каждый кадр.
const _a = new THREE.Vector3(), _b = new THREE.Vector3(), _up = new THREE.Vector3(0, 1, 0), _q = new THREE.Quaternion();
export class HydCyl {
  constructor(parent, anchorA, objB, localB, r = 0.16, mat = MAT.steelLight, bodyMat = MAT.yellow) {
    this.parent = parent; this.A = anchorA.clone(); this.objB = objB; this.B = localB.clone();
    this.g = new THREE.Group(); parent.add(this.g);
    const body = new THREE.Mesh(new THREE.CylinderGeometry(r * 1.35, r * 1.35, 1, 10), bodyMat); body.position.y = 0.5; body.castShadow = true;
    const rod = new THREE.Mesh(new THREE.CylinderGeometry(r * 0.75, r * 0.75, 1, 8), mat); rod.castShadow = true;
    this.body = body; this.rod = rod; this.g.add(body, rod); this.r = r;
  }
  update() {
    _b.copy(this.B); this.objB.localToWorld(_b); this.parent.worldToLocal(_b); _a.copy(this.A);
    const d = _b.sub(_a); const L = d.length(); if (L < 1e-3) return;
    this.g.position.copy(_a); _q.setFromUnitVectors(_up, d.normalize()); this.g.quaternion.copy(_q);
    const bl = Math.max(0.5, L * 0.58); this.body.scale.y = bl; this.body.position.y = bl / 2;
    const rl = L - bl * 0.85; this.rod.scale.y = Math.max(0.2, rl); this.rod.position.y = L - rl / 2;
  }
}
