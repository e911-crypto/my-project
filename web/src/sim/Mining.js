import * as THREE from 'three';
import { sleep, until } from '../core/Script.js';
import { tween, tweenMany, angleTo, both } from '../core/Tween.js';
import { MAT } from '../models/ModelKit.js';
import { PIT, SITES, NODES, FACES, faceLocal } from '../world/Layout.js';
import { PRICES } from '../data/fleet.js';

// ---------- Забои ----------
export function makeFaces() { const o = {}; for (const [k, F] of Object.entries(FACES)) o[k] = { ...F }; return o; }
// Развал горной массы после взрыва — физически уменьшается при экскавации
export class MuckPile {
  constructor(game, face) {
    this.game = game; this.face = face; this.maxT = 9000; this.tonnes = this.maxT;
    const g = new THREE.SphereGeometry(1, 18, 8, 0, Math.PI * 2, 0, Math.PI / 2);
    const p = g.attributes.position; for (let i = 0; i < p.count; i++) { const n = Math.sin(i * 12.9898) * 43758.5453; const r = 0.85 + (n - Math.floor(n)) * 0.3; p.setXYZ(i, p.getX(i) * r, p.getY(i) * r, p.getZ(i) * r); }
    g.computeVertexNormals();
    this.mesh = new THREE.Mesh(g, face.material === 'ore' ? MAT.ore : MAT.rock); this.mesh.castShadow = true; this.mesh.receiveShadow = true;
    const cx = face.E.x + face.f.x * 10, cz = face.E.z + face.f.z * 10; this.cx = cx; this.cz = cz;
    this.mesh.position.set(cx, game.terrain.heightAt(cx, cz) - 0.3, cz); this.mesh.rotation.y = Math.atan2(face.f.x, face.f.z);
    game.scene.add(this.mesh); this.updateMesh();
  }
  updateMesh() { const k = Math.max(0.05, this.tonnes / this.maxT); this.mesh.scale.set(11 * (0.5 + 0.5 * k), 5.5 * k + 0.3, 7 * (0.6 + 0.4 * k)); }
  take(t) { const got = Math.min(t, this.tonnes); this.tonnes -= got; this.updateMesh(); return got; }
  refill() { this.tonnes = this.maxT; this.updateMesh(); }
}

