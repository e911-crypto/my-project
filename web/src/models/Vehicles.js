import * as THREE from 'three';
import { Kit, MAT, textTexture, profileGeo, tireGeo, HydCyl } from './ModelKit.js';

// Все модели: вперёд — ось +Z, вверх — +Y. Возвращают { root, parts, dims }.
// parts — подвижные узлы (колёса, кузов, стрела, ковш, отвал…), чтобы анимация
// соответствовала реальной кинематике машины.

function wheel(r, w, mat = MAT.rubber, hub = MAT.rim) {
  const k = new Kit();
  k.geo(mat, tireGeo(r, w).clone());
  // грунтозацепы протектора (шевроны)
  const n = Math.round(r * 14);
  for (let i = 0; i < n; i++) { const a = i / n * Math.PI * 2; for (const sd of [-1, 1]) k.box(MAT.rubber, w * 0.36, r * 0.07, r * 0.16, sd * w * 0.22, Math.cos(a) * r * 0.99, Math.sin(a) * r * 0.99, a, sd * 0.35, 0); }
  // диск, ступица, болты
  k.cyl(hub, r * 0.58, r * 0.58, w * 0.8, 0, 0, 0, 0, 0, Math.PI / 2, 20);
  k.cyl(MAT.steel, r * 0.3, r * 0.3, w * 0.9, 0, 0, 0, 0, 0, Math.PI / 2, 12);
  for (let i = 0; i < 10; i++) { const a = i / 10 * Math.PI * 2; k.cyl(MAT.steelLight, r * 0.03, r * 0.03, w * 0.94, 0, Math.cos(a) * r * 0.42, Math.sin(a) * r * 0.42, 0, 0, Math.PI / 2, 5); }
  return k.build();
}
function plateMesh(text, w, h, bg = '#ffffff', fg = '#000000') {
  const m = new THREE.Mesh(new THREE.PlaneGeometry(w, h), new THREE.MeshBasicMaterial({ map: textTexture(text, { w: 256, h: 96, bg, fg, font: 'bold 64px Arial' }) }));
  return m;
}
function addNumber(root, text, w, h, x, y, z, ry) { const p = plateMesh(text, w, h); p.position.set(x, y, z); p.rotation.y = ry; root.add(p); return p; }
function addLights(k, w, y, zf, zr) {
  k.box(MAT.lightOn, 0.35, 0.2, 0.08, -w / 2 + 0.3, y, zf); k.box(MAT.lightOn, 0.35, 0.2, 0.08, w / 2 - 0.3, y, zf);
  if (zr !== undefined) { k.box(MAT.tailLight, 0.3, 0.18, 0.08, -w / 2 + 0.25, y, zr); k.box(MAT.tailLight, 0.3, 0.18, 0.08, w / 2 - 0.25, y, zr); }
}

