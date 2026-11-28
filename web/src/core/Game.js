import * as THREE from 'three';
import { MapControls } from 'three/addons/MapControls.js';
import { EventBus } from './EventBus.js';
import { GameClock } from './GameClock.js';
import { Terrain } from '../world/Terrain.js';
import { RoadNetwork } from '../world/RoadNetwork.js';
import { Environment } from '../world/Environment.js';
import { Effects } from '../world/Effects.js';
import { Buildings, SlotSet } from '../world/Buildings.js';
import { NODES } from '../world/Layout.js';
import { Vehicle } from '../sim/Vehicle.js';
import { MiningSystem, excavatorBrain, haulTruckBrain } from '../sim/Mining.js';
import { Dispatcher } from '../sim/Dispatcher.js';
import { Economy } from '../sim/Economy.js';
import { FLEET, KIND_SPEC, PRICES } from '../data/fleet.js';
import * as Models from '../models/Vehicles.js';
import { MAT } from '../models/ModelKit.js';

const SAVE_KEY = 'mis_save_v1';

export class Game {
  constructor(canvas, onProgress = () => {}) {
    this.canvas = canvas; this.onProgress = onProgress;
    const mobile = /iPhone|iPad|Android|Mobile/i.test(navigator.userAgent) || Math.min(innerWidth, innerHeight) < 600;
    this.mobile = mobile;
    this.quality = mobile ? { shadow: 2048, shadowRange: 160, pixelRatio: Math.min(devicePixelRatio, 2), precip: 1500 } : { shadow: 4096, shadowRange: 220, pixelRatio: Math.min(devicePixelRatio, 2), precip: 4000 };
    this.bus = new EventBus(); this.clock = new GameClock(this.bus);
    this.vehicles = []; this.workers = []; this.logEntries = [];
    this.systems = [];
  }
  async init() {
    const step = async (p, msg) => { this.onProgress(p, msg); await new Promise(r => setTimeout(r, 0)); };
    await step(0.05, 'Инициализация графики…');
    const r = new THREE.WebGLRenderer({ canvas: this.canvas, antialias: true, powerPreference: 'high-performance' });
    r.setPixelRatio(this.quality.pixelRatio); r.setSize(innerWidth, innerHeight, false);
    r.shadowMap.enabled = true; r.shadowMap.type = THREE.PCFSoftShadowMap;
    r.toneMapping = THREE.ACESFilmicToneMapping; r.toneMappingExposure = 1.0; r.outputColorSpace = THREE.SRGBColorSpace;
    this.renderer = r;
    this.scene = new THREE.Scene();
    this.camera = new THREE.PerspectiveCamera(50, innerWidth / innerHeight, 1, 6000);
    this.camera.position.set(-60, 260, 260);
    this.controls = new MapControls(this.camera, this.canvas);
    this.controls.target.set(-300, -40, -150); this.controls.enableDamping = true; this.controls.dampingFactor = 0.08;
    this.controls.maxPolarAngle = 1.35; this.controls.minDistance = 8; this.controls.maxDistance = 2200; this.controls.screenSpacePanning = false;
    this.camera.userData.target = this.controls.target;
    addEventListener('resize', () => this.resize());

    await step(0.12, 'Формирование рельефа и карьера…');
    this.terrain = new Terrain(); this.roads = new RoadNetwork();
    this.terrain.build(this.roads); this.terrain.snapshotOriginal();
    this.scene.add(this.terrain.createMesh());
    await step(0.3, 'Прокладка технологических дорог…');
    this.scene.add(this.roads.createMeshes(this.terrain));
    this.fx = new Effects(this.scene);
    this.env = new Environment(this);
    await step(0.45, 'Строительство РМУ, склада и вахтового городка…');
    this.buildings = new Buildings(this); this.buildings.build();
    const P = this.buildings.places;
    this.parking = new SlotSet([...P.parkSlots, ...P.parkSlots2]);
    this.fuelStation = { stock: 52000, cap: 60000, slots: new SlotSet(P.fuelSlots), slotFor(v) { return this.slots.slotFor(v); },
      dispense: (l, v) => { this.fuelStation.stock -= l; this.fuelStation.slots.free(v); } };
    this.economy = new Economy(this);
    this.mining = new MiningSystem(this);
    this.dispatcher = new Dispatcher(this);
    await step(0.65, 'Выпуск техники на линию…');
    this.spawnFleet(FLEET);
    await step(0.85, 'Загрузка логотипа…');
    try { const { setLogoImage } = await import('../models/ModelKit.js'); const saved = localStorage.getItem('mis_logo'); if (saved) await setLogoImage(saved); else await setLogoImage('assets/logo.jpg').catch(() => {}); } catch (e) {}
    this.bus.on('day', () => this.onDay()); this.bus.on('month', (d) => this.onMonth(d));
    this.bus.on('hour', (d) => this.onHour(d));
    this.lastT = performance.now(); this.fpsAcc = 0; this.fpsN = 0; this.fps = 60;
    await step(1, 'Готово');
  }
  resize() { this.camera.aspect = innerWidth / innerHeight; this.camera.updateProjectionMatrix(); this.renderer.setSize(innerWidth, innerHeight, false); }