// ---------- Экскаватор ----------
export function excavatorBrain(game, v, face) {
  v.face = face; face.ex = v; face.queue = []; face.loading = null;
  const f = face.f; v.place(face.E.x, face.E.z, Math.atan2(f.x, f.z)); v.parked = false;
  const P = v.parts; P.boom.rotation.x = -0.15; P.stick.rotation.x = 0.4; P.bucket.rotation.x = 0.5;
  // место установки самосвала: сбоку от экскаватора, задним ходом, носом на выезд
  const S = faceLocal(face, -1.0, 11.5);
  face.spot = { x: S.x, z: S.z };
  const L = (fa, sa) => faceLocal(face, fa, sa, S);
  face.waitPt = L(-22, 30);                          // место ожидания следующего самосвала
  face.uturn = [L(-12, 25), L(-3, 15), L(-6, 5), L(-17, 0)]; // разворот «петлёй» перед установкой
  face.exitPt = L(-17, 0);
  face.pile = new MuckPile(game, face);
  const swingTruck = Math.PI / 2 * -1; // поворот платформы к кузову (самосвал справа)
  function* digOnce() {
    // поворот к забою и опускание ковша
    yield both(angleTo(P.upper.rotation, 'y', 0, 3.2), tweenMany([[P.boom.rotation, 'x', 0.18], [P.stick.rotation, 'x', -0.55], [P.bucket.rotation, 'x', -0.7]], 3.2));
    v.working = true;
    // черпание: рукоять к себе, ковш на себя
    yield tweenMany([[P.boom.rotation, 'x', 0.28], [P.stick.rotation, 'x', 0.35], [P.bucket.rotation, 'x', 0.9]], 3.0);
    const got = face.pile.take(v.spec.bucketT || 22); P.bucketLoad.visible = got > 0; v.bucketT = got;
    game.fx?.dust(face.pile.cx, face.pile.mesh.position.y + 2, face.pile.cz, 10, 0.7);
    // подъём
    yield tweenMany([[P.boom.rotation, 'x', -0.42], [P.stick.rotation, 'x', 0.15], [P.bucket.rotation, 'x', 1.0]], 2.2);
  }
  function* dumpTo(truck) {
    yield angleTo(P.upper.rotation, 'y', swingTruck, 3.4);
    yield tweenMany([[P.boom.rotation, 'x', -0.36], [P.stick.rotation, 'x', -0.15]], 1.0);
    yield tween(P.bucket.rotation, 'x', -0.95, 1.4);
    P.bucketLoad.visible = false;
    truck.addLoad(v.bucketT, face.material); v.bucketT = 0;
    const bw = new THREE.Vector3(); P.bucket.getWorldPosition(bw); game.fx?.dust(bw.x, bw.y - 2, bw.z, 14, 0.9);
    game.fx?.rocks?.(bw.x, bw.y - 0.5, bw.z, 6);
    yield sleep(0.6);
    yield tween(P.bucket.rotation, 'x', 0.6, 1.0);
  }
  function* main() {
    while (true) {
      if (v.fault) { v.statusText = 'Неисправность: ' + v.fault.name; v.status = 'broken'; v.working = false; yield until(() => !v.fault); continue; }
      if (v.crewMissing) { v.status = 'idle'; v.statusText = 'Нет машиниста'; yield sleep(5); continue; }
      if (face.pile.tonnes < 30) {
        v.status = 'idle'; v.statusText = 'Ожидание взрыва (подготовка блока)'; v.working = false;
        game.mining.requestBlast(face);
        yield until(() => face.pile.tonnes > 30); continue;
      }
      const truck = face.loading;
      if (truck && truck.atSpot) {
        v.status = 'work'; v.statusText = `Погрузка самосвала №${truck.number}`;
        if (!v.bucketT) yield* digOnce();
        yield* dumpTo(truck);
        if (truck.loadT >= truck.capacity * 0.95 || face.pile.tonnes < 20) { truck.loadDone = true; face.loading = null; }
      } else {
        // нет самосвала у забоя: заранее набирает ковш и ждёт
        v.status = face.queue.length ? 'work' : 'idle';
        v.statusText = face.queue.length ? 'Ожидание установки самосвала' : 'Простой: нет самосвалов';
        if (!v.bucketT) yield* digOnce();
        else { v.working = false; yield sleep(1); }
      }
    }
  }
  v.script.run(main(), 'excavator');
}