// ---------- Карьерный самосвал Komatsu HD785-7 (г/п 91 т, шины 27.00R49) ----------
export function buildHaulTruck(number) {
  const root = new THREE.Group(); const parts = {};
  const k = new Kit(); const Y = MAT.yellow;
  // рама: два лонжерона, поперечины, задний мост с картером дифференциала
  for (const sx of [-1, 1]) k.geo(MAT.steel, profileGeo([[-4.6, 1.1], [3.8, 1.3], [5.0, 1.6], [5.0, 2.3], [3.6, 2.2], [-4.6, 2.0]], 0.45), sx * 0.75, 0, 0);
  k.box(MAT.steel, 2.0, 0.5, 0.6, 0, 1.6, -1.0); k.box(MAT.steel, 2.0, 0.5, 0.6, 0, 1.6, 2.4);
  k.cyl(MAT.steel, 0.55, 0.55, 3.6, 0, 1.35, -2.9, 0, 0, Math.PI / 2, 14); k.sph(MAT.steel, 0.85, 0, 1.35, -2.9, 12);
  k.box(MAT.steel, 3.4, 0.5, 0.7, 0, 1.45, 3.25);
  // подвеска (цилиндры Neo-Con) у передних колёс
  for (const sx of [-1, 1]) { k.cyl(MAT.steelLight, 0.2, 0.2, 1.4, sx * 1.55, 2.2, 3.25, 0, 0, 0, 10); k.cyl(Y, 0.28, 0.28, 0.8, sx * 1.55, 2.9, 3.25, 0, 0, 0, 10); }
  // капот двигателя, радиатор с решёткой
  k.geo(Y, profileGeo([[2.4, 1.9], [5.25, 1.9], [5.35, 3.6], [2.4, 3.75]], 2.5, 0.06), 0, 0, 0);
  k.box(MAT.steel, 2.7, 1.8, 0.2, 0, 2.75, 5.38);
  for (let i = 0; i < 9; i++) k.box(MAT.steelLight, 2.5, 0.06, 0.08, 0, 1.95 + i * 0.2, 5.5);
  k.box(Y, 3.0, 0.25, 0.4, 0, 1.7, 5.45); // бампер
  // верхняя площадка (палуба) во всю ширину с поручнями
  k.box(Y, 6.6, 0.22, 2.9, 0, 3.85, 3.95);
  k.box(MAT.steel, 6.6, 0.08, 2.9, 0, 3.98, 3.95);
  for (const x of [-3.25, 3.25]) { for (const z of [2.6, 3.9, 5.3]) k.box(MAT.steelLight, 0.06, 1.0, 0.06, x, 4.5, z); k.box(MAT.steelLight, 0.06, 0.06, 2.8, x, 5.0, 3.95); }
  k.box(MAT.steelLight, 6.5, 0.06, 0.06, 0, 5.0, 5.35); k.box(MAT.steelLight, 2.4, 0.06, 0.06, 1.9, 4.55, 5.35);
  // крылья передних колёс
  for (const sx of [-1, 1]) k.geo(Y, profileGeo([[1.9, 3.7], [4.6, 3.7], [4.7, 3.2], [2.0, 2.9]], 1.6), sx * 2.55, 0, 0);
  // диагональная лестница перед левым колесом
  k.geo(MAT.steel, profileGeo([[5.3, 0.6], [5.5, 0.6], [4.5, 3.85], [4.3, 3.85]], 0.08), -1.75, 0, 0);
  k.geo(MAT.steel, profileGeo([[5.3, 0.6], [5.5, 0.6], [4.5, 3.85], [4.3, 3.85]], 0.08), -0.85, 0, 0);
  for (let i = 0; i < 8; i++) k.box(MAT.steelLight, 0.9, 0.05, 0.25, -1.3, 0.8 + i * 0.4, 5.35 - i * 0.12);
  // кабина оператора (левая сторона палубы)
  k.geo(Y, profileGeo([[2.65, 3.95], [4.75, 3.95], [4.85, 5.95], [2.65, 6.0]], 2.0, 0.05), 2.1, 0, 0);
  k.box(MAT.glass, 2.04, 1.15, 1.9, 2.1, 5.25, 3.75); k.box(MAT.glass, 1.8, 1.15, 0.08, 2.1, 5.25, 4.8, -0.05, 0, 0);
  k.box(Y, 2.1, 0.15, 2.3, 2.1, 6.05, 3.72);
  // воздушные фильтры на палубе, глушитель, бак
  k.cyl(MAT.yellow, 0.35, 0.35, 1.1, -2.4, 4.55, 4.7, Math.PI / 2, 0, 0, 12); k.cyl(MAT.yellow, 0.35, 0.35, 1.1, -1.5, 4.55, 4.7, Math.PI / 2, 0, 0, 12);
  k.cyl(MAT.steel, 0.14, 0.14, 1.3, -0.3, 4.6, 2.9, 0, 0, 0, 8);
  k.geo(Y, profileGeo([[-0.6, 1.5], [1.6, 1.5], [1.6, 2.9], [-0.6, 2.9]], 1.0, 0.08), 1.75, 0, 0); // топливный бак
  k.geo(Y, profileGeo([[-0.4, 1.5], [1.6, 1.5], [1.6, 2.8], [-0.4, 2.8]], 1.0, 0.08), -1.75, 0, 0); // гидробак
  // зеркала, фары, маяк
  k.box(MAT.steel, 0.05, 0.05, 0.9, 3.4, 4.8, 4.9); k.box(MAT.glass, 0.4, 0.55, 0.05, 3.6, 4.8, 5.35);
  k.box(MAT.steel, 0.05, 0.05, 0.9, -3.4, 4.8, 4.9); k.box(MAT.glass, 0.4, 0.55, 0.05, -3.6, 4.8, 5.35);
  for (const x of [-2.6, -1.9, 1.9, 2.6]) k.box(MAT.lightOn, 0.45, 0.32, 0.12, x, 3.55, 5.32);
  k.box(MAT.tailLight, 0.3, 0.25, 0.1, -1.0, 2.0, -4.62); k.box(MAT.tailLight, 0.3, 0.25, 0.1, 1.0, 2.0, -4.62);
  k.box(MAT.beacon, 0.25, 0.25, 0.25, 2.1, 6.25, 3.3);
  k.build(root);
  // колёса: передние одинарные, задние сдвоенные (27.00R49 Ø2.7 м)
  const R = 1.35; parts.wheels = []; parts.steer = [];
  for (const sx of [-1, 1]) {
    const pivot = new THREE.Group(); pivot.position.set(sx * 2.45, R, 3.25); root.add(pivot);
    const w = wheel(R, 0.95); pivot.add(w); parts.wheels.push(w); parts.steer.push(pivot);
    for (const dx of [1.75, 2.8]) { const w2 = wheel(R, 0.95); w2.position.set(sx * dx, R, -2.9); root.add(w2); parts.wheels.push(w2); }
  }
  // кузов: шарнир у задней оси; V-образный пол, борта с рёбрами, козырёк над кабиной
  const bodyPivot = new THREE.Group(); bodyPivot.position.set(0, 2.3, -4.0); root.add(bodyPivot);
  const kb = new Kit();
  const L = 8.6, W = 6.4, H = 2.5;
  const sideProf = [[-0.6, 0.85], [0.6, 0.15], [L - 0.6, 0.15], [L - 0.2, 0.5], [L - 0.2, H + 0.6], [-0.6, H]];
  for (const sx of [-1, 1]) kb.geo(Y, profileGeo(sideProf, 0.18, 0.03), sx * W / 2, 0, 0);
  kb.geo(Y, profileGeo([[-0.6, 0.85], [0.6, 0.15], [0.6, 0.0], [-0.7, 0.7]], W), 0, 0, 0); // хвостовой скат
  kb.box(Y, W, 0.18, L - 1.2, 0, 0.12, L / 2); // пол
  kb.box(Y, W, H + 0.5, 0.25, 0, 0.15 + (H + 0.5) / 2, L - 0.25); // передний борт
  kb.geo(Y, profileGeo([[L - 0.3, H + 0.4], [L + 2.9, H + 0.65], [L + 2.9, H + 0.95], [L - 0.3, H + 0.75]], W + 0.3), 0, 0, 0); // козырёк
  for (let i = 0; i < 5; i++) for (const sx of [-1, 1]) kb.box(MAT.yellowDirty, 0.22, H - 0.2, 0.28, sx * (W / 2 + 0.17), 0.3 + (H - 0.2) / 2, 0.9 + i * 1.75);
  for (const sx of [-1, 1]) kb.box(MAT.yellowDirty, 0.24, 0.3, L, sx * (W / 2 + 0.15), H + 0.15, L / 2 - 0.3);
  kb.box(MAT.steel, 1.4, 0.45, L - 1.0, 0, -0.15, L / 2);
  kb.logo(2.4, 1.2, W / 2 + 0.29, 1.45, L / 2 - 0.2, Math.PI / 2);
  kb.logo(2.4, 1.2, -W / 2 - 0.29, 1.45, L / 2 - 0.2, -Math.PI / 2);
  kb.build(bodyPivot);
  bodyPivot.rotation.order = 'YXZ';
  parts.body = bodyPivot;
  // груз в кузове (масштабируется по объёму)
  const lg = new THREE.DodecahedronGeometry(1, 2); { const p = lg.attributes.position; for (let i = 0; i < p.count; i++) { const n = Math.sin(i * 12.9898) * 43758.5453; const f = 0.85 + (n - Math.floor(n)) * 0.3; p.setXYZ(i, p.getX(i) * f, p.getY(i) * f, p.getZ(i) * f); } lg.computeVertexNormals(); }
  const load = new THREE.Mesh(lg, MAT.rock);
  load.scale.set(2.9, 0.01, 3.9); load.position.set(0, 0.6, L / 2); load.castShadow = true; load.visible = false;
  bodyPivot.add(load); parts.load = load;
  // гидроцилиндры подъёма кузова (работают по кинематике)
  parts.cyls = [new HydCyl(root, new THREE.Vector3(-1.0, 1.5, 0.4), bodyPivot, new THREE.Vector3(-1.0, -0.2, 3.6), 0.17), new HydCyl(root, new THREE.Vector3(1.0, 1.5, 0.4), bodyPivot, new THREE.Vector3(1.0, -0.2, 3.6), 0.17)];
  // бортовые номера
  addNumber(root, number, 1.3, 0.5, 0, 3.45, 5.46, 0);
  addNumber(bodyPivot, number, 2.2, 0.85, 0, 1.3, -0.72, Math.PI);
  for (const sx of [-1, 1]) addNumber(root, number, 1.0, 0.4, sx * 3.31, 3.4, 3.9, sx * Math.PI / 2);
  return { root, parts, dims: { len: 10.3, wid: 6.9, wheelbase: 6.15, R } };
}