  spawnFleet(list) {
    const parkIdx = { n: 0 };
    for (const spec0 of list) {
      const spec = { ...KIND_SPEC[spec0.kind], ...spec0 };
      // техника, поступающая позже по графику, ожидает поставки (тралы, сборка — этап «Поставка техники»)
      if (spec.arrivalDay && spec.arrivalDay >= 1 && !spec.assembled) { this.pending = this.pending || []; this.pending.push(spec); continue; }
      let model;
      switch (spec.kind) {
        case 'haul': model = Models.buildHaulTruck(spec.number); break;
        case 'excavator': model = Models.buildExcavator(spec.number); break;
        case 'dozer': model = Models.buildDozer(spec.number); break;
        case 'grader': model = Models.buildGrader(spec.number); break;
        case 'loader': model = Models.buildLoader(spec.number); break;
        case 'drill': model = Models.buildDrill(spec.number); break;
        case 'forklift': model = Models.buildForklift(spec.number); break;
        default: model = Models.buildRoadTruck(spec.kind, spec.number);
      }
      model.root.traverse(o => { if (o.isMesh) { o.castShadow = o.material !== MAT.logo && !o.material.map; } });
      const v = new Vehicle(this, spec, model); v.kindName = spec.name;
      this.scene.add(v.root); this.vehicles.push(v);
      if (spec.kind === 'excavator') { excavatorBrain(this, v, this.mining.faces[spec.site]); continue; }
      if (spec.kind === 'drill') { const f = this.mining.faces.EX2; v.place(f.E.x - 30 * f.f.z, f.E.z + 30 * f.f.x, 0.4); v.parked = true; v.status = 'idle'; v.statusText = 'Бурение блока'; continue; }
      // размещение на месте базирования
      let pos;
      if (spec.base === 'PARK') pos = this.parking.slotFor(v);
      else { const n = NODES[spec.base]; const off = (parkIdx.n++ % 4) * 7; pos = { x: n.x + 12 + off, z: n.z - 18 }; if (spec.base === 'RMB_YARD') pos = { x: 250 + (parkIdx.n % 5) * 6, z: 170 }; if (spec.base === 'FUEL') pos = { x: 175, z: 52 }; }
      v.place(pos.x, pos.z, Math.PI); v.node = spec.base;
      if (spec.kind === 'haul') haulTruckBrain(this, v);
      else { v.parked = false; v.status = 'idle'; v.statusText = 'На месте базирования'; }
    }
  }
  log(who, text, kind = 'info') {
    const e = { t: this.clock.format(), who, text, kind }; this.logEntries.push(e); if (this.logEntries.length > 300) this.logEntries.shift();
    this.bus.emit('log', e);
  }
  onHour(d) {}
  onDay() {
    // начисление зарплаты (ежедневно, по факту выходов)
    const staff = this.workers.length || 64; const daily = staff * PRICES.wagePerDay;
    this.economy.add('salary', -daily, `Начисление ФОТ за сутки (${staff} чел.)`);
    this.mining.dayOre = 0; this.mining.dayOver = 0;
    this.save();
  }
  onMonth(d) { const r = this.economy.closeMonth(); this.log('Бухгалтерия', 'Закрыт отчётный месяц. Итог: ' + Object.values(r).reduce((a, b) => a + b, 0).toLocaleString('ru') + ' ₸', 'info'); }

