import * as THREE from 'three';
import { NODES, EDGES, WORLD } from './Layout.js';

// Дорожная сеть: граф узлов и рёбер, поиск маршрута (A*), полосы движения (правостороннее движение),
// блокировка перекрёстков, состояние дорожного полотна по участкам.
export class RoadNetwork {
  constructor() {
    this.nodes = {}; this.edges = []; this.adj = {};
    for (const [id, n] of Object.entries(NODES)) { this.nodes[id] = { id, x: n.x, y: n.y ?? 0, z: n.z, lock: null, lockT: 0 }; this.adj[id] = []; }
    for (const [a, b, w, type, mid] of EDGES) {
      const A = this.nodes[a], B = this.nodes[b];
      let pts = [{ x: A.x, y: A.y, z: A.z }];
      if (mid) for (const p of mid) pts.push({ x: p.x, y: p.y, z: p.z });
      pts.push({ x: B.x, y: B.y, z: B.z });
      pts = pts.filter((p, i) => i === 0 || Math.hypot(p.x - pts[i - 1].x, p.z - pts[i - 1].z) > 1.5 || i === pts.length - 1);
      // если промежуточные концевые точки совпали с узлами — убираем дубли
      const cleaned = [pts[0]]; for (let i = 1; i < pts.length; i++) { const p = pts[i], q = cleaned[cleaned.length - 1]; if (Math.hypot(p.x - q.x, p.z - q.z) > 1.5) cleaned.push(p); else if (i === pts.length - 1) cleaned[cleaned.length - 1] = p; }
      // подразбиваем длинные прямые для корректного рельефа и состояния покрытия
      const dense = [cleaned[0]];
      for (let i = 1; i < cleaned.length; i++) {
        const p = cleaned[i - 1], q = cleaned[i]; const L = Math.hypot(q.x - p.x, q.z - p.z); const k = Math.max(1, Math.ceil(L / 12));
        for (let s = 1; s <= k; s++) dense.push({ x: p.x + (q.x - p.x) * s / k, y: p.y + (q.y - p.y) * s / k, z: p.z + (q.z - p.z) * s / k });
      }
      let len = 0; for (let i = 1; i < dense.length; i++) len += Math.hypot(dense[i].x - dense[i - 1].x, dense[i].z - dense[i - 1].z);
      const e = { id: this.edges.length, a, b, w, type, pts: dense, len,
        // состояние покрытия по сегментам: 1 — идеально, 0 — разбитая дорога
        cond: new Float32Array(dense.length).fill(1) };
      this.edges.push(e);
      this.adj[a].push({ to: b, e, rev: false }); this.adj[b].push({ to: a, e, rev: true });
    }
    for (const id in this.nodes) this.nodes[id].degree = this.adj[id].length;
  }
  laneOffset(e) { return e.type === 'haul' ? e.w * 0.24 : e.w * 0.25; }