// ---------- Гидравлический экскаватор Komatsu PC1250SP-7 (обратная лопата, ковш 6,7 м³) ----------
export function buildExcavator(number) {
  const root = new THREE.Group(); const parts = {}; const Y = MAT.yellow;
  const k = new Kit();
  // гусеничный ход: рамы, ведущие звёздочки, катки, траки
  for (const sx of [-1, 1]) {
    k.geo(MAT.steel, profileGeo([[-3.0, 0.35], [3.0, 0.35], [3.35, 0.9], [3.0, 1.35], [-3.0, 1.35], [-3.35, 0.9]], 0.9, 0.05), sx * 2.15, 0, 0);
    k.cyl(MAT.steel, 0.62, 0.62, 0.95, sx * 2.15, 0.85, 2.85, 0, 0, Math.PI / 2, 14);
    k.cyl(MAT.steelLight, 0.66, 0.66, 0.7, sx * 2.15, 0.85, -2.85, 0, 0, Math.PI / 2, 12);
    for (let i = 0; i < 7; i++) k.cyl(MAT.steelLight, 0.28, 0.28, 0.95, sx * 2.15, 0.42, -2.1 + i * 0.7, 0, 0, Math.PI / 2, 10);
    const N = 46; for (let i = 0; i < N; i++) { // траки по замкнутому контуру
      const t = i / N; let z, y, a;
      if (t < 0.4) { z = -2.85 + t / 0.4 * 5.7; y = 0.12; a = 0; } else if (t < 0.5) { const q = (t - 0.4) / 0.1 * Math.PI; z = 2.85 + Math.sin(q) * 0.75; y = 0.85 - Math.cos(q) * 0.75; a = q; }
      else if (t < 0.9) { z = 2.85 - (t - 0.5) / 0.4 * 5.7; y = 1.6; a = Math.PI; } else { const q = (t - 0.9) / 0.1 * Math.PI; z = -2.85 - Math.sin(q) * 0.75; y = 0.85 + Math.cos(q) * 0.75; a = Math.PI + q; }
      k.box(MAT.darkGrey, 1.1, 0.16, 0.34, sx * 2.15, y, z, -a, 0, 0);
    }
  }
  k.box(MAT.steel, 3.4, 0.9, 2.6, 0, 1.2, 0); k.cyl(MAT.steel, 1.5, 1.6, 0.5, 0, 1.85, 0, 0, 0, 0, 24);
  k.build(root);
  // поворотная платформа
  const upper = new THREE.Group(); upper.position.y = 2.1; root.add(upper); parts.upper = upper;
  const ku = new Kit();
  ku.box(MAT.steel, 3.2, 0.5, 6.4, 0, 0.25, -0.8);
  ku.geo(Y, profileGeo([[-4.1, 0.4], [1.0, 0.4], [1.0, 2.5], [-3.6, 2.5], [-4.1, 2.0]], 2.4, 0.06), 1.5, 0, 0);   // моторный отсек справа
  ku.geo(Y, profileGeo([[-4.1, 0.4], [-1.6, 0.4], [-1.6, 2.3], [-3.6, 2.3], [-4.1, 1.9]], 2.4, 0.06), -1.5, 0, 0); // насосный отсек слева
  // противовес — скруглённый
  const cw = new THREE.CylinderGeometry(2.95, 2.95, 1.7, 24, 1, false, Math.PI / 2, Math.PI); ku.geo(Y, cw, 0, 1.2, -3.9);
  ku.box(Y, 5.9, 1.7, 0.6, 0, 1.2, -3.85);
  for (let i = 0; i < 7; i++) ku.box(MAT.steel, 0.06, 1.3, 0.12, 2.71, 1.4, -2.9 + i * 0.5); // жалюзи
  ku.cyl(MAT.steel, 0.15, 0.15, 1.1, 1.2, 3.0, -2.3, 0, 0, 0, 8); ku.cyl(MAT.steel, 0.15, 0.15, 1.1, 1.7, 3.0, -2.3, 0, 0, 0, 8);
  for (const x of [-2.75, 2.75]) ku.box(MAT.steelLight, 0.05, 0.9, 4.8, x, 3.0, -1.6);
  // кабина оператора слева спереди (на опоре)
  ku.box(MAT.steel, 1.9, 0.6, 2.2, -1.9, 0.7, 2.0);
  ku.geo(Y, profileGeo([[0.9, 1.0], [3.1, 1.0], [3.05, 3.15], [0.9, 3.2]], 1.9, 0.05), -1.9, 0, 0);
  ku.box(MAT.glass, 1.94, 1.25, 1.8, -1.9, 2.4, 2.0); ku.box(MAT.glass, 1.6, 1.5, 0.08, -1.9, 2.15, 3.08, -0.05, 0, 0);
  ku.box(MAT.steelLight, 2.0, 0.1, 2.3, -1.9, 3.3, 2.0);
  ku.logo(2.2, 1.1, 2.72, 1.5, -1.2, Math.PI / 2); ku.logo(2.2, 1.1, -2.72, 1.5, -1.8, -Math.PI / 2);
  ku.box(MAT.lightOn, 0.3, 0.25, 0.1, -1.4, 3.4, 3.1); ku.box(MAT.lightOn, 0.3, 0.25, 0.1, 0.9, 2.6, 1.1);
  ku.box(MAT.beacon, 0.25, 0.25, 0.25, -1.9, 3.5, 1.4);
  ku.build(upper);
  addNumber(upper, number, 1.6, 0.6, 0, 1.4, -4.62, Math.PI);
  // стрела (изогнутая балка коробчатого сечения), рукоять, ковш
  const boom = new THREE.Group(); boom.position.set(0.3, 1.5, 0.9); upper.add(boom); parts.boom = boom;
  const kb = new Kit();
  kb.geo(Y, profileGeo([[-0.3, -0.5], [0.4, -0.7], [3.6, 2.0], [7.2, 1.6], [7.6, 1.1], [7.8, 1.7], [7.2, 2.5], [3.5, 3.1], [0.2, 0.6], [-0.4, 0.4]], 1.2, 0.06), 0, 0, 0);
  kb.cyl(MAT.steel, 0.35, 0.35, 1.5, 0, 0, 0, 0, 0, Math.PI / 2, 10);
  kb.build(boom);
  const stick = new THREE.Group(); stick.position.set(0, 1.85, 7.55); boom.add(stick); parts.stick = stick;
  const ks = new Kit();
  ks.geo(Y, profileGeo([[-0.9, 0.9], [0.0, 1.0], [0.45, -0.3], [0.35, -3.4], [0.0, -3.55], [-0.35, -3.3], [-0.5, -0.4], [-1.0, 0.4]], 0.95, 0.05), 0, 0, 0);
  ks.cyl(MAT.steel, 0.3, 0.3, 1.2, 0, 0, 0, 0, 0, Math.PI / 2, 10);
  ks.build(stick);
  const bucket = new THREE.Group(); bucket.position.set(0, -3.45, 0); stick.add(bucket); parts.bucket = bucket;
  const kk = new Kit(); const BW = 2.6;
  // профиль ковша обратной лопаты: спинка-днище-зубья
  const prof = [[0.0, 0.25], [0.5, 0.4], [1.3, 0.2], [1.95, -0.45], [2.1, -1.2], [1.8, -1.85], [1.0, -2.1], [0.6, -2.05], [0.85, -1.85], [1.55, -1.65], [1.75, -1.15], [1.6, -0.5], [1.1, -0.05], [0.3, 0.05]];
  for (const sx of [-1, 1]) kk.geo(MAT.yellowDirty, profileGeo([[0, 0.3], [1.3, 0.25], [2.05, -0.5], [2.15, -1.25], [1.8, -1.95], [0.6, -2.1], [0.0, -0.8]], 0.12), sx * BW / 2, 0, 0);
  kk.geo(MAT.yellowDirty, profileGeo(prof, BW, 0.02), 0, 0, 0);
  for (let i = 0; i < 5; i++) { kk.box(MAT.steel, 0.22, 0.16, 0.55, -1.0 + i * 0.5, -2.05, 0.35, 0.25, 0, 0); kk.cone(MAT.steel, 0.11, 0.35, -1.0 + i * 0.5, -2.12, 0.0, -Math.PI / 2 - 0.25, 0, 0, 4); }
  kk.box(MAT.steelLight, BW + 0.1, 0.12, 0.25, 0, -2.0, 0.65);
  kk.build(bucket);
  bucket.rotation.order = 'XYZ';
  const bload = new THREE.Mesh(new THREE.DodecahedronGeometry(0.85, 1), MAT.rock); bload.scale.set(1.35, 0.75, 0.95); bload.position.set(0, -1.2, 1.05); bload.visible = false; bucket.add(bload); parts.bucketLoad = bload;
  // гидроцилиндры: подъёма стрелы (2), рукояти, ковша
  parts.cyls = [
    new HydCyl(upper, new THREE.Vector3(-0.45, 0.7, 2.4), boom, new THREE.Vector3(-0.45, 1.75, 3.6), 0.2),
    new HydCyl(upper, new THREE.Vector3(1.05, 0.7, 2.4), boom, new THREE.Vector3(1.05, 1.75, 3.6), 0.2),
    new HydCyl(boom, new THREE.Vector3(0, 3.1, 3.8), stick, new THREE.Vector3(0, 0.75, -0.85), 0.19),
    new HydCyl(stick, new THREE.Vector3(0, 0.55, -0.6), bucket, new THREE.Vector3(0, 0.35, 0.7), 0.15),
  ];
  return { root, parts, dims: { len: 7.5, wid: 5.3 } };
}

