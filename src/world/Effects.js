import * as THREE from 'three';

// Частицы пыли/дыма/выхлопа: единый пул (одна отрисовка), без выделения памяти в кадре.
const VS = `
attribute float size; attribute float alpha; attribute vec3 tint;
varying float vA; varying vec3 vT;
void main(){ vA = alpha; vT = tint; vec4 mv = modelViewMatrix * vec4(position,1.0); gl_PointSize = size * (420.0 / -mv.z); gl_Position = projectionMatrix * mv; }`;
const FS = `
varying float vA; varying vec3 vT; uniform vec3 light;
void main(){ vec2 c = gl_PointCoord - 0.5; float d = length(c); if(d>0.5) discard; float a = vA * smoothstep(0.5, 0.1, d); gl_FragColor = vec4(vT*light, a); }`;

export class Effects {
  constructor(scene, max = 2500) {
    this.max = max; this.n = 0;
    this.pos = new Float32Array(max * 3); this.vel = new Float32Array(max * 3); this.life = new Float32Array(max); this.age = new Float32Array(max);
    this.size = new Float32Array(max); this.size0 = new Float32Array(max); this.alpha = new Float32Array(max); this.a0 = new Float32Array(max); this.tint = new Float32Array(max * 3);
    this.grow = new Float32Array(max);
    const g = new THREE.BufferGeometry();
    g.setAttribute('position', new THREE.BufferAttribute(this.pos, 3).setUsage(THREE.DynamicDrawUsage));
    g.setAttribute('size', new THREE.BufferAttribute(this.size, 1).setUsage(THREE.DynamicDrawUsage));
    g.setAttribute('alpha', new THREE.BufferAttribute(this.alpha, 1).setUsage(THREE.DynamicDrawUsage));
    g.setAttribute('tint', new THREE.BufferAttribute(this.tint, 3).setUsage(THREE.DynamicDrawUsage));
    this.uniforms = { light: { value: new THREE.Color(1, 1, 1) } };
    const m = new THREE.ShaderMaterial({ vertexShader: VS, fragmentShader: FS, transparent: true, depthWrite: false, uniforms: this.uniforms });
    this.points = new THREE.Points(g, m); this.points.frustumCulled = false; this.geo = g; scene.add(this.points);
    this.wet = 0; // при дожде/снеге пыль меньше
    this.rockPool = [];
  }
  emit(x, y, z, vx, vy, vz, life, size, alpha, r, g, b, grow = 1.5) {
    let i = this.n < this.max ? this.n++ : (this._ring = ((this._ring || 0) + 1) % this.max);
    this.pos[i * 3] = x; this.pos[i * 3 + 1] = y; this.pos[i * 3 + 2] = z;
    this.vel[i * 3] = vx; this.vel[i * 3 + 1] = vy; this.vel[i * 3 + 2] = vz;
    this.life[i] = life; this.age[i] = 0; this.size0[i] = size; this.a0[i] = alpha; this.grow[i] = grow;
    this.tint[i * 3] = r; this.tint[i * 3 + 1] = g; this.tint[i * 3 + 2] = b;
  }
  dust(x, y, z, count = 10, spread = 1) {
    const k = 1 - this.wet * 0.8; count = Math.ceil(count * k); if (count <= 0) return;
    for (let i = 0; i < count; i++) this.emit(x + (Math.random() - 0.5) * 4 * spread, y + Math.random() * 2, z + (Math.random() - 0.5) * 4 * spread,
      (Math.random() - 0.5) * 2 * spread, 0.5 + Math.random() * 1.2, (Math.random() - 0.5) * 2 * spread, 4 + Math.random() * 5, 3 + Math.random() * 3 * spread, 0.45, 0.68, 0.6, 0.5, 2.5);
  }
  exhaust(x, y, z) { this.emit(x, y, z, (Math.random() - 0.5) * 0.3, 1.5, (Math.random() - 0.5) * 0.3, 2.5, 0.8, 0.35, 0.25, 0.25, 0.27, 2.5); }
  spark(x, y, z) { for (let i = 0; i < 3; i++) this.emit(x, y, z, (Math.random() - 0.5) * 3, Math.random() * 2.5, (Math.random() - 0.5) * 3, 0.35, 0.25, 1, 3, 2.4, 1.2, 0); }
  steam(x, y, z) { this.emit(x, y, z, (Math.random() - 0.5) * 0.3, 0.8, (Math.random() - 0.5) * 0.3, 4, 1.5, 0.3, 0.95, 0.95, 0.95, 2); }
  update(dt, wind = { x: 0.6, z: 0.2 }) {
    const n = this.n;
    for (let i = 0; i < n; i++) {
      if (this.age[i] >= this.life[i]) { this.alpha[i] = 0; continue; }
      this.age[i] += dt; const t = this.age[i] / this.life[i];
      const j = i * 3;
      this.vel[j] += (wind.x - this.vel[j]) * dt * 0.3; this.vel[j + 2] += (wind.z - this.vel[j + 2]) * dt * 0.3;
      this.vel[j + 1] *= 1 - dt * 0.4;
      if (this.grow[i] === 0) this.vel[j + 1] -= 9.8 * dt; // искры падают
      this.pos[j] += this.vel[j] * dt; this.pos[j + 1] += this.vel[j + 1] * dt; this.pos[j + 2] += this.vel[j + 2] * dt;
      this.size[i] = this.size0[i] * (1 + t * this.grow[i]);
      this.alpha[i] = this.a0[i] * (t < 0.1 ? t / 0.1 : 1 - (t - 0.1) / 0.9);
    }
    // уплотнение массива: удаляем умершие с конца
    while (this.n > 0 && this.age[this.n - 1] >= this.life[this.n - 1]) this.n--;
    this.geo.setDrawRange(0, this.n);
    for (const k of ['position', 'size', 'alpha', 'tint']) this.geo.attributes[k].needsUpdate = true;
  }
}