// ---------- Карьерный самосвал ----------
export function haulTruckBrain(game, v) {
  v.addLoad = (t, mat) => { v.loadT += t; v.loadType = mat; updateLoad(); game.fx?.shake?.(v); };
  const updateLoad = () => {
    const P = v.parts; const k = Math.min(1.15, v.loadT / v.capacity);
    P.load.visible = k > 0.01; P.load.material = v.loadType === 'ore' ? MAT.ore : MAT.rock;
    P.load.scale.set(2.9, Math.max(0.01, 1.9 * k), 3.7 * (0.7 + 0.3 * k)); P.load.position.y = 0.3 + 0.9 * k;
  };
  v.updateLoad = updateLoad;
  const mining = game.mining;
  function* refuel() {
    v.status = 'work'; v.statusText = 'Следует на заправку';
    yield* v.drive('FUEL', [game.fuelStation.slotFor(v)]);
    v.statusText = 'Заправка'; v.engineOn = false;
    const need = v.fuelCap - v.fuel; yield sleep(need / 30);
    v.fuel = v.fuelCap; game.economy.add('fuel', -need * PRICES.diesel * 0, `Заправка №${v.number}`); game.fuelStation.dispense(need, v);
    v.engineOn = true;
  }
  function* dumpLoad() {
    const dest = v.loadType === 'ore' ? 'ROM' : 'DUMP_IN';
    v.statusText = v.loadType === 'ore' ? 'Транспортировка руды на рудный склад' : 'Транспортировка вскрыши на отвал';
    const site = dest === 'ROM' ? mining.romSpot() : mining.dumpSpot();
    yield* v.drive(dest);
    // подъезд к месту разгрузки: заезд и задний ход к бровке/штабелю
    yield* v.drivePoints([{ x: site.ax, z: site.az }], { speedLimit: 4 });
    yield* v.drivePoints([{ x: site.x, z: site.z }], { reverse: true, speedLimit: 2 });
    v.statusText = 'Разгрузка';
    yield tween(v.parts.body.rotation, 'x', -0.85, 6);
    const t = v.loadT; const mat = v.loadType;
    v.parts.load.visible = false;
    mining.registerDump(v, site, t, mat);
    yield sleep(2.5);
    v.loadT = 0; updateLoad();
    yield tween(v.parts.body.rotation, 'x', 0, 5);
    yield* v.drivePoints([{ x: site.ax, z: site.az }], { speedLimit: 4 });
    yield* v.drive(dest);
  }
  function* main() {
    while (true) {
      if (v.fault) { v.status = 'broken'; v.statusText = 'Неисправность: ' + v.fault.name; yield until(() => !v.fault); continue; }
      if (v.inMaintenance) { yield sleep(2); continue; }
      if (v.crewMissing) { v.status = 'idle'; v.statusText = 'Нет водителя'; yield sleep(5); continue; }
      if (v.loadT > 1) { v.status = 'work'; yield* dumpLoad(); continue; }
      if (v.fuel < v.fuelCap * 0.22) { yield* refuel(); continue; }
      // выезд со стоянки по одному (диспетчер даёт разрешение на выезд)
      if (v.node === 'PARK' || v.atPark) {
        v.status = 'idle'; v.statusText = 'Ожидание разрешения на выезд';
        yield until(() => game.dispatcher.canDepart(v));
        v.atPark = false; game.parking.free(v);
        yield* v.drivePoints([{ x: v.x, z: v.z - 8 }, { x: v.x + (40 - v.x) * 0.3, z: 140 }], { speedLimit: 3 });
        v.node = 'PARK';
      }
      const face = game.dispatcher.assignTruck(v);
      if (!face) { v.status = 'idle'; v.statusText = 'Ожидание наряда'; if (!v.atPark) { yield* v.drive('PARK', [game.parking.slotFor(v)]); v.atPark = true; } yield sleep(10); continue; }
      v.status = 'work'; v.statusText = `Следует к экскаватору ${face.ex.number}`; v.assigned = face;
      face.queue.push(v);
      yield* v.drive(face.queueNode);
      v.statusText = `В очереди у ${face.ex.number}`;
      // следующий по очереди выезжает на место ожидания у забоя
      yield until(() => face.queue[0] === v || v.fault);
      if (v.fault) { face.queue.splice(face.queue.indexOf(v), 1); continue; }
      yield* v.drivePoints([face.waitPt], { speedLimit: 4 });
      v.statusText = `Ожидание установки под ${face.ex.number}`;
      yield until(() => face.loading === null || v.fault);
      face.queue.shift();
      if (v.fault) continue;
      face.loading = v; v.loadDone = false; v.atSpot = false;
      v.statusText = 'Разворот и установка под погрузку';
      yield* v.drivePoints(face.uturn, { speedLimit: 4 });
      yield* v.drivePoints([face.spot], { reverse: true, speedLimit: 2.2 });
      v.atSpot = true; v.statusText = `Погрузка (${face.ex.number})`;
      yield until(() => v.loadDone || v.fault || (face.ex.fault && v.loadT > 0));
      v.atSpot = false;
      v.statusText = 'Выезд из забоя';
      yield* v.drivePoints([face.exitPt], { speedLimit: 3, stopAtEnd: false });
      if (face.loading === v) face.loading = null;
      v.node = face.queueNode;
      v.assigned = null;
      game.dispatcher.tripLoaded(v, face);
    }
  }
  v.script.run(main(), 'haul');
}