// ---------- Бульдозер Shantui SD32 ----------
export function buildDozer(number) {
  const root = new THREE.Group(); const parts = {};
  const k = new Kit();
  for (const sx of [-1, 1]) {
    k.box(MAT.steel, 0.65, 1.1, 3.8, sx * 1.15, 0.6, 0);
    k.cyl(MAT.steel, 0.5, 0.5, 0.65, sx * 1.15, 0.6, 1.8, 0, 0, Math.PI / 2, 10);
    k.cyl(MAT.steel, 0.55, 0.55, 0.65, sx * 1.15, 0.8, -1.8, 0, 0, Math.PI / 2, 10);
    for (let i = 0; i < 14; i++) k.box(MAT.darkGrey, 0.68, 0.1, 0.22, sx * 1.15, 1.17, -1.7 + i * 0.26);
  }
  k.box(MAT.yellow, 1.7, 1.1, 2.4, 0, 1.6, 0.9); // моторный отсек
  k.box(MAT.steel, 1.4, 0.9, 0.1, 0, 1.6, 2.12);
  k.box(MAT.yellow, 2.4, 0.9, 2.0, 0, 1.4, -1.0);
  k.box(MAT.yellow, 1.7, 1.6, 1.6, 0, 2.6, -0.9); // кабина
  k.box(MAT.glass, 1.72, 0.9, 1.4, 0, 2.85, -0.9);
  k.box(MAT.steelLight, 1.9, 0.12, 1.9, 0, 3.45, -0.9); // ROPS
  k.cyl(MAT.steel, 0.08, 0.08, 1.2, 0.5, 2.6, 1.6);
  k.box(MAT.beacon, 0.2, 0.2, 0.2, 0.6, 3.6, -0.9);
  addLights(k, 1.6, 2.2, 2.15);
  k.logo(1.2, 0.6, 0.86, 2.0, -0.9, Math.PI / 2); k.logo(1.2, 0.6, -0.86, 2.0, -0.9, -Math.PI / 2);
  k.build(root);
  // отвал на толкающих брусьях (шарнир у тележек)
  const bladeArm = new THREE.Group(); bladeArm.position.set(0, 0.9, 0.6); root.add(bladeArm); parts.blade = bladeArm;
  const kb = new Kit();
  kb.box(MAT.yellow, 0.25, 0.3, 2.5, -1.15, 0, 1.3); kb.box(MAT.yellow, 0.25, 0.3, 2.5, 1.15, 0, 1.3);
  kb.box(MAT.yellow, 4.2, 1.7, 0.35, 0, 0.35, 2.8, -0.15, 0, 0);
  kb.box(MAT.steel, 4.2, 0.15, 0.3, 0, -0.5, 2.95);
  kb.build(bladeArm);
  const bladeLoad = new THREE.Mesh(new THREE.DodecahedronGeometry(1, 0), MAT.soil); bladeLoad.scale.set(1.9, 0.5, 0.7); bladeLoad.position.set(0, -0.2, 3.5); bladeLoad.visible = false; bladeArm.add(bladeLoad); parts.bladeLoad = bladeLoad;
  // рыхлитель
  const ripper = new THREE.Group(); ripper.position.set(0, 1.2, -2.2); root.add(ripper); parts.ripper = ripper;
  const kr = new Kit(); kr.box(MAT.yellow, 1.6, 0.35, 0.8, 0, 0, -0.4); kr.box(MAT.steel, 0.25, 1.4, 0.3, 0, -0.7, -0.75, 0.2, 0, 0); kr.build(ripper);
  addNumber(root, number, 1.0, 0.38, 0, 1.6, -2.01, Math.PI);
  return { root, parts, dims: { len: 6.5, wid: 4.2 } };
}