  findPath(from, to) {
    if (from === to) return [from];
    const open = new Set([from]); const g = { [from]: 0 }; const f = { [from]: 0 }; const came = {};
    const H = (id) => Math.hypot(this.nodes[id].x - this.nodes[to].x, this.nodes[id].z - this.nodes[to].z);
    while (open.size) {
      let cur = null, best = Infinity; for (const id of open) if (f[id] < best) { best = f[id]; cur = id; }
      if (cur === to) { const path = [cur]; while (came[cur]) { cur = came[cur]; path.unshift(cur); } return path; }
      open.delete(cur);
      for (const { to: nb, e } of this.adj[cur]) {
        const cost = g[cur] + e.len * (e.blocked ? 50 : 1);
        if (g[nb] === undefined || cost < g[nb]) { g[nb] = cost; f[nb] = cost + H(nb); came[nb] = cur; open.add(nb); }
      }
    }
    return null;
  }
  edgeBetween(a, b) { const r = this.adj[a].find(x => x.to === b); return r || null; }
  nearestNode(x, z, filter) {
    let best = null, bd = Infinity; for (const id in this.nodes) { if (filter && !filter(id)) continue; const n = this.nodes[id]; const d = Math.hypot(n.x - x, n.z - z); if (d < bd) { bd = d; best = id; } } return best;
  }
  // Точки маршрута со смещением в правую полосу. Каждая точка помечена узлом-перекрёстком, если рядом.
  buildRoute(nodePath) {
    const out = [];
    for (let k = 0; k < nodePath.length - 1; k++) {
      const r = this.edgeBetween(nodePath[k], nodePath[k + 1]); if (!r) continue;
      const pts = r.rev ? r.e.pts.slice().reverse() : r.e.pts; const off = this.laneOffset(r.e);
      for (let i = 0; i < pts.length; i++) {
        if (k > 0 && i === 0) continue;
        const p = pts[i], q = pts[Math.min(i + 1, pts.length - 1)], o = pts[Math.max(i - 1, 0)];
        let dx = q.x - o.x, dz = q.z - o.z; const L = Math.hypot(dx, dz) || 1; dx /= L; dz /= L;
        // правая сторона при движении по направлению (dx,dz): (-dz, dx)
        const segIdx = r.rev ? r.e.pts.length - 1 - i : i;
        out.push({ x: p.x - dz * off, y: p.y, z: p.z + dx * off, edge: r.e, seg: segIdx, node: (i === pts.length - 1) ? nodePath[k + 1] : (i === 0 ? nodePath[k] : null) });
      }
    }
    return out;
  }
  stampTerrain(terrain) {
    for (const e of this.edges) {
      for (let i = 1; i < e.pts.length; i++) {
        const p = e.pts[i - 1], q = e.pts[i]; const L = Math.hypot(q.x - p.x, q.z - p.z); const steps = Math.ceil(L / 2);
        for (let s = 0; s <= steps; s++) {
          const t = s / steps; const x = p.x + (q.x - p.x) * t, z = p.z + (q.z - p.z) * t;
          const inPit = terrain.zoneAt(x, z) === 1 || terrain.zoneAt(x, z) === 5;
          const y = inPit || e.type === 'haul' ? p.y + (q.y - p.y) * t : (p.y + (q.y - p.y) * t + terrain.heightAt(x, z) * 0.0);
          this._stampDisc(terrain, x, z, e.w / 2 + 2, y, 10);
        }
      }
    }
    for (const id in this.nodes) { const n = this.nodes[id]; this._stampDisc(terrain, n.x, n.z, 16, n.y, 8); }
  }
  _stampDisc(terrain, cx, cz, rad, y, blend) {
    const r = terrain.res, nn = terrain.n, W = WORLD.min;
    const R = rad + blend;
    const i0 = Math.max(0, Math.floor((cx - R - W) / r)), i1 = Math.min(nn - 1, Math.ceil((cx + R - W) / r));
    const j0 = Math.max(0, Math.floor((cz - R - W) / r)), j1 = Math.min(nn - 1, Math.ceil((cz + R - W) / r));
    for (let j = j0; j <= j1; j++) for (let i = i0; i <= i1; i++) {
      const x = W + i * r, z = W + j * r; const d = Math.hypot(x - cx, z - cz); if (d > R) continue;
      const k = terrain.idx(i, j);
      if (d <= rad) { terrain.h[k] = y; if (terrain.zone[k] !== 1) terrain.zone[k] = 3; }
      else { const t = 1 - (d - rad) / blend; const w = t * t * (3 - 2 * t); terrain.h[k] = terrain.h[k] * (1 - w) + y * w; }
    }
  }
  // Визуальные ленты дорог
  createMeshes(terrain) {
    const group = new THREE.Group(); group.name = 'roads';
    const mats = {
      haul: new THREE.MeshStandardMaterial({ color: 0x6f6458, roughness: 1, polygonOffset: true, polygonOffsetFactor: -4, polygonOffsetUnits: -4, vertexColors: true, side: THREE.DoubleSide }),
      main: new THREE.MeshStandardMaterial({ color: 0x4a4c50, roughness: 0.9, polygonOffset: true, polygonOffsetFactor: -4, polygonOffsetUnits: -4, vertexColors: true, side: THREE.DoubleSide }),
    };
    mats.service = mats.haul; mats.yard = mats.main;
    this.roadMats = mats;
    for (const e of this.edges) {
      const pos = [], col = [], idx = []; const hw = e.w / 2;
      for (let i = 0; i < e.pts.length; i++) {
        const p = e.pts[i], q = e.pts[Math.min(i + 1, e.pts.length - 1)], o = e.pts[Math.max(i - 1, 0)];
        let dx = q.x - o.x, dz = q.z - o.z; const L = Math.hypot(dx, dz) || 1; dx /= L; dz /= L;
        for (const s of [-1, 1]) {
          const x = p.x - dz * hw * s, z = p.z + dx * hw * s;
          pos.push(x, terrain.heightAt(x, z) + 0.12, z); col.push(1, 1, 1);
        }
        if (i > 0) { const a = (i - 1) * 2; idx.push(a, a + 2, a + 1, a + 1, a + 2, a + 3); }
      }
      const g = new THREE.BufferGeometry();
      g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
      g.setAttribute('color', new THREE.Float32BufferAttribute(col, 3));
      g.setIndex(idx); g.computeVertexNormals();
      const m = new THREE.Mesh(g, mats[e.type]); m.receiveShadow = true; e.mesh = m; group.add(m);
      // разметка на основных дорогах
      if (e.type === 'main') this._addCenterLine(group, e, terrain);
      // обочинные валы на технологических дорогах карьера
      if (e.type === 'haul') this._addBerms(group, e, terrain);
    }
    return group;
  }
  _addCenterLine(group, e, terrain) {
    const mat = new THREE.MeshBasicMaterial({ color: 0xeeeeee }); const geo = new THREE.PlaneGeometry(0.25, 3); geo.rotateX(-Math.PI / 2);
    const inst = []; let acc = 0;
    for (let i = 1; i < e.pts.length; i++) {
      const p = e.pts[i - 1], q = e.pts[i]; const L = Math.hypot(q.x - p.x, q.z - p.z); const ang = Math.atan2(q.x - p.x, q.z - p.z);
      for (let s = acc; s < L; s += 7) { const t = s / L; const x = p.x + (q.x - p.x) * t, z = p.z + (q.z - p.z) * t; inst.push([x, terrain.heightAt(x, z) + 0.16, z, ang]); }
      acc = 0;
    }
    const im = new THREE.InstancedMesh(geo, mat, inst.length); const M = new THREE.Matrix4(), Q = new THREE.Quaternion(), U = new THREE.Vector3(0, 1, 0);
    inst.forEach((a, k) => { Q.setFromAxisAngle(U, a[3]); M.compose(new THREE.Vector3(a[0], a[1], a[2]), Q, new THREE.Vector3(1, 1, 1)); im.setMatrixAt(k, M); });
    group.add(im);
  }
  _addBerms(group, e, terrain) {
    // предохранительный вал вдоль бровки — визуально как цепочка невысоких насыпей
    const geo = new THREE.CylinderGeometry(0.6, 1.6, 1.3, 6); const mat = new THREE.MeshStandardMaterial({ color: 0x7a6d5c, roughness: 1 });
    const inst = [];
    for (let i = 1; i < e.pts.length; i++) {
      const p = e.pts[i - 1], q = e.pts[i]; const L = Math.hypot(q.x - p.x, q.z - p.z); let dx = (q.x - p.x) / L, dz = (q.z - p.z) / L;
      for (let s = 0; s < L; s += 3) {
        const t = s / L; const cx = p.x + (q.x - p.x) * t, cz = p.z + (q.z - p.z) * t;
        for (const side of [-1, 1]) {
          const x = cx - dz * (e.w / 2 + 1.2) * side, z = cz + dx * (e.w / 2 + 1.2) * side;
          if (terrain.zoneAt(x, z) !== 1) continue; // только в карьере
          inst.push([x, terrain.heightAt(x, z) + 0.4, z]);
        }
      }
    }
    if (!inst.length) return;
    const im = new THREE.InstancedMesh(geo, mat, inst.length); const M = new THREE.Matrix4();
    inst.forEach((a, k) => { M.makeTranslation(a[0], a[1], a[2]); im.setMatrixAt(k, M); }); im.receiveShadow = true;
    group.add(im);
  }
  // окраска сегментов по состоянию покрытия (просыпи, колейность, грязь, снег)
  updateConditionColors(e, season) {
    if (!e.mesh) return; const col = e.mesh.geometry.attributes.color;
    for (let i = 0; i < e.pts.length; i++) {
      const c = e.cond[i]; const snow = e.snow ? e.snow[i] : 0; const mud = e.mud ? e.mud[i] : 0;
      let r = 0.75 + 0.25 * c, g = 0.72 + 0.28 * c, b = 0.7 + 0.3 * c;
      r = r * (1 - mud * 0.45); g = g * (1 - mud * 0.5); b = b * (1 - mud * 0.55);
      r += (1.35 - r) * snow; g += (1.38 - g) * snow; b += (1.45 - b) * snow;
      for (const s of [0, 1]) col.setXYZ(i * 2 + s, r, g, b);
    }
    col.needsUpdate = true;
  }
  // Перекрёстки: одновременно в зоне узла может находиться только одна машина
  tryLock(nodeId, v) {
    const n = this.nodes[nodeId]; if (!n || n.degree < 3) return true;
    if (!n.lock || n.lock === v || n.lock.removed) { n.lock = v; return true; }
    return false;
  }
  release(nodeId, v) { const n = this.nodes[nodeId]; if (n && n.lock === v) n.lock = null; }
}