// ---------- Отвал, рудный склад, взрывные работы ----------
export class MiningSystem {
  constructor(game) {
    this.game = game; this.faces = makeFaces();
    this.dumpIndex = 0; this.romT = 0; this.dumpedT = 0; this.oreT = 0; this.blasts = [];
    this.shiftOre = 0; this.shiftOver = 0; this.dayOre = 0; this.dayOver = 0;
    // рудный штабель
    const rg = new THREE.ConeGeometry(1, 1, 18, 3); const p = rg.attributes.position; for (let i = 0; i < p.count; i++) { const y = p.getY(i); if (y < 0.49) { const n = Math.sin(i * 78.233) * 43758.5453; const r = 0.9 + (n - Math.floor(n)) * 0.2; p.setX(i, p.getX(i) * r); p.setZ(i, p.getZ(i) * r); } } rg.computeVertexNormals();
    this.romPile = new THREE.Mesh(rg, MAT.ore); this.romPile.castShadow = this.romPile.receiveShadow = true;
    this.romPile.position.set(SITES.ROM_DUMP.x - 8, 0, SITES.ROM_DUMP.z - 16); game.scene.add(this.romPile);
    this.setRom(25000);
  }
  setRom(t) { this.romT = t; const r = 8 + Math.sqrt(t) * 0.12; const h = 2 + Math.sqrt(t) * 0.055; this.romPile.scale.set(r, h, r); this.romPile.position.y = h / 2 - 0.3; }
  romSpot() { const R = SITES.ROM_DUMP; const k = (this.dumpIndex++ % 5) - 2; const x = R.x + k * 9, z = R.z + 2; return { x, z, ax: x, az: z + 22, kind: 'rom' }; }
  dumpSpot() {
    // отсыпка отвала рядами: от дальней (северной) бровки к въезду, чтобы не ездить по свежим навалам
    const D = SITES.DUMP_ZONE; const cols = 12; const i = this.dumpCount || 0; this.dumpCount = i + 1;
    const col = i % cols, row = Math.floor(i / cols) % 6;
    const x = D.x0 + 12 + col * ((D.x1 - D.x0 - 24) / (cols - 1)); const z = D.z0 + 12 + row * 12;
    return { x, z, ax: x, az: z + 24, kind: 'dump' };
  }
  registerDump(v, site, t, mat) {
    const g = this.game; const fx = Math.sin(v.heading), fz = Math.cos(v.heading);
    const px = v.x - fx * 8, pz = v.z - fz * 8;
    if (site.kind === 'dump') { g.terrain.addMound(px, pz, 7, 2.4); this.dumpedT += t; this.dayOver += t; this.shiftOver += t; g.economy.add('overburden', PRICES.overburden * t * 0, ''); }
    else { this.setRom(this.romT + t); this.oreT += t; this.dayOre += t; this.shiftOre += t; g.economy.add('ore', PRICES.ore * t, `Руда ${t.toFixed(0)} т (№${v.number})`); }
    g.fx?.dust(px, g.terrain.heightAt(px, pz) + 2, pz, 30, 1.6);
    // просыпи при разгрузке — мелкие камни на площадке
    g.bus.emit('dumped', { v, t, mat, x: px, z: pz });
  }
  requestBlast(face) {
    if (this.blasts.find(b => b.face === face)) return;
    const b = { face, timer: 60 * 6 }; this.blasts.push(b); // ~1 игровой час на подготовку и взрыв
    this.game.log('Горный мастер', `${face.name}: развал отработан, заявка на буровзрывные работы`, 'info');
  }
  update(dt) {
    for (const b of this.blasts.slice()) {
      b.timer -= dt;
      if (b.timer <= 0) {
        this.blasts.splice(this.blasts.indexOf(b), 1);
        b.face.pile.refill(); const p = b.face.pile;
        this.game.fx?.dust(p.cx, p.mesh.position.y + 3, p.cz, 120, 4);
        this.game.log('Горный мастер', `Произведён массовый взрыв. ${b.face.name}: развал ${p.maxT} т готов к отработке`, 'good');
      }
    }
  }
  serialize() { return { romT: this.romT, oreT: this.oreT, dumpedT: this.dumpedT, dumpCount: this.dumpCount || 0, piles: Object.fromEntries(Object.entries(this.faces).map(([k, f]) => [k, f.pile?.tonnes])) }; }
  load(o) { this.setRom(o.romT); this.oreT = o.oreT; this.dumpedT = o.dumpedT; this.dumpCount = o.dumpCount; for (const k in o.piles) if (this.faces[k]?.pile) { this.faces[k].pile.tonnes = o.piles[k]; this.faces[k].pile.updateMesh(); } }
}