// ---------- Автогрейдер ----------
export function buildGrader(number) {
  const root = new THREE.Group(); const parts = {};
  const k = new Kit();
  k.box(MAT.yellow, 0.7, 0.7, 6.0, 0, 1.9, 2.3, -0.06, 0, 0); // хребтовая балка
  k.box(MAT.yellow, 2.2, 1.4, 2.8, 0, 1.6, -2.6);           // моторный отсек
  k.box(MAT.yellow, 1.9, 0.5, 1.6, 0, 1.4, -0.6);
  k.box(MAT.yellow, 1.7, 1.8, 1.6, 0, 2.8, -0.6);           // кабина
  k.box(MAT.glass, 1.72, 1.1, 1.62, 0, 3.0, -0.6);
  k.box(MAT.steel, 2.4, 0.3, 0.4, 0, 1.2, 5.1);             // передний мост
  k.box(MAT.yellow, 0.4, 0.6, 0.8, 0, 2.2, 5.0);
  k.box(MAT.beacon, 0.2, 0.2, 0.2, 0, 3.8, -0.6);
  addLights(k, 1.2, 2.3, 5.4, -4.05);
  k.logo(1.0, 0.5, 0.88, 2.8, -0.6, Math.PI / 2); k.logo(1.0, 0.5, -0.88, 2.8, -0.6, -Math.PI / 2);
  k.build(root);
  parts.wheels = []; parts.steer = [];
  const R = 0.75;
  for (const sx of [-1, 1]) {
    const piv = new THREE.Group(); piv.position.set(sx * 1.2, R, 5.1); root.add(piv); const w = wheel(R, 0.5); piv.add(w); parts.wheels.push(w); parts.steer.push(piv);
    for (const z of [-1.9, -3.4]) { const w2 = wheel(R, 0.5); w2.position.set(sx * 1.15, R, z); root.add(w2); parts.wheels.push(w2); }
  }
  // отвал под рамой (поворотный круг)
  const ring = new THREE.Group(); ring.position.set(0, 0.5, 1.6); root.add(ring); parts.blade = ring;
  const kb = new Kit(); kb.box(MAT.steel, 4.0, 0.7, 0.2, 0, 0, 0); kb.box(MAT.steelLight, 4.0, 0.1, 0.25, 0, -0.35, 0.05); kb.cyl(MAT.steel, 0.8, 0.8, 0.15, 0, 0.6, 0, 0, 0, 0, 16); kb.build(ring);
  ring.rotation.y = 0.5;
  const windrow = new THREE.Mesh(new THREE.DodecahedronGeometry(1, 0), MAT.soil); windrow.scale.set(1.6, 0.25, 0.4); windrow.position.set(0, -0.2, 0.4); windrow.visible = false; ring.add(windrow); parts.bladeLoad = windrow;
  addNumber(root, number, 0.9, 0.34, 0, 1.6, -4.05, Math.PI);
  return { root, parts, dims: { len: 9.5, wid: 2.6, wheelbase: 7.0, R } };
}

