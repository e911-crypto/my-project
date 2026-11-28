import * as THREE from 'three';
import { Kit, MAT, textTexture } from '../models/ModelKit.js';
import { SITES, WORLD, PIT, FACES, faceLocal } from './Layout.js';

// Капитальные сооружения и малая инфраструктура предприятия.
// Вся статика сливается в несколько мешей по материалам (минимум draw calls → плавный FPS на телефоне).
export class Buildings {
  constructor(game) {
    this.game = game; this.t = game.terrain; this.k = new Kit(); this.signs = []; this.roofs = [];
    this.group = new THREE.Group(); this.group.name = 'buildings'; game.scene.add(this.group);
    this.places = {}; // именованные точки (рабочие места, площадки хранения)
  }
  y(x, z) { return this.t.heightAt(x, z); }
  // ---------- примитивы ----------
  // прямоугольное здание из сэндвич-панелей; doors: [{side:'n'|'s'|'e'|'w', w, h, off}]
  building(x, z, w, d, h, { wall = MAT.sandwich, roof = MAT.roof, doors = [], windows = true, sign = null, logo = true, separateRoof = false, plinth = MAT.concrete } = {}) {
    const k = this.k; const y0 = this.y(x, z);
    k.box(plinth, w + 0.4, 0.5, d + 0.4, x, y0 + 0.25, z);
    const T = 0.3;
    const wallSide = (side) => {
      const horiz = side === 'n' || side === 's'; const L = horiz ? w : d; const sz = side === 'n' ? -1 : side === 's' ? 1 : 0; const sx = side === 'w' ? -1 : side === 'e' ? 1 : 0;
      const cx = x + sx * (w / 2), cz = z + sz * (d / 2);
      const ds = doors.filter(o => o.side === side).sort((a, b) => (a.off || 0) - (b.off || 0));
      // разрезаем стену на сегменты вокруг проёмов
      let cur = -L / 2; const segs = [];
      for (const o of ds) { const a = (o.off || 0) - o.w / 2, b = (o.off || 0) + o.w / 2; if (a > cur) segs.push([cur, a, 0, h]); segs.push([a, b, o.h, h]); cur = b; }
      if (cur < L / 2) segs.push([cur, L / 2, 0, h]);
      for (const [a, b, y1, y2] of segs) {
        if (y2 - y1 < 0.05) continue; const mid = (a + b) / 2, len = b - a, hh = y2 - y1;
        if (horiz) k.box(wall, len, hh, T, cx + mid, y0 + 0.5 + y1 + hh / 2, cz); else k.box(wall, T, hh, len, cx, y0 + 0.5 + y1 + hh / 2, cz + mid);
      }
      for (const o of ds) { // рамы ворот + жёлто-чёрная окантовка
        const p = o.off || 0;
        if (horiz) { k.box(MAT.hazard, 0.4, o.h, 0.45, cx + p - o.w / 2, y0 + 0.5 + o.h / 2, cz); k.box(MAT.hazard, 0.4, o.h, 0.45, cx + p + o.w / 2, y0 + 0.5 + o.h / 2, cz); k.box(MAT.door, o.w, 0.8, 0.5, cx + p, y0 + 0.5 + o.h + 0.4, cz); }
        else { k.box(MAT.hazard, 0.45, o.h, 0.4, cx, y0 + 0.5 + o.h / 2, cz + p - o.w / 2); k.box(MAT.hazard, 0.45, o.h, 0.4, cx, y0 + 0.5 + o.h / 2, cz + p + o.w / 2); k.box(MAT.door, 0.5, 0.8, o.w, cx, y0 + 0.5 + o.h + 0.4, cz + p); }
      }
      if (windows && h >= 3) {
        const rows = Math.max(1, Math.floor(h / 3.4)); const n = Math.floor(L / 4.5);
        for (let r = 0; r < rows; r++) for (let i = 0; i < n; i++) {
          const t = -L / 2 + (i + 0.5) * (L / n); if (ds.some(o => Math.abs(t - (o.off || 0)) < o.w / 2 + 1.2 && o.h > r * 3.4 + 1)) continue;
          const yy = y0 + 0.5 + 1.6 + r * 3.4; if (yy > y0 + h - 0.6) continue;
          if (horiz) k.box(MAT.windowLit, 1.6, 1.2, 0.08, cx + t, yy, cz + sz * 0.17); else k.box(MAT.windowLit, 0.08, 1.2, 1.6, cx + sx * 0.17, yy, cz + t);
        }
      }
    };
    ['n', 's', 'e', 'w'].forEach(wallSide);
    // двускатная кровля
    const rk = separateRoof ? new Kit() : k; const ry = y0 + 0.5 + h;
    const slope = Math.min(2.5, Math.min(w, d) * 0.08);
    if (w >= d) { rk.box(roof, w + 0.8, 0.25, d / 2 + 0.6, x, ry + slope / 2, z - d / 4, Math.atan2(slope, d / 2), 0, 0); rk.box(roof, w + 0.8, 0.25, d / 2 + 0.6, x, ry + slope / 2, z + d / 4, -Math.atan2(slope, d / 2), 0, 0); }
    else { rk.box(roof, w / 2 + 0.6, 0.25, d + 0.8, x - w / 4, ry + slope / 2, z, 0, 0, -Math.atan2(slope, w / 2)); rk.box(roof, w / 2 + 0.6, 0.25, d + 0.8, x + w / 4, ry + slope / 2, z, 0, 0, Math.atan2(slope, w / 2)); }
    if (separateRoof) { const g = rk.build(); this.group.add(g); this.roofs.push({ g, x, z, r: Math.max(w, d) * 0.7 }); }
    if (sign) this.sign(sign, x, y0 + 0.5 + h - 1.0, z + d / 2 + 0.2, 0, Math.min(w * 0.6, 14), 1.4);
    if (logo) this.k.logo(Math.min(6, w * 0.25), Math.min(3, w * 0.125), x - w / 2 + Math.min(6, w * 0.25) / 2 + 1.5, y0 + 0.5 + h - 1.6, z + d / 2 + 0.2, 0);
    return { x, z, w, d, h, y0 };
  }
  sign(text, x, y, z, ry, w = 6, h = 1.2, bg = '#1b3f73', fg = '#ffffff') {
    const m = new THREE.Mesh(new THREE.PlaneGeometry(w, h), new THREE.MeshStandardMaterial({ map: textTexture(text, { w: 512, h: Math.round(512 * h / w), bg, fg, font: `bold ${Math.round(512 * h / w * 0.55)}px Arial` }), roughness: 0.5 }));
    m.position.set(x, y, z); m.rotation.y = ry; this.group.add(m); this.signs.push(m); return m;
  }
  // знак на стойке (круг/треугольник/квадрат) с текстом
  roadSign(x, z, ry, text, { shape = 'circle', bg = '#ffffff', fg = '#c41e1e', border = '#c41e1e', size = 1.0 } = {}) {
    const y = this.y(x, z); this.k.cyl(MAT.steelLight, 0.05, 0.05, 2.2, x, y + 1.1, z, 0, 0, 0, 6);
    const tex = textTexture(text, { w: 128, h: 128, bg, fg, font: `bold ${text.length > 3 ? 34 : 54}px Arial`, border });
    const geo = shape === 'circle' ? new THREE.CircleGeometry(0.45 * size, 20) : shape === 'tri' ? new THREE.CircleGeometry(0.55 * size, 3) : new THREE.PlaneGeometry(0.8 * size, 0.8 * size);
    if (shape === 'tri') geo.rotateZ(Math.PI / 2);
    const m = new THREE.Mesh(geo, new THREE.MeshStandardMaterial({ map: tex, side: THREE.DoubleSide })); m.position.set(x, y + 2.5, z); m.rotation.y = ry; this.group.add(m);
  }
  fenceLine(pts, h = 2.2, gap = null) {
    const k = this.k;
    for (let i = 1; i < pts.length; i++) {
      const [ax, az] = pts[i - 1], [bx, bz] = pts[i]; const L = Math.hypot(bx - ax, bz - az); const n = Math.ceil(L / 3);
      for (let s = 0; s <= n; s++) { const t = s / n; const x = ax + (bx - ax) * t, z = az + (bz - az) * t; if (gap && Math.hypot(x - gap[0], z - gap[1]) < gap[2]) continue; k.box(MAT.steelLight, 0.08, h, 0.08, x, this.y(x, z) + h / 2, z); }
      // секции сетки
      for (let s = 0; s < n; s++) { const t = (s + 0.5) / n; const x = ax + (bx - ax) * t, z = az + (bz - az) * t; if (gap && Math.hypot(x - gap[0], z - gap[1]) < gap[2]) continue; k.box(MAT.grey, L / n, h * 0.9, 0.03, x, this.y(x, z) + h * 0.5, z, 0, Math.atan2(bz - az, bx - ax) * -1, 0); }
    }
  }
  lightMast(x, z, real = false) {
    const k = this.k; const y = this.y(x, z);
    k.cyl(MAT.steelLight, 0.18, 0.3, 20, x, y + 10, z, 0, 0, 0, 8);
    k.box(MAT.steel, 2.6, 0.3, 0.4, x, y + 20, z);
    for (let i = 0; i < 4; i++) k.box(MAT.lightOn, 0.5, 0.35, 0.3, x - 0.9 + i * 0.6, y + 19.7, z + 0.2);
    k.cyl(MAT.concrete, 0.7, 0.8, 0.6, x, y + 0.3, z, 0, 0, 0, 10);
    if (real) { const L = new THREE.PointLight(0xffe6b0, 0, 110, 1.6); L.position.set(x, y + 19, z); L.userData.max = 900; this.group.add(L); this.game.env.nightLights.push(L); }
  }
  container(x, z, ry = 0, mat = MAT.wallBlue, len = 6, h = 2.6) {
    const y = this.y(x, z); const k = this.k;
    k.box(mat, 2.45, h, len, x, y + h / 2 + 0.2, z, 0, ry, 0);
    for (const s of [-1, 1]) k.box(MAT.steel, 2.5, 0.2, 0.2, x, y + 0.1, z + 0, 0, ry, 0);
  }
  barrel(x, z, mat = MAT.oilBarrel) { const y = this.y(x, z); this.k.cyl(mat, 0.3, 0.3, 0.9, x, y + 0.45, z, 0, 0, 0, 10); }
  tree(list, x, z, s = 1) { list.push([x, this.y(x, z), z, s]); }

