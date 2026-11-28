import * as THREE from 'three';
import { ScriptRunner } from '../core/Script.js';

// Базовая единица техники: кинематика «велосипедной» модели (реальный радиус поворота),
// следование по маршруту (pure pursuit), разгон/торможение с учётом тормозного пути,
// уклона и загрузки, безопасная дистанция, приоритеты на перекрёстках.
const _v = new THREE.Vector3();
let NEXT_ID = 1;

export class Vehicle {
  constructor(game, spec, model) {
    this.game = game; this.id = NEXT_ID++;
    this.spec = spec; this.kind = spec.kind; this.number = spec.number; this.modelName = spec.model;
    this.root = model.root; this.parts = model.parts; this.dims = model.dims;
    this.root.userData.entity = this;
    this.x = 0; this.z = 0; this.y = 0; this.heading = 0; this.speed = 0; this.steer = 0;
    this.pitch = 0; this.roll = 0;
    this.maxSpeed = spec.maxSpeed || 10; this.accel = spec.accel || 1.0; this.decel = spec.decel || 2.0;
    this.wheelbase = model.dims.wheelbase || model.dims.len * 0.6;
    this.maxSteer = spec.maxSteer || 0.6;
    this.priority = spec.priority || 1; // гружёные самосвалы и крупная техника — выше
    this.route = null; this.ri = 0; this.reverse = false; this.arrived = true;
    this.locks = new Set();
    this.node = spec.base || null;
    this.script = new ScriptRunner();
    this.status = 'idle'; this.statusText = 'Ожидание';
    // техническое состояние
    this.fuel = spec.fuelCap || 1000; this.fuelCap = spec.fuelCap || 1000; this.fuelRate = spec.fuelRate || 60; // л/моточас под нагрузкой
    this.engineHours = spec.engineHours || 0; this.odometer = 0;
    this.health = { engine: 1, hydraulics: 1, tires: 1, transmission: 1, electrics: 1, body: 1 };
    this.fault = null; this.loadT = 0; this.capacity = spec.capacity || 0;
    this.blockedTime = 0; this.waitReason = '';
    this.crew = null; // закреплённый машинист/водитель
    this.lightsOn = false;
  }
  place(x, z, heading) { this.x = x; this.z = z; this.heading = heading; this.y = this.game.terrain.heightAt(x, z); this.syncMesh(1); }
  get pos() { return { x: this.x, z: this.z }; }
  dirX() { return Math.sin(this.heading); }
  dirZ() { return Math.cos(this.heading); }

  // --- команды движения ---
  setRoute(points, { reverse = false, speedLimit = null, stopAtEnd = true } = {}) {
    this.route = points; this.ri = 0; this.reverse = reverse; this.arrived = false; this.routeLimit = speedLimit; this.stopAtEnd = stopAtEnd;
    if (!points || !points.length) { this.arrived = true; this.route = null; }
  }
  // маршрут по дорожной сети до узла (+ опционально точки бездорожья в конце)
  routeTo(nodeId, extra = []) {
    const roads = this.game.roads;
    let from = this.node;
    if (!from || Math.hypot(roads.nodes[from].x - this.x, roads.nodes[from].z - this.z) > 60) from = roads.nearestNode(this.x, this.z);
    const path = roads.findPath(from, nodeId);
    if (!path) return false;
    let pts = path.length > 1 ? roads.buildRoute(path) : [{ ...roads.nodes[nodeId], node: nodeId }];
    // отбрасываем точки позади машины в начале маршрута
    while (pts.length > 1) { const p = pts[0]; const dx = p.x - this.x, dz = p.z - this.z; if (dx * this.dirX() + dz * this.dirZ() < 0 && Math.hypot(dx, dz) < 30) pts.shift(); else break; }
    this.setRoute(pts.concat(extra));
    this.targetNode = nodeId;
    return true;
  }
  *drive(nodeId, extra) { if (!this.routeTo(nodeId, extra)) return; yield () => this.arrived; this.node = nodeId; }
  *drivePoints(pts, opts) { this.setRoute(pts, opts); yield () => this.arrived; }
  stop() { this.route = null; this.arrived = true; }