// ---------- Фронтальный погрузчик ----------
export function buildLoader(number) {
  const root = new THREE.Group(); const parts = {};
  const k = new Kit();
  k.box(MAT.yellow, 2.0, 1.3, 3.2, 0, 1.5, -1.4);
  k.box(MAT.yellow, 2.3, 0.9, 1.0, 0, 1.3, -3.1); // противовес
  k.box(MAT.yellow, 1.5, 1.7, 1.5, 0, 2.95, 0.2);
  k.box(MAT.glass, 1.52, 1.0, 1.52, 0, 3.15, 0.2);
  k.box(MAT.yellow, 1.6, 0.9, 2.0, 0, 1.3, 1.3);
  k.box(MAT.beacon, 0.2, 0.2, 0.2, 0, 3.9, 0.2);
  addLights(k, 1.4, 3.6, 1.0, -3.62);
  k.logo(1.0, 0.5, 1.01, 1.6, -1.4, Math.PI / 2); k.logo(1.0, 0.5, -1.01, 1.6, -1.4, -Math.PI / 2);
  k.build(root);
  parts.wheels = []; parts.steer = []; const R = 0.85;
  for (const sx of [-1, 1]) for (const z of [1.5, -1.6]) { const w = wheel(R, 0.6); w.position.set(sx * 1.15, R, z); root.add(w); parts.wheels.push(w); }
  const arm = new THREE.Group(); arm.position.set(0, 1.8, 1.6); root.add(arm); parts.arm = arm;
  const ka = new Kit(); ka.box(MAT.yellow, 0.25, 0.4, 2.6, -0.8, 0, 1.2); ka.box(MAT.yellow, 0.25, 0.4, 2.6, 0.8, 0, 1.2); ka.box(MAT.yellow, 1.8, 0.3, 0.3, 0, 0, 1.6); ka.build(arm);
  const bucket = new THREE.Group(); bucket.position.set(0, -0.2, 2.6); arm.add(bucket); parts.bucket = bucket;
  const kk = new Kit(); kk.box(MAT.yellowDirty, 2.7, 0.12, 1.2, 0, -0.45, 0.6); kk.box(MAT.yellowDirty, 2.7, 1.1, 0.12, 0, 0.1, 0); kk.box(MAT.yellowDirty, 0.1, 1.0, 1.2, -1.35, 0, 0.6); kk.box(MAT.yellowDirty, 0.1, 1.0, 1.2, 1.35, 0, 0.6); kk.build(bucket);
  const bl = new THREE.Mesh(new THREE.DodecahedronGeometry(0.7, 0), MAT.trash); bl.scale.set(1.6, 0.6, 0.8); bl.position.set(0, -0.1, 0.6); bl.visible = false; bucket.add(bl); parts.bucketLoad = bl;
  addNumber(root, number, 0.9, 0.34, 0, 1.4, -3.62, Math.PI);
  return { root, parts, dims: { len: 8, wid: 2.8, wheelbase: 3.1, R } };
}