  build() {
    const g = this.game, k = this.k;
    // ===================== РМУ (ремонтно-механический участок) =====================
    const hangar = this.building(225, 292, 130, 44, 15, { wall: MAT.sandwich, doors: [{ side: 'n', w: 16, h: 11, off: -40 }, { side: 'n', w: 16, h: 11, off: 0 }, { side: 'n', w: 16, h: 11, off: 40 }], sign: 'РЕМОНТНО-МЕХАНИЧЕСКИЙ УЧАСТОК', separateRoof: true });
    this.places.bays = [-40, 0, 40].map((off, i) => ({ id: i + 1, x: 225 + off, z: 292, door: { x: 225 + off, z: 268 }, h: 0 }));
    // смотровые канавы и разметка постов
    for (const b of this.places.bays) { k.box(MAT.hazard, 1.0, 0.06, 26, b.x - 3.2, hangar.y0 + 0.53, b.z); k.box(MAT.hazard, 1.0, 0.06, 26, b.x + 3.2, hangar.y0 + 0.53, b.z); k.box(MAT.darkGrey, 3.0, 0.05, 24, b.x, hangar.y0 + 0.52, b.z); }
    // мостовой кран (кран-балка) под кровлей — подвижная часть
    this.bridgeCrane = this._bridgeCrane(225, 292, 128, 42, hangar.y0 + 13);
    // стеллажи с инструментом внутри
    for (let i = 0; i < 6; i++) k.box(MAT.blue, 1.2, 2.0, 4, 165 + i * 22, hangar.y0 + 1.5, 311);
    this.sign('ПОСТ №1', 185, hangar.y0 + 12.5, 269.6, 0, 4, 0.9, '#f4b400', '#111'); this.sign('ПОСТ №2', 225, hangar.y0 + 12.5, 269.6, 0, 4, 0.9, '#f4b400', '#111'); this.sign('ПОСТ №3', 265, hangar.y0 + 12.5, 269.6, 0, 4, 0.9, '#f4b400', '#111');
    // сварочный участок (навес)
    this._shed(132, 292, 26, 30, 7, 'СВАРОЧНЫЙ УЧАСТОК');
    this.places.weld = { x: 132, z: 292 };
    k.box(MAT.darkGrey, 1.0, 1.2, 0.8, 126, this.y(126, 300) + 0.6, 300); k.box(MAT.red, 0.5, 1.3, 0.5, 124, this.y(124, 303) + 0.65, 303); k.box(MAT.blue, 0.5, 1.3, 0.5, 125, this.y(125, 303) + 0.65, 303);
    // шиномонтажный участок
    this.building(320, 292, 32, 36, 10, { doors: [{ side: 'n', w: 10, h: 8, off: 0 }], sign: 'ШИНОМОНТАЖНЫЙ УЧАСТОК' });
    this.places.tireShop = { x: 320, z: 280 };
    this.places.tireStore = { x: 335, z: 248, w: 22, d: 16 };
    // склад запасных частей + открытая площадка хранения
    this.building(328, 182, 36, 26, 9, { wall: MAT.wallBeige, doors: [{ side: 'w', w: 6, h: 5, off: 6 }], sign: 'СКЛАД ЗАПАСНЫХ ЧАСТЕЙ' });
    this.places.warehouse = { x: 328, z: 182, door: { x: 308, z: 188 } };
    this.places.storeYard = { x: 335, z: 222, w: 30, d: 18 };
    k.box(MAT.hazard, 30, 0.05, 0.4, 335, this.y(335, 213) + 0.06, 213); k.box(MAT.hazard, 30, 0.05, 0.4, 335, this.y(335, 231) + 0.06, 231);
    // навес хранения материалов
    this._shed(335, 222, 32, 20, 5.5, null);
    // площадка разгрузки фур
    this.places.unload = { x: 300, z: 205, h: Math.PI / 2 };
    // площадка делового лома (бетонные блоки по периметру)
    this._blockYard(140, 178, 30, 22, 'ПЛОЩАДКА ДЕЛОВОГО ЛОМА');
    this.places.scrapYard = { x: 140, z: 178, w: 26, d: 18 };
    // площадка отработанного масла (обвалованная, с поддоном)
    this._blockYard(140, 220, 20, 14, 'ОТРАБОТАННОЕ МАСЛО', MAT.darkGrey);
    k.box(MAT.darkGrey, 18, 0.15, 12, 140, this.y(140, 220) + 0.08, 220);
    this.places.oilYard = { x: 140, z: 220, w: 16, d: 10 };
    // площадка временного хранения неисправных агрегатов
    this._blockYard(285, 245, 22, 14, 'НЕИСПРАВНЫЕ АГРЕГАТЫ', MAT.concrete);
    this.places.unitsYard = { x: 285, z: 245, w: 18, d: 10 };
    // бытовка РМУ, инструментальная, туалеты, курилка
    this.building(118, 250, 14, 7, 3.2, { wall: MAT.wallBlue, doors: [{ side: 'e', w: 1.2, h: 2.2, off: 0 }], sign: null, logo: false });
    this.sign('БЫТОВОЕ ПОМЕЩЕНИЕ РМУ', 125.3, this.y(125, 250) + 3.0, 250, Math.PI / 2, 5, 0.6);
    this.places.rmbRest = { x: 128, z: 250 };
    this._smokeArea(118, 232); this.places.smokeRmb = { x: 118, z: 232 };
    this._toilets(112, 268);
    this.places.toiletRmb = { x: 116, z: 268 };
    this._wasteSite(190, 160, 'rmb'); this._wasteSite(310, 160, 'store');
    // стоянка служебного транспорта
    for (let i = 0; i < 5; i++) k.box(MAT.white, 0.15, 0.03, 9, 250 + i * 6, this.y(250 + i * 6, 165) + 0.14, 165);
    this.places.carPark = { x: 262, z: 165 };
    // ограждение РМУ с воротами
    const fz0 = 142, fz1 = 330, fx0 = 108, fx1 = 352;
    this.fenceLine([[fx0, fz0], [fx1, fz0], [fx1, fz1], [fx0, fz1], [fx0, fz0]], 2.2, [230, fz0, 12]);
    // мачты освещения РМУ
    [[150, 150], [300, 150], [200, 240], [330, 260], [118, 300]].forEach(([x, z], i) => this.lightMast(x, z, i < 2));

    // ===================== Вахтовый городок =====================
    const camp = SITES.CAMP;
    this.building(395, 168, 44, 16, 7.5, { wall: MAT.wallWhite, doors: [{ side: 's', w: 2.4, h: 2.6, off: 0 }], sign: 'АДМИНИСТРАТИВНО-БЫТОВОЙ КОРПУС' });
    this.places.admin = { x: 395, z: 178 };
    this.building(465, 172, 30, 18, 4.5, { wall: MAT.wallBeige, doors: [{ side: 's', w: 2, h: 2.4, off: -6 }], sign: 'СТОЛОВАЯ' });
    this.places.canteen = { x: 459, z: 183 };
    this.building(372, 212, 22, 10, 3.5, { wall: MAT.wallBlue, doors: [{ side: 'e', w: 1.2, h: 2.2, off: 0 }], sign: null, logo: false });
    this.sign('БАННО-ПРАЧЕЧНЫЙ КОМПЛЕКС', 372, this.y(372, 212) + 3.6, 217.3, 0, 8, 0.8);
    this.places.shower = { x: 385, z: 212 };
    // жилые модули (двухъярусные ряды)
    this.places.dorms = [];
    for (let r = 0; r < 4; r++) for (let c = 0; c < 7; c++) {
      const x = 360 + c * 17, z = 240 + r * 24; if (Math.abs(x - 420) < 6) continue;
      this.container(x, z, 0, c % 2 ? MAT.wallBlue : MAT.wallWhite, 12, 2.8);
      if (r % 2 === 0) this.container(x, z, 0, c % 2 ? MAT.wallWhite : MAT.wallBlue, 12, 2.8), k.box(c % 2 ? MAT.wallWhite : MAT.wallBlue, 2.45, 2.8, 12, x, this.y(x, z) + 4.4, z);
      k.box(MAT.windowLit, 0.05, 1.0, 1.2, x + 1.25, this.y(x, z) + 1.7, z - 3); k.box(MAT.windowLit, 0.05, 1.0, 1.2, x + 1.25, this.y(x, z) + 1.7, z + 3);
      this.places.dorms.push({ x: x + 2.5, z });
    }
    // зона отдыха: беседка, скамейки
    this._gazebo(480, 212); for (let i = 0; i < 4; i++) this._bench(470 + i * 5, 225);
    this.places.restArea = { x: 480, z: 214 };
    this._toilets(500, 250); this._wasteSite(500, 190, 'canteen'); this._wasteSite(440, 330, 'camp');
    this.places.toiletCamp = { x: 503, z: 250 };
    this._smokeArea(500, 300); this.places.smokeCamp = { x: 500, z: 300 };
    for (let i = 0; i < 8; i++) k.box(MAT.white, 0.15, 0.03, 5, 470 + i * 3.2, this.y(470 + i * 3, 140) + 0.12, 140); // парковка легковых
    this.places.campPark = { x: 482, z: 140 };
    [[360, 200], [480, 200], [360, 330], [480, 330]].forEach(([x, z], i) => this.lightMast(x, z, i === 0));
    this.fenceLine([[345, 150], [345, 342], [510, 342], [510, 150]], 2.0);

    // ===================== АЗС =====================
    for (let i = 0; i < 3; i++) { const x = 162, z = 18 + i * 5; k.cyl(MAT.tank, 2.0, 2.0, 11, x, this.y(x, z) + 2.4, z, 0, 0, Math.PI / 2, 16); k.box(MAT.concrete, 0.6, 1.2, 4, x - 4, this.y(x, z) + 0.6, z); k.box(MAT.concrete, 0.6, 1.2, 4, x + 4, this.y(x, z) + 0.6, z); }
    k.box(MAT.concrete, 16, 0.6, 18, 162, this.y(162, 23) + 0.3, 23); // обвалование
    const fy = this.y(140, 40);
    k.box(MAT.white, 26, 0.6, 12, 140, fy + 7, 40); for (const [dx, dz] of [[-11, -5], [11, -5], [-11, 5], [11, 5]]) k.box(MAT.steelLight, 0.4, 7, 0.4, 140 + dx, fy + 3.5, 40 + dz);
    for (const dx of [-6, 6]) { k.box(MAT.concrete, 2, 0.3, 6, 140 + dx, fy + 0.15, 40); k.box(MAT.red, 0.8, 2.2, 0.6, 140 + dx, fy + 1.4, 40); }
    this.sign('АЗС  •  ДТ', 140, fy + 7.0, 46.4, 0, 8, 1.2, '#c41e1e');
    this.places.fuelSlots = [{ x: 134, z: 40 }, { x: 146, z: 40 }];
    this.building(118, 52, 8, 6, 3, { wall: MAT.wallWhite, doors: [{ side: 'e', w: 1, h: 2.1, off: 0 }], logo: false });

    // ===================== Стоянка карьерной техники =====================
    const pk = { x: 40, z: 160 };
    for (let i = 0; i < 9; i++) k.box(MAT.white, 0.25, 0.04, 14, 2 + i * 10, this.y(2 + i * 10, 165) + 0.12, 165);
    this.places.parkSlots = Array.from({ length: 8 }, (_, i) => ({ x: 7 + i * 10, z: 166 }));
    this.places.parkSlots2 = Array.from({ length: 6 }, (_, i) => ({ x: 7 + i * 12, z: 186 }));
    this.sign('СТОЯНКА КАРЬЕРНОЙ ТЕХНИКИ', 40, this.y(40, 128) + 3.5, 127, Math.PI, 10, 1.0);
    k.box(MAT.steelLight, 0.15, 3.5, 0.15, 35, this.y(35, 127) + 1.75, 127); k.box(MAT.steelLight, 0.15, 3.5, 0.15, 45, this.y(45, 127) + 1.75, 127);
    [[0, 130], [80, 130], [0, 196]].forEach(([x, z]) => this.lightMast(x, z));

    // ===================== Диспетчерская =====================
    const dx = SITES.DISP.x, dz = SITES.DISP.z; const dy = this.y(dx, dz);
    k.box(MAT.wallWhite, 12, 4, 10, dx, dy + 2, dz); k.box(MAT.wallWhite, 9, 3.2, 8, dx, dy + 5.6, dz);
    k.box(MAT.glass, 9.1, 2.0, 8.1, dx, dy + 5.8, dz); k.box(MAT.roof, 10, 0.4, 9, dx, dy + 7.4, dz);
    k.cyl(MAT.steelLight, 0.1, 0.15, 14, dx + 4, dy + 14, dz - 3, 0, 0, 0, 6);
    for (let i = 0; i < 3; i++) k.box(MAT.steelLight, 1.4, 0.06, 0.06, dx + 4, dy + 12 + i * 2.5, dz - 3);
    this.sign('ДИСПЕТЧЕРСКАЯ', dx, dy + 3.4, dz + 5.1, 0, 7, 1.0);
    this.k.logo(3, 1.5, dx - 3, dy + 2.2, dz + 5.05, 0);
    this.places.dispatch = { x: dx, z: dz + 7 };
    this.lightMast(dx + 14, dz + 4);

    // ===================== КПП =====================
    const gx = 560, gz = 110; const gy = this.y(gx, gz);
    k.box(MAT.wallWhite, 4, 3, 4, gx - 2, gy + 1.5, gz - 12); k.box(MAT.roof, 4.6, 0.3, 4.6, gx - 2, gy + 3.15, gz - 12);
    this.barrier = this._barrier(gx, gz - 8);
    this.sign('КПП', gx - 2, gy + 2.6, gz - 9.9, 0, 2.2, 0.8);
    this.sign('ВЪЕЗД НА ТЕРРИТОРИЮ ПРЕДПРИЯТИЯ', gx + 8, gy + 4, gz + 10, -Math.PI / 2, 9, 1.1);
    this.k.logo(4, 2, gx + 8, gy + 6, gz + 10, -Math.PI / 2);
    k.box(MAT.steelLight, 0.2, 7, 0.2, gx + 8, gy + 3.5, gz + 5); k.box(MAT.steelLight, 0.2, 7, 0.2, gx + 8, gy + 3.5, gz + 15);
    // общий забор предприятия вдоль восточной границы
    this.fenceLine([[540, -120], [540, 98]], 2.4); this.fenceLine([[540, 122], [540, 360]], 2.4);

    // ===================== Полигон ТБО в овраге =====================
    const L = SITES.LANDFILL;
    this.sign('ПЛОЩАДКА ВРЕМЕННОГО НАКОПЛЕНИЯ ТБО', 652, this.y(652, 360) + 3, 358, Math.PI / 2, 9, 1.0, '#2e6f4b');

    // ===================== Освещение карьера и дорог =====================
    [[60, -40], [110, -180], [110, -330], [180, -120], [70, 70], [-320, -480], [-520, -480], [20, -470]].forEach(([x, z]) => this.lightMast(x, z));
    for (const F of Object.values(FACES)) { const p = faceLocal(F, -20, -18); this.lightMast(p.x, p.z); } // в забоях — передвижные мачты
    // ===================== Дорожные знаки =====================
    this.roadSign(105, -40, -Math.PI / 2, '30', {}); this.roadSign(85, 90, Math.PI / 2, '40', {});
    this.roadSign(220, 125, 0, '20', {}); this.roadSign(52, -48, Math.PI, '15', {});
    this.roadSign(240, 152, Math.PI, '5', {}); this.roadSign(555, 125, Math.PI / 2, 'STOP', { bg: '#c41e1e', fg: '#fff', border: '#fff', shape: 'square' });
    this.roadSign(30, -40, Math.PI / 2, '!', { shape: 'tri', bg: '#fff', fg: '#111' });

    // ===================== Растительность =====================
    const trees = [];
    for (let i = 0; i < 5200; i++) {
      const x = WORLD.min + Math.random() * (WORLD.max - WORLD.min), z = WORLD.min + Math.random() * (WORLD.max - WORLD.min);
      if (this.t.zoneAt(x, z) !== 0) continue;
      if (Math.hypot((x - PIT.cx) / (PIT.rx + 90), (z - PIT.cz) / (PIT.rz + 90)) < 1) continue;
      if (x > -700 && x < 160 && z < -440 && z > -640) continue;
      if (x > 60 && x < 560 && z > -240 && z < 350) continue;
      if (Math.abs(z - 110) < 30 && x > 0) continue;
      this.tree(trees, x, z, 0.7 + Math.random() * 0.8);
    }
    this._forest(trees);
    this.k.build(this.group);
  }
  _shed(x, z, w, d, h, title) {
    const k = this.k; const y = this.y(x, z);
    for (const sx of [-1, 1]) for (const sz of [-1, 0, 1]) k.box(MAT.steel, 0.3, h, 0.3, x + sx * (w / 2 - 0.3), y + h / 2, z + sz * (d / 2 - 0.3));
    k.box(MAT.roof, w + 1, 0.25, d + 1, x, y + h + 0.2, z);
    k.box(MAT.concrete, w, 0.15, d, x, y + 0.08, z);
    if (title) this.sign(title, x, y + h - 0.6, z - d / 2 - 0.5, Math.PI, Math.min(w * 0.8, 10), 1.0);
  }
  _blockYard(x, z, w, d, title, mat = MAT.concrete) {
    const k = this.k; const y = this.y(x, z);
    k.box(mat, w, 0.12, d, x, y + 0.06, z);
    for (let i = 0; i < Math.floor(w / 2); i++) { k.box(MAT.concrete, 1.6, 0.8, 0.8, x - w / 2 + 1 + i * 2, y + 0.4, z - d / 2); }
    for (let i = 0; i < Math.floor(d / 2); i++) { k.box(MAT.concrete, 0.8, 0.8, 1.6, x - w / 2, y + 0.4, z - d / 2 + 1 + i * 2); k.box(MAT.concrete, 0.8, 0.8, 1.6, x + w / 2, y + 0.4, z - d / 2 + 1 + i * 2); }
    if (title) { k.box(MAT.steelLight, 0.12, 3, 0.12, x - 2.5, y + 1.5, z + d / 2 + 0.6); k.box(MAT.steelLight, 0.12, 3, 0.12, x + 2.5, y + 1.5, z + d / 2 + 0.6); this.sign(title, x, y + 2.6, z + d / 2 + 0.68, 0, 6, 0.8, '#2e6f4b'); }
  }
  _toilets(x, z) { const k = this.k; const y = this.y(x, z); for (let i = 0; i < 2; i++) { k.box(MAT.blue, 1.2, 2.3, 1.2, x + i * 1.4, y + 1.15, z); k.box(MAT.white, 1.25, 0.1, 1.25, x + i * 1.4, y + 2.35, z); } this.sign('WC', x + 0.7, y + 2.0, z + 0.62, 0, 0.8, 0.4, '#ffffff', '#1b3f73'); }
  _smokeArea(x, z) {
    const k = this.k; const y = this.y(x, z);
    for (const s of [-1, 1]) for (const t of [-1, 1]) k.box(MAT.steel, 0.12, 2.6, 0.12, x + s * 2, y + 1.3, z + t * 1.5);
    k.box(MAT.roof, 4.6, 0.15, 3.6, x, y + 2.65, z); this._bench(x, z - 0.8); k.cyl(MAT.steel, 0.25, 0.2, 0.9, x + 1.5, y + 0.45, z + 0.6, 0, 0, 0, 8);
    this.sign('МЕСТО ДЛЯ КУРЕНИЯ', x, y + 2.3, z + 1.85, 0, 2.4, 0.4, '#2e6f4b');
  }
  _bench(x, z) { const k = this.k; const y = this.y(x, z); k.box(MAT.wood, 1.8, 0.08, 0.45, x, y + 0.45, z); k.box(MAT.wood, 1.8, 0.4, 0.06, x, y + 0.7, z - 0.22); k.box(MAT.steel, 0.08, 0.45, 0.4, x - 0.8, y + 0.22, z); k.box(MAT.steel, 0.08, 0.45, 0.4, x + 0.8, y + 0.22, z); }
  _gazebo(x, z) { const k = this.k; const y = this.y(x, z); for (let i = 0; i < 6; i++) { const a = i / 6 * Math.PI * 2; k.box(MAT.wood, 0.15, 2.5, 0.15, x + Math.cos(a) * 3, y + 1.25, z + Math.sin(a) * 3); } k.cone(MAT.roof, 4, 1.6, x, y + 3.3, z, 0, 0, 0, 6); k.cyl(MAT.wood, 1.0, 1.0, 0.08, x, y + 0.75, z, 0, 0, 0, 12); }
  _wasteSite(x, z, id) {
    const k = this.k; const y = this.y(x, z);
    k.box(MAT.concrete, 9, 0.12, 4, x, y + 0.06, z);
    for (let i = 0; i < 3; i++) { const m = [MAT.green, MAT.blue, MAT.orange][i]; k.box(m, 1.6, 1.3, 1.3, x - 2.6 + i * 2.2, y + 0.75, z); k.box(MAT.steel, 1.7, 0.08, 1.4, x - 2.6 + i * 2.2, y + 1.42, z); }
    k.box(MAT.steelLight, 9, 2.0, 0.08, x, y + 1.0, z - 2); // ограждение
    this.sign('ТБО', x + 3.6, y + 1.7, z + 0.7, 0, 1.0, 0.4, '#2e6f4b');
    (this.places.wasteSites ||= []).push({ id, x, z: z + 4.5, cx: x, cz: z });
  }
  _barrier(x, z) { const k = new Kit(); k.box(MAT.hazardRW, 0.15, 0.15, 9, 0, 0, 4.5); const g = k.build(); const y = this.y(x, z); g.position.set(x, y + 1.1, z); this.group.add(g); this.k.box(MAT.red, 0.5, 1.2, 0.5, x, y + 0.6, z); return g; }
  _bridgeCrane(cx, cz, w, d, y) {
    // рельсы вдоль длинных стен, мост поперёк, тележка с крюком
    const k = this.k; k.box(MAT.steel, w, 0.4, 0.4, cx, y, cz - d / 2 + 1); k.box(MAT.steel, w, 0.4, 0.4, cx, y, cz + d / 2 - 1);
    const bridge = new THREE.Group(); bridge.position.set(cx, y + 0.5, cz); this.group.add(bridge);
    const kb = new Kit(); kb.box(MAT.yellow, 1.2, 1.0, d - 1.5, 0, 0, 0); kb.box(MAT.hazard, 1.25, 0.2, d - 1.5, 0, -0.55, 0); kb.build(bridge);
    const trolley = new THREE.Group(); trolley.position.set(0, -0.8, 0); bridge.add(trolley);
    const kt = new Kit(); kt.box(MAT.steel, 1.8, 0.8, 1.6, 0, 0, 0); kt.build(trolley);
    const rope = new THREE.Mesh(new THREE.CylinderGeometry(0.03, 0.03, 1, 4), MAT.steel); rope.position.y = -0.5; trolley.add(rope);
    const hook = new THREE.Group(); trolley.add(hook); const kh = new Kit(); kh.box(MAT.yellow, 0.4, 0.5, 0.25, 0, 0, 0); kh.box(MAT.steel, 0.08, 0.4, 0.08, 0, -0.4, 0); kh.build(hook);
    const crane = { bridge, trolley, rope, hook, cx, cz, baseY: y + 0.5, hookDepth: 2, setHook(dep) { this.hookDepth = dep; rope.scale.y = dep; rope.position.y = -0.4 - dep / 2; hook.position.y = -0.6 - dep; } };
    crane.setHook(2);
    return crane;
  }
  _forest(trees) {
    const coneG = new THREE.ConeGeometry(2.2, 7, 7); coneG.translate(0, 6.5, 0);
    const cone2 = new THREE.ConeGeometry(1.6, 5, 7); cone2.translate(0, 9.5, 0);
    const trunk = new THREE.CylinderGeometry(0.25, 0.35, 3.5, 5); trunk.translate(0, 1.75, 0);
    this.treeMatS = new THREE.MeshStandardMaterial({ color: 0x2f4a2a, roughness: 0.9, flatShading: true });
    const tm = new THREE.InstancedMesh(trunk, MAT.wood, trees.length), c1 = new THREE.InstancedMesh(coneG, this.treeMatS, trees.length), c2 = new THREE.InstancedMesh(cone2, this.treeMatS, trees.length);
    const M = new THREE.Matrix4(), Q = new THREE.Quaternion(), S = new THREE.Vector3(), P = new THREE.Vector3();
    trees.forEach(([x, y, z, s], i) => { Q.setFromAxisAngle(new THREE.Vector3(0, 1, 0), Math.random() * 6); S.set(s, s * (0.9 + Math.random() * 0.3), s); P.set(x, y - 0.2, z); M.compose(P, Q, S); tm.setMatrixAt(i, M); c1.setMatrixAt(i, M); c2.setMatrixAt(i, M); });
    for (const m of [tm, c1, c2]) { m.castShadow = true; m.receiveShadow = false; this.group.add(m); }
    this.trees = { c1, c2 };
  }
  // крыша РМУ становится прозрачной при приближении камеры — видно работы внутри
  update(camera) {
    for (const r of this.roofs) { const d = Math.hypot(camera.position.x - r.x, camera.position.z - r.z); const hide = d < r.r + 90 && camera.position.y < 160; r.g.visible = !hide; }
  }
}

// Слоты стоянки/заправки (чтобы машины не вставали друг в друга)
export class SlotSet {
  constructor(slots) { this.slots = slots.map(s => ({ ...s, v: null })); }
  slotFor(v) { let s = this.slots.find(s => s.v === v) || this.slots.find(s => !s.v || s.v.removed); if (!s) s = this.slots[0]; s.v = v; return { x: s.x, z: s.z }; }
  free(v) { for (const s of this.slots) if (s.v === v) s.v = null; }
}