  // --- физика движения ---
  update(dt) {
    this.script.tick(dt);
    if (this.fault && this.fault.immobile) { this.route = null; }
    let target = 0; const L = this.wheelbase;
    if (this.route && !this.arrived) {
      const sgn = this.reverse ? -1 : 1;
      const hx = Math.sin(this.heading) * sgn, hz = Math.cos(this.heading) * sgn;
      // продвигаем индекс точек
      const pass = Math.max(3, Math.abs(this.speed) * 0.9);
      while (this.ri < this.route.length - 1) {
        const p = this.route[this.ri]; const dx = p.x - this.x, dz = p.z - this.z;
        const dd = Math.hypot(dx, dz); if (dd < pass || ((dx * hx + dz * hz) < 0 && dd < 14)) { this._passPoint(p); this.ri++; } else break;
      }
      // точка упреждения
      const Ld = Math.max(this.reverse ? 4 : 6, Math.min(18, Math.abs(this.speed) * 1.4 + 4));
      let tp = this.route[this.route.length - 1]; let acc = Math.hypot(this.route[this.ri].x - this.x, this.route[this.ri].z - this.z);
      if (acc >= Ld) tp = this.route[this.ri];
      else for (let i = this.ri + 1; i < this.route.length; i++) { const a = this.route[i - 1], b = this.route[i]; const sl = Math.hypot(b.x - a.x, b.z - a.z); if (acc + sl >= Ld) { const t = (Ld - acc) / sl; tp = { x: a.x + (b.x - a.x) * t, z: a.z + (b.z - a.z) * t }; break; } acc += sl; }
      const end = this.route[this.route.length - 1];
      const distEnd = this._distToEnd();
      // угол на цель
      const tx = tp.x - this.x, tz = tp.z - this.z;
      let alpha = Math.atan2(tx, tz) - Math.atan2(hx, hz);
      while (alpha > Math.PI) alpha -= 2 * Math.PI; while (alpha < -Math.PI) alpha += 2 * Math.PI;
      const Ldist = Math.max(1, Math.hypot(tx, tz));
      let desiredSteer = Math.abs(alpha) > Math.PI / 2 ? Math.sign(alpha) * this.maxSteer : Math.atan2(2 * L * Math.sin(alpha), Ldist);
      desiredSteer = Math.max(-this.maxSteer, Math.min(this.maxSteer, desiredSteer));
      // руль поворачивается плавно (без рывков)
      const rate = 0.8 * dt; this.steer += Math.max(-rate, Math.min(rate, desiredSteer - this.steer));
      // желаемая скорость
      let vmax = this.currentMaxSpeed();
      if (this.routeLimit) vmax = Math.min(vmax, this.routeLimit);
      const curv = this._curvatureAhead();
      vmax = Math.min(vmax, Math.max(2.5, 9 / (curv + 0.05) * 0.12));
      if (Math.abs(alpha) > 1.2) vmax = Math.min(vmax, 2.5);
      if (this.reverse) vmax = Math.min(vmax, 2.5);
      if (this.stopAtEnd !== false) vmax = Math.min(vmax, Math.sqrt(2 * this.decel * 0.7 * Math.max(0, distEnd - 0.5)));
      // перекрёстки и препятствия
      const block = this._checkTraffic(dt);
      if (block !== null) vmax = Math.min(vmax, Math.sqrt(2 * this.decel * Math.max(0, block)));
      target = vmax;
      if (distEnd < 0.8 || (this.ri >= this.route.length - 1 && Math.hypot(end.x - this.x, end.z - this.z) < 1.2)) {
        this._passPoint(end); this.arrived = true; this.route = null; target = 0; if (end.node) this.node = end.node;
      }
    } else { this.steer *= Math.max(0, 1 - dt * 2); }
    // разгон/торможение
    const cur = Math.abs(this.speed);
    let ns = target > cur ? Math.min(target, cur + this.accel * dt) : Math.max(target, cur - this.decel * 1.5 * dt);
    if (ns < 0.02 && target === 0) ns = 0;
    this.speed = ns * (this.reverse ? -1 : 1);
    // кинематика
    const v = this.speed;
    this.heading += (Math.abs(v) / L) * Math.tan(this.steer) * dt;
    this.x += Math.sin(this.heading) * v * dt; this.z += Math.cos(this.heading) * v * dt;
    const ds = Math.abs(v * dt); this.odometer += ds;
    // расход топлива и наработка
    const load = 0.35 + 0.65 * Math.min(1, cur / this.maxSpeed) + (this.loadT > 0 ? 0.3 : 0) + (this.working ? 0.6 : 0);
    const gh = dt / 360; // игровые часы (1 сим.с = 10 игровых с)
    if (this.engineOn !== false && !this.fault?.engineOff) { this.engineHours += gh; this.fuel = Math.max(0, this.fuel - this.fuelRate * load * gh); this.game.economy?.fuelUsed(this, this.fuelRate * load * gh); }
    this.syncMesh(dt);
  }
  currentMaxSpeed() {
    let v = this.maxSpeed;
    if (this.capacity && this.loadT > 0) v *= 0.8;
    // уклон: гружёный на подъём едет медленно
    if (this.route && this.route[this.ri]) {
      const p = this.route[Math.min(this.route.length - 1, this.ri + 1)], q = this.route[this.ri];
      if (p.y !== undefined && q.y !== undefined) { const L = Math.hypot(p.x - q.x, p.z - q.z) || 1; const g = (p.y - q.y) / L; if (g > 0.03) v *= Math.max(0.35, 1 - g * (this.loadT > 0 ? 6.5 : 3)); if (g < -0.03) v *= 0.75; }
      const e = q.edge; if (e) { const c = e.cond[q.seg] ?? 1; v *= 0.55 + 0.45 * c; if (e.snow) v *= 1 - 0.4 * (e.snow[q.seg] || 0); if (e.mud) v *= 1 - 0.5 * (e.mud[q.seg] || 0); }
    }
    const w = this.game.env?.weather; if (w === 'fog' || w === 'blizzard') v *= 0.6; else if (w === 'snow' || w === 'rain') v *= 0.8;
    return v;
  }
  _distToEnd() {
    if (!this.route) return 0; let d = Math.hypot(this.route[this.ri].x - this.x, this.route[this.ri].z - this.z);
    for (let i = this.ri + 1; i < this.route.length && d < 120; i++) d += Math.hypot(this.route[i].x - this.route[i - 1].x, this.route[i].z - this.route[i - 1].z);
    return d;
  }
  _curvatureAhead() {
    if (!this.route) return 0; let maxA = 0; let d = 0;
    for (let i = this.ri + 1; i < this.route.length - 1 && d < 40; i++) {
      const a = this.route[i - 1], b = this.route[i], c = this.route[i + 1];
      const a1 = Math.atan2(b.x - a.x, b.z - a.z), a2 = Math.atan2(c.x - b.x, c.z - b.z); let da = Math.abs(a2 - a1); if (da > Math.PI) da = 2 * Math.PI - da;
      const sl = Math.hypot(c.x - b.x, c.z - b.z) || 1; maxA = Math.max(maxA, da / sl); d += sl;
    }
    return maxA;
  }
  _passPoint(p) { /* узел пройден — снимаем блокировку позже по дистанции */ }
  // Возвращает дистанцию, на которой нужно остановиться, или null
  _checkTraffic(dt) {
    let stopAt = null; this.blocker = null; const roads = this.game.roads; const sgn = this.reverse ? -1 : 1;
    const hx = Math.sin(this.heading) * sgn, hz = Math.cos(this.heading) * sgn;
    // 1) перекрёстки впереди: занимаем заранее, освобождаем после проезда
    let d = Math.hypot(this.route[this.ri].x - this.x, this.route[this.ri].z - this.z);
    for (let i = this.ri; i < this.route.length && d < 45; i++) {
      if (i > this.ri) d += Math.hypot(this.route[i].x - this.route[i - 1].x, this.route[i].z - this.route[i - 1].z);
      const nd = this.route[i].node; if (!nd || roads.nodes[nd].degree < 3) continue;
      if (this.locks.has(nd)) continue;
      if (roads.tryLock(nd, this)) this.locks.add(nd);
      else { const s = Math.max(0, d - 24); stopAt = stopAt === null ? s : Math.min(stopAt, s); this.waitReason = 'Ожидание проезда перекрёстка'; break; }
    }
    for (const nd of this.locks) { const n = roads.nodes[nd]; const dd = Math.hypot(n.x - this.x, n.z - this.z); const ahead = (n.x - this.x) * hx + (n.z - this.z) * hz;
      if (dd > 22 && ahead < 0) { roads.release(nd, this); this.locks.delete(nd); }
      else if (dd > 60) { roads.release(nd, this); this.locks.delete(nd); } }
    // 2) машины и люди впереди (с учётом габаритов и тормозного пути)
    const look = 8 + this.dims.len * 0.5 + (this.speed * this.speed) / (2 * this.decel) + Math.abs(this.speed) * 1.5;
    for (const o of this.game.vehicles) {
      if (o === this || o.parked) continue;
      const dx = o.x - this.x, dz = o.z - this.z; const along = dx * hx + dz * hz; if (along <= 0 || along > look + o.dims.len * 0.5) continue;
      const lat = Math.abs(dx * hz - dz * hx); const need = (this.dims.wid + o.dims.wid) * 0.5 + 0.8;
      if (lat > need) continue;
      // встречная машина в своей полосе не мешает; попутная — держим дистанцию
      const gap = along - (this.dims.len + o.dims.len) * 0.5 - 4;
      // взаимная блокировка (встречный манёвр): уступает машина с меньшим приоритетом / большим номером
      if (o.blocker === this && (o.priority > this.priority || (o.priority === this.priority && o.id < this.id)) === false && Math.abs(o.speed) < 0.3) continue;
      if (stopAt === null || gap < stopAt) this.blocker = o;
      stopAt = stopAt === null ? gap : Math.min(stopAt, gap);
      this.waitReason = 'Безопасная дистанция';
    }
    for (const h of this.game.workers || []) {
      if (h.inVehicle || h.hidden) continue; const dx = h.x - this.x, dz = h.z - this.z; const along = dx * hx + dz * hz;
      if (along <= 0 || along > look) continue; const lat = Math.abs(dx * hz - dz * hx); if (lat > this.dims.wid * 0.5 + 1.2) continue;
      const gap = along - this.dims.len * 0.5 - 3; stopAt = stopAt === null ? gap : Math.min(stopAt, gap); this.waitReason = 'Пропускает пешехода';
    }
    if (stopAt !== null && stopAt < 1 && Math.abs(this.speed) < 0.1) this.blockedTime += dt; else this.blockedTime = 0;
    // защита от взаимной блокировки: при долгом ожидании машина с меньшим приоритетом/ID уступает
    if (this.blockedTime > 40 && stopAt !== null) { this.ghostT = 4; this.blockedTime = 0; }
    if (this.ghostT > 0) { this.ghostT -= dt; return null; }
    return stopAt;
  }
  releaseLocks() { for (const nd of this.locks) this.game.roads.release(nd, this); this.locks.clear(); }