// ---------- Колёсные автомобили общего назначения ----------
// type: 'ural_prm' | 'uaz' | 'fuel' | 'kamaz_scrap' | 'semi' | 'crane' | 'bus'
export function buildRoadTruck(type, number) {
  const root = new THREE.Group(); const parts = {};
  const k = new Kit();
  const cfg = {
    uaz: { len: 5.2, wid: 2.0, R: 0.4, cab: MAT.white, axles: [1.55, -1.3] },
    ural_prm: { len: 7.6, wid: 2.5, R: 0.6, cab: MAT.khaki, axles: [2.6, -1.0, -2.4] },
    fuel: { len: 8.6, wid: 2.5, R: 0.55, cab: MAT.orange, axles: [2.9, -1.4, -2.7] },
    kamaz_scrap: { len: 9.0, wid: 2.5, R: 0.55, cab: MAT.orange, axles: [3.0, -1.4, -2.7] },
    semi: { len: 16.5, wid: 2.55, R: 0.52, cab: MAT.blue, axles: [6.4, 3.0, 1.7, -5.0, -6.3, -7.6] },
    crane: { len: 11.5, wid: 2.5, R: 0.6, cab: MAT.yellow, axles: [3.9, -1.2, -2.6] },
    bus: { len: 8.5, wid: 2.5, R: 0.55, cab: MAT.orange, axles: [2.6, -1.6, -2.9] },
  }[type];
  const { len, wid, R } = cfg; const front = len / 2;
  if (type === 'uaz') {
    k.box(MAT.white, 1.9, 0.75, 1.5, 0, 0.95, 1.85);       // капот
    k.box(MAT.white, 1.95, 1.2, 1.6, 0, 1.35, 0.4);        // кабина
    k.box(MAT.glass, 1.97, 0.55, 1.5, 0, 1.65, 0.45);
    k.box(MAT.glass, 1.7, 0.55, 0.06, 0, 1.65, 1.21, -0.25, 0, 0);
    k.box(MAT.white, 1.95, 0.6, 2.2, 0, 0.95, -1.5);       // бортовая платформа
    k.box(MAT.green, 1.9, 0.9, 2.1, 0, 1.7, -1.5);         // тент
    k.box(MAT.steel, 2.0, 0.25, 0.2, 0, 0.6, 2.62);
    k.box(MAT.steel, 1.9, 0.3, 4.8, 0, 0.55, 0);
    k.box(MAT.beacon, 0.3, 0.12, 0.2, 0, 2.0, 0.4);
    k.logo(0.9, 0.45, 0.99, 1.2, 0.4, Math.PI / 2); k.logo(0.9, 0.45, -0.99, 1.2, 0.4, -Math.PI / 2);
    addLights(k, 1.7, 1.05, 2.62, -2.61);
  } else {
    // кабина бескапотная (КАМАЗ) или капотная (Урал)
    const hood = type === 'ural_prm';
    const cabZ = hood ? front - 2.3 : front - 1.1;
    k.box(MAT.steel, 1.0, 0.45, len - 0.6, 0, 1.05, -0.1);    // рама
    if (hood) { k.box(cfg.cab, 1.9, 1.0, 1.6, 0, 1.75, front - 0.85); k.box(MAT.steel, 1.4, 0.8, 0.08, 0, 1.7, front - 0.03); }
    k.box(cfg.cab, 2.4, 1.9, 1.9, 0, 2.3, cabZ);
    k.box(MAT.glass, 2.2, 0.8, 0.06, 0, 2.75, cabZ + 0.96);
    k.box(MAT.glass, 2.42, 0.6, 1.0, 0, 2.7, cabZ + 0.3);
    k.box(MAT.steel, 2.45, 0.35, 0.25, 0, 1.15, front - 0.05);
    k.box(MAT.beacon, 0.35, 0.15, 0.2, 0, 3.32, cabZ);
    k.logo(1.0, 0.5, 1.21, 2.2, cabZ, Math.PI / 2); k.logo(1.0, 0.5, -1.21, 2.2, cabZ, -Math.PI / 2);
    addLights(k, 2.2, 1.35, front);
    const bodyStart = cabZ - 1.0;
    if (type === 'ural_prm') {
      // фургон мастерской + кран-манипулятор
      const bl = 4.4; const bz = bodyStart - bl / 2;
      k.box(MAT.khaki, 2.5, 2.3, bl, 0, 2.5, bz);
      k.box(MAT.door, 0.04, 1.6, 1.2, 1.26, 2.4, bz + 0.5);
      k.box(MAT.white, 0.04, 0.35, 3.6, -1.27, 3.3, bz);
      k.box(MAT.lightOn, 0.3, 0.2, 0.1, 1.0, 3.7, bz - bl / 2); k.box(MAT.lightOn, 0.3, 0.2, 0.1, -1.0, 3.7, bz - bl / 2);
      k.logo(1.4, 0.7, 1.27, 2.7, bz - 1.2, Math.PI / 2); k.logo(1.4, 0.7, -1.27, 2.7, bz - 1.2, -Math.PI / 2);
      const crane = new THREE.Group(); crane.position.set(0.7, 3.7, bz - bl / 2 + 0.4); root.add(crane); parts.crane = crane;
      const kc = new Kit(); kc.cyl(MAT.orange, 0.2, 0.25, 0.6, 0, 0, 0); kc.box(MAT.orange, 0.25, 0.25, 2.8, 0, 0.3, 1.3); kc.build(crane); crane.rotation.y = Math.PI;
      const tp = plateMesh('ПРМ', 1.2, 0.4, '#ffffff', '#1b3f73'); tp.position.set(-1.28, 3.3, bz + 0.6); tp.rotation.y = -Math.PI / 2; root.add(tp);
    } else if (type === 'fuel') {
      const tl = len - 3.4; const tz = bodyStart - tl / 2;
      const tank = new THREE.CylinderGeometry(1.15, 1.15, tl, 16); tank.scale(1, 1, 0.85);
      k.geo(MAT.tank, tank, 0, 2.35, tz, Math.PI / 2, 0, 0);
      k.box(MAT.red, 2.32, 0.18, tl * 0.9, 0, 2.3, tz);
      k.box(MAT.steel, 1.0, 0.6, 0.7, 0, 1.3, tz - tl / 2 - 0.1);
      const tp = plateMesh('ОГНЕОПАСНО', 2.0, 0.35, '#ffffff', '#c00'); tp.position.set(-1.0, 2.35, tz); tp.rotation.y = -Math.PI / 2; root.add(tp);
      const tp2 = tp.clone(); tp2.position.x = 1.0; tp2.rotation.y = Math.PI / 2; root.add(tp2);
    } else if (type === 'kamaz_scrap') {
      // кран-манипулятор за кабиной + кузов-ломовоз
      const bl = len - 3.6; const bz = bodyStart - 0.9 - bl / 2;
      k.box(MAT.rust, 2.45, 0.15, bl, 0, 1.45, bz);
      k.box(MAT.rust, 0.12, 1.7, bl, -1.2, 2.3, bz); k.box(MAT.rust, 0.12, 1.7, bl, 1.2, 2.3, bz);
      k.box(MAT.rust, 2.45, 1.7, 0.12, 0, 2.3, bz - bl / 2);
      for (let i = 0; i < 5; i++) { k.box(MAT.steel, 0.16, 1.75, 0.16, -1.25, 2.3, bz - bl / 2 + 0.4 + i * bl / 4.5); k.box(MAT.steel, 0.16, 1.75, 0.16, 1.25, 2.3, bz - bl / 2 + 0.4 + i * bl / 4.5); }
      const crane = new THREE.Group(); crane.position.set(0, 1.6, bodyStart - 0.45); root.add(crane); parts.crane = crane;
      const kc = new Kit(); kc.cyl(MAT.blue, 0.35, 0.4, 1.4, 0, 0.7, 0); kc.build(crane);
      const boom1 = new THREE.Group(); boom1.position.set(0, 1.5, 0); crane.add(boom1); parts.boom1 = boom1;
      const kb1 = new Kit(); kb1.box(MAT.blue, 0.35, 0.4, 4.0, 0, 0, 2.0); kb1.build(boom1);
      const boom2 = new THREE.Group(); boom2.position.set(0, 0, 4.0); boom1.add(boom2); parts.boom2 = boom2;
      const kb2 = new Kit(); kb2.box(MAT.blue, 0.3, 0.32, 4.2, 0, 0, 2.1); kb2.build(boom2);
      const grab = new THREE.Group(); grab.position.set(0, 0, 4.2); boom2.add(grab); parts.grab = grab;
      const kg = new Kit(); kg.cyl(MAT.steel, 0.25, 0.25, 0.4, 0, -0.4, 0); kg.build(grab);
      parts.jaws = [];
      for (let i = 0; i < 4; i++) { const j = new THREE.Group(); j.rotation.y = i * Math.PI / 2; grab.add(j); const jj = new THREE.Group(); jj.position.set(0, -0.6, 0.15); j.add(jj); const kj = new Kit(); kj.box(MAT.steel, 0.3, 0.9, 0.08, 0, -0.45, 0.2, -0.3, 0, 0); kj.build(jj); parts.jaws.push(jj); }
      parts.grabLoad = new THREE.Group(); parts.grabLoad.position.set(0, -1.2, 0); grab.add(parts.grabLoad);
      parts.bed = new THREE.Group(); parts.bed.position.set(0, 1.55, bz); root.add(parts.bed);
      boom1.rotation.x = -1.2; boom2.rotation.x = 2.6; crane.rotation.y = 0;
    } else if (type === 'semi') {
      // седельный тягач + полуприцеп (бортовой/шторный)
      const tl = 13.0; const tz = cabZ - 1.4 - tl / 2;
      k.box(MAT.grey, 2.5, 0.25, tl, 0, 1.45, tz);
      k.box(MAT.steel, 1.0, 0.35, tl, 0, 1.15, tz);
      k.box(MAT.blue, 2.5, 0.6, 0.1, 0, 1.85, tz + tl / 2);
      for (let i = 0; i <= 6; i++) { k.box(MAT.steel, 0.1, 2.6, 0.1, -1.24, 2.85, tz - tl / 2 + i * tl / 6); k.box(MAT.steel, 0.1, 2.6, 0.1, 1.24, 2.85, tz - tl / 2 + i * tl / 6); }
      k.box(MAT.steel, 2.5, 0.1, tl, 0, 4.15, tz);
      k.box(MAT.white, 0.05, 1.2, 4.0, 1.27, 3.2, tz); k.box(MAT.white, 0.05, 1.2, 4.0, -1.27, 3.2, tz);
      parts.bed = new THREE.Group(); parts.bed.position.set(0, 1.58, tz); root.add(parts.bed);
      k.box(MAT.tailLight, 0.3, 0.18, 0.08, -1.0, 1.3, tz - tl / 2); k.box(MAT.tailLight, 0.3, 0.18, 0.08, 1.0, 1.3, tz - tl / 2);
    } else if (type === 'crane') {
      k.box(MAT.yellow, 2.5, 0.6, len - 3.0, 0, 1.6, -1.0);
      const crane = new THREE.Group(); crane.position.set(0, 1.9, -3.4); root.add(crane); parts.crane = crane;
      const kc = new Kit(); kc.box(MAT.yellow, 2.2, 1.0, 2.0, 0, 0.5, 0); kc.box(MAT.glass, 0.8, 0.9, 1.2, 0.9, 0.9, 0.6); kc.build(crane);
      const boom = new THREE.Group(); boom.position.set(0, 1.0, -0.5); crane.add(boom); parts.boom = boom;
      const kb = new Kit(); kb.box(MAT.yellow, 0.6, 0.7, 9.5, 0, 0, 4.4); kb.build(boom); boom.rotation.x = -0.05;
      crane.rotation.y = Math.PI;
      const hook = new THREE.Group(); root.add(hook); parts.hook = hook; const kh = new Kit(); kh.box(MAT.yellow, 0.4, 0.5, 0.3, 0, 0, 0); kh.build(hook); hook.visible = false;
    } else if (type === 'bus') {
      const bl = len - 2.2; const bz = bodyStart - bl / 2 + 0.6;
      k.box(MAT.orange, 2.5, 2.4, bl, 0, 2.6, bz);
      k.box(MAT.glass, 2.52, 0.7, bl - 0.8, 0, 3.1, bz);
      k.logo(1.4, 0.7, 1.27, 2.2, bz, Math.PI / 2); k.logo(1.4, 0.7, -1.27, 2.2, bz, -Math.PI / 2);
    }
  }
  k.build(root);
  parts.wheels = []; parts.steer = [];
  cfg.axles.forEach((z, i) => {
    for (const sx of [-1, 1]) {
      const x = sx * (wid / 2 - 0.25);
      if (i === 0) { const p = new THREE.Group(); p.position.set(x, R, z); root.add(p); const w = wheel(R, 0.35); p.add(w); parts.wheels.push(w); parts.steer.push(p); }
      else { const w = wheel(R, 0.35); w.position.set(x, R, z); root.add(w); parts.wheels.push(w); }
    }
  });
  addNumber(root, number, 0.9, 0.3, 0, 1.0, -len / 2 + (type === 'semi' ? -3.5 : 0.1), Math.PI);
  const wheelbase = cfg.axles[0] - cfg.axles[cfg.axles.length > 3 ? 2 : cfg.axles.length - 1];
  return { root, parts, dims: { len: type === 'semi' ? 18 : len, wid, wheelbase: Math.max(2.5, type === 'semi' ? 4.0 : wheelbase), R } };
}