  // ---------- главный цикл: фиксированный шаг симуляции + плавная отрисовка ----------
  start() { const loop = () => { requestAnimationFrame(loop); this.frame(); }; loop(); }
  frame() {
    const now = performance.now(); let dt = Math.min(0.1, (now - this.lastT) / 1000); this.lastT = now;
    this.fpsAcc += dt; this.fpsN++; if (this.fpsAcc > 1) { this.fps = this.fpsN / this.fpsAcc; this.fpsAcc = 0; this.fpsN = 0; }
    const simTotal = this.clock.paused ? 0 : dt * this.clock.speed;
    const steps = Math.max(1, Math.ceil(simTotal / 0.05)); const h = simTotal / steps;
    if (simTotal > 0) for (let i = 0; i < steps; i++) this.simStep(h);
    else for (const v of this.vehicles) v.syncMesh(dt);
    this.env.update(simTotal, this.camera);
    this.fx.update(Math.min(dt * Math.max(1, Math.min(this.clock.speed, 5)), 0.2), this.env.wind);
    this.terrain.refresh();
    this.buildings.update(this.camera);
    this.updateFollow(dt);
    this.controls.update();
    this.renderer.render(this.scene, this.camera);
    this.hud?.frame(dt);
  }
  simStep(h) {
    this.clock.advance(h);
    for (const v of this.vehicles) v.update(h);
    this.mining.update(h); this.dispatcher.update(h);
    for (const s of this.systems) s.update(h);
    // пыль за гружёными самосвалами на сухой дороге
    if (Math.random() < h * 3) for (const v of this.vehicles) if (v.kind === 'haul' && Math.abs(v.speed) > 4 && this.env.precip === 0) this.fx.dust(v.x - Math.sin(v.heading) * 6, v.y + 1, v.z - Math.cos(v.heading) * 6, 2, 1);
  }
  // ---------- камера ----------
  follow(entity) { this.following = entity; if (entity) this._followOff = null; }
  updateFollow(dt) {
    const e = this.following; if (!e) return;
    const t = this.controls.target; const tx = e.x, tz = e.z, ty = e.y ?? 0;
    const dx = tx - t.x, dy = ty - t.y, dz = tz - t.z; const k = Math.min(1, dt * 4);
    t.x += dx * k; t.y += dy * k; t.z += dz * k; this.camera.position.x += dx * k; this.camera.position.y += dy * k; this.camera.position.z += dz * k;
  }
  flyTo(x, z, dist = 120) {
    this.following = null; const t = this.controls.target; const y = this.terrain.heightAt(x, z);
    const off = this.camera.position.clone().sub(t).setLength(dist); t.set(x, y, z); this.camera.position.copy(t).add(off);
  }
  pick(clientX, clientY) {
    const rect = this.canvas.getBoundingClientRect(); const m = new THREE.Vector2(((clientX - rect.left) / rect.width) * 2 - 1, -((clientY - rect.top) / rect.height) * 2 + 1);
    const rc = new THREE.Raycaster(); rc.setFromCamera(m, this.camera);
    const objs = [...this.vehicles.map(v => v.root), ...this.workers.filter(w => !w.hidden).map(w => w.root)];
    const hits = rc.intersectObjects(objs, true);
    for (const hit of hits) { let o = hit.object; while (o) { if (o.userData.entity) return o.userData.entity; o = o.parent; } }
    // запасной вариант: ближайший к лучу объект (удобно на телефоне)
    let best = null, bd = 1e9; const ray = rc.ray; const p = new THREE.Vector3();
    for (const v of [...this.vehicles, ...this.workers.filter(w => !w.hidden)]) { p.set(v.x, (v.y || 0) + 2, v.z); const d = ray.distanceToPoint(p); const lim = (v.dims?.len || 2) * 0.8 + 2; if (d < lim && d < bd) { bd = d; best = v; } }
    return best;
  }
  // ---------- сохранение ----------
  save() {
    try {
      const o = { v: 1, clock: this.clock.serialize(), economy: this.economy.serialize(), mining: this.mining.serialize(), env: this.env.serialize(),
        vehicles: this.vehicles.map(v => v.serialize()), terrain: this.terrain.serialize(), log: this.logEntries.slice(-80), systems: Object.fromEntries(this.systems.filter(s => s.key).map(s => [s.key, s.serialize()])) };
      localStorage.setItem(SAVE_KEY, JSON.stringify(o)); this.lastSave = this.clock.format(); return true;
    } catch (e) { console.warn('save failed', e); return false; }
  }
  hasSave() { try { return !!localStorage.getItem(SAVE_KEY); } catch (e) { return false; } }
  loadSave() {
    let o; try { o = JSON.parse(localStorage.getItem(SAVE_KEY)); } catch (e) { return false; } if (!o) return false;
    this.clock.load(o.clock); this.economy.load(o.economy); this.mining.load(o.mining); this.env.load(o.env);
    this.terrain.load(o.terrain); this.terrain.dirty = true; this.terrain.dirtyBox = [-1000, -1000, 1000, 1000];
    for (const s of o.vehicles) { const v = this.vehicles.find(x => x.number === s.id); if (v && v.kind !== 'excavator') { v.load(s); v.updateLoad?.(); } }
    this.logEntries = o.log || [];
    for (const s of this.systems) if (s.key && o.systems?.[s.key]) s.load(o.systems[s.key]);
    return true;
  }
  resetSave() { try { localStorage.removeItem(SAVE_KEY); } catch (e) {} }
}