  syncMesh(dt) {
    const t = this.game.terrain; const len = this.dims.len, wid = this.dims.wid;
    const fx = Math.sin(this.heading), fz = Math.cos(this.heading);
    const hf = t.heightAt(this.x + fx * len * 0.35, this.z + fz * len * 0.35), hb = t.heightAt(this.x - fx * len * 0.35, this.z - fz * len * 0.35);
    const hl = t.heightAt(this.x + fz * wid * 0.4, this.z - fx * wid * 0.4), hr = t.heightAt(this.x - fz * wid * 0.4, this.z + fx * wid * 0.4);
    const ty = (hf + hb + hl + hr) / 4;
    const tp = Math.atan2(hb - hf, len * 0.7), tr = Math.atan2(hl - hr, wid * 0.8);
    const k = Math.min(1, dt * 8); // сглаживание подвески
    this.y += (ty - this.y) * k; this.pitch += (tp - this.pitch) * k; this.roll += (tr - this.roll) * k;
    this.root.position.set(this.x, this.y, this.z);
    this.root.rotation.set(this.pitch, this.heading, this.roll, 'YXZ');
    const P = this.parts;
    if (P.wheels) { const R = this.dims.R || 0.5; const a = this.speed * dt / R; for (const w of P.wheels) w.rotation.x += a; }
    if (P.steer) for (const s of P.steer) s.rotation.y = this.steer * (this.reverse ? -1 : 1);
    if (P.cyls) { this.root.updateMatrixWorld(true); for (const c of P.cyls) c.update(); }
  }
  serialize() { return { id: this.number, x: +this.x.toFixed(2), z: +this.z.toFixed(2), h: +this.heading.toFixed(3), fuel: this.fuel, eh: this.engineHours, odo: this.odometer, health: this.health, loadT: this.loadT, node: this.node, fault: this.fault, loadType: this.loadType }; }
  load(o) { this.place(o.x, o.z, o.h); this.fuel = o.fuel; this.engineHours = o.eh; this.odometer = o.odo || 0; Object.assign(this.health, o.health); this.loadT = o.loadT || 0; this.node = o.node; this.fault = o.fault || null; this.loadType = o.loadType; }
}