// ---------- Вилочный погрузчик ----------
export function buildForklift(number) {
  const root = new THREE.Group(); const parts = {};
  const k = new Kit();
  k.box(MAT.yellow, 1.2, 0.8, 2.2, 0, 0.75, -0.2); k.box(MAT.steel, 1.2, 0.7, 0.5, 0, 0.8, -1.3);
  k.box(MAT.steel, 0.06, 1.3, 0.06, -0.55, 1.75, 0.6); k.box(MAT.steel, 0.06, 1.3, 0.06, 0.55, 1.75, 0.6);
  k.box(MAT.steel, 0.06, 1.3, 0.06, -0.55, 1.75, -0.8); k.box(MAT.steel, 0.06, 1.3, 0.06, 0.55, 1.75, -0.8);
  k.box(MAT.steel, 1.2, 0.08, 1.5, 0, 2.42, -0.1);
  k.box(MAT.steel, 0.12, 2.6, 0.12, -0.4, 1.4, 1.0); k.box(MAT.steel, 0.12, 2.6, 0.12, 0.4, 1.4, 1.0);
  k.box(MAT.beacon, 0.15, 0.15, 0.15, 0, 2.5, -0.1);
  k.build(root);
  parts.wheels = []; parts.steer = []; const R = 0.35;
  for (const sx of [-1, 1]) for (const z of [0.6, -0.9]) { const w = wheel(R, 0.25); w.position.set(sx * 0.55, R, z); root.add(w); parts.wheels.push(w); }
  const fork = new THREE.Group(); fork.position.set(0, 0.15, 1.1); root.add(fork); parts.fork = fork;
  const kf = new Kit(); kf.box(MAT.steel, 1.0, 0.8, 0.08, 0, 0.4, 0); kf.box(MAT.steel, 0.12, 0.06, 1.1, -0.3, 0.03, 0.55); kf.box(MAT.steel, 0.12, 0.06, 1.1, 0.3, 0.03, 0.55); kf.build(fork);
  parts.forkLoad = new THREE.Group(); parts.forkLoad.position.set(0, 0.08, 0.6); fork.add(parts.forkLoad);
  addNumber(root, number, 0.6, 0.22, 0, 0.9, -1.56, Math.PI);
  return { root, parts, dims: { len: 3.0, wid: 1.3, wheelbase: 1.5, R } };
}

// ---------- Буровой станок ----------
export function buildDrill(number) {
  const root = new THREE.Group(); const parts = {};
  const k = new Kit();
  for (const sx of [-1, 1]) { k.box(MAT.steel, 0.7, 1.0, 5.4, sx * 1.6, 0.55, 0); }
  k.box(MAT.yellow, 3.6, 1.6, 5.6, 0, 1.9, -0.4);
  k.box(MAT.yellow, 1.6, 1.8, 1.6, -1.0, 3.5, 1.6); k.box(MAT.glass, 1.62, 0.9, 1.4, -1.0, 3.7, 1.6);
  k.box(MAT.yellow, 0.6, 14, 0.6, 0.8, 9.6, 2.6);
  k.box(MAT.steelLight, 0.15, 14, 0.15, 0.8, 9.6, 2.95);
  k.logo(1.4, 0.7, 1.81, 2.0, -0.4, Math.PI / 2);
  k.build(root);
  addNumber(root, number, 1.0, 0.38, 0, 1.8, -3.21, Math.PI);
  return { root, parts, dims: { len: 6, wid: 3.6 } };
}
