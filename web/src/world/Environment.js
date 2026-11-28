import * as THREE from 'three';
import { MAT } from '../models/ModelKit.js';

// Небо, солнце/луна, смена дня и ночи, погода (ясно, облачно, дождь, снег, метель, туман), сезоны.
const SKY_VS = `varying vec3 vW; void main(){ vec4 w = modelMatrix*vec4(position,1.0); vW = w.xyz; gl_Position = projectionMatrix*viewMatrix*w; gl_Position.z = gl_Position.w; }`;
const SKY_FS = `varying vec3 vW; uniform vec3 top; uniform vec3 hor; uniform vec3 sunDir; uniform vec3 sunCol; uniform float stars; uniform vec3 camPos;
float h(vec3 p){ return fract(sin(dot(p, vec3(12.9898,78.233,45.164)))*43758.5453); }
void main(){ vec3 d = normalize(vW - camPos); float y = max(d.y, 0.0);
 vec3 c = mix(hor, top, pow(y, 0.55));
 float s = max(dot(d, sunDir), 0.0); c += sunCol * (pow(s, 600.0) * 3.0 + pow(s, 8.0) * 0.25);
 if (stars > 0.0) { vec3 q = floor(d * 400.0); float st = step(0.9975, h(q)); c += vec3(st) * stars * y; }
 if (d.y < 0.0) c = hor * 0.85;
 gl_FragColor = vec4(c, 1.0); }`;

export const WEATHER_NAMES = { clear: 'Ясно', cloudy: 'Облачно', rain: 'Дождь', snow: 'Снег', blizzard: 'Метель', fog: 'Туман' };

export class Environment {
  constructor(game) {
    this.game = game; const scene = game.scene;
    this.weather = 'clear'; this.weatherTimer = 0; this.temp = -18; this.precip = 0; this.wind = { x: 0.8, z: 0.3 };
    this.skyU = { top: { value: new THREE.Color() }, hor: { value: new THREE.Color() }, sunDir: { value: new THREE.Vector3() }, sunCol: { value: new THREE.Color(1, 0.9, 0.7) }, stars: { value: 0 }, camPos: { value: new THREE.Vector3() } };
    this.sky = new THREE.Mesh(new THREE.SphereGeometry(4000, 24, 12), new THREE.ShaderMaterial({ vertexShader: SKY_VS, fragmentShader: SKY_FS, uniforms: this.skyU, side: THREE.BackSide, depthWrite: false }));
    this.sky.renderOrder = -1; this.sky.frustumCulled = false; scene.add(this.sky);
    this.hemi = new THREE.HemisphereLight(0xbcd4ff, 0x5a4c3c, 0.6); scene.add(this.hemi);
    this.sun = new THREE.DirectionalLight(0xfff2dd, 2.2); this.sun.castShadow = true;
    const q = game.quality;
    this.sun.shadow.mapSize.set(q.shadow, q.shadow); const S = q.shadowRange;
    Object.assign(this.sun.shadow.camera, { left: -S, right: S, top: S, bottom: -S, near: 10, far: 1200 });
    this.sun.shadow.bias = -0.0006; this.sun.shadow.normalBias = 0.6;
    scene.add(this.sun); scene.add(this.sun.target);
    scene.fog = new THREE.Fog(0xc8d2dc, 400, 1800);
    // облака — плоские скопления, медленно плывут по ветру
    this.clouds = new THREE.Group(); const cm = new THREE.MeshLambertMaterial({ color: 0xffffff, transparent: true, opacity: 0.85, depthWrite: false, fog: false });
    const cg = new THREE.SphereGeometry(1, 10, 6);
    for (let i = 0; i < 26; i++) { const c = new THREE.Group(); for (let j = 0; j < 5; j++) { const m = new THREE.Mesh(cg, cm); m.scale.set(60 + Math.random() * 60, 14 + Math.random() * 10, 40 + Math.random() * 40); m.position.set((Math.random() - 0.5) * 120, Math.random() * 10, (Math.random() - 0.5) * 70); c.add(m); } c.position.set((Math.random() - 0.5) * 3000, 420 + Math.random() * 120, (Math.random() - 0.5) * 3000); this.clouds.add(c); }
    this.cloudMat = cm; scene.add(this.clouds);
    // осадки — частицы вокруг камеры
    const N = q.precip; const pg = new THREE.BufferGeometry(); this.pp = new Float32Array(N * 3);
    for (let i = 0; i < N; i++) { this.pp[i * 3] = (Math.random() - 0.5) * 160; this.pp[i * 3 + 1] = Math.random() * 80; this.pp[i * 3 + 2] = (Math.random() - 0.5) * 160; }
    pg.setAttribute('position', new THREE.BufferAttribute(this.pp, 3).setUsage(THREE.DynamicDrawUsage));
    this.precipMat = new THREE.PointsMaterial({ color: 0xffffff, size: 0.35, transparent: true, opacity: 0.8, depthWrite: false });
    this.precipPts = new THREE.Points(pg, this.precipMat); this.precipPts.frustumCulled = false; this.precipPts.visible = false; scene.add(this.precipPts);
    this.nightLights = []; // прожекторы осветительных мачт (ограниченное число реальных источников)
    this.snowCover = 0.85; this._snowApplied = -1;
    this.setWeather('clear');
  }
  setWeather(w) {
    this.weather = w; this.weatherTimer = 600 + Math.random() * 1800; // 1.5–6 игровых часов
    const snow = w === 'snow' || w === 'blizzard';
    this.precipPts.visible = w === 'rain' || snow;
    this.precipMat.size = w === 'rain' ? 0.12 : 0.35; this.precipMat.color.set(w === 'rain' ? 0x9fb4c8 : 0xffffff);
    this.precip = { rain: 1, snow: 0.6, blizzard: 1 }[w] || 0;
    this.game.fx && (this.game.fx.wet = this.precip > 0 ? 1 : (this.game.env?.snowCover > 0.5 ? 0.6 : 0));
    this.game.bus?.emit('weather', w);
  }
  pickWeather() {
    const s = this.game.clock.season; const r = Math.random();
    if (s === 'winter') return r < 0.35 ? 'clear' : r < 0.65 ? 'cloudy' : r < 0.85 ? 'snow' : r < 0.94 ? 'blizzard' : 'fog';
    if (s === 'summer') return r < 0.55 ? 'clear' : r < 0.8 ? 'cloudy' : r < 0.95 ? 'rain' : 'fog';
    return r < 0.35 ? 'clear' : r < 0.6 ? 'cloudy' : r < 0.85 ? 'rain' : r < 0.92 ? 'snow' : 'fog';
  }
  update(dt, camera) {
    const clock = this.game.clock; const h = clock.hourF; const date = clock.date();
    this.weatherTimer -= dt; if (this.weatherTimer <= 0) this.setWeather(this.pickWeather());
    // температура по сезону и времени суток
    const baseT = [-22, -20, -10, 0, 9, 17, 20, 17, 9, 0, -10, -18][date.month];
    this.temp = baseT + Math.sin((h - 9) / 24 * Math.PI * 2) * 5;
    // солнце: северные широты, короткий зимний день
    const dayLen = [7, 9, 11.5, 14, 16.5, 18, 17.5, 15.5, 13, 10.5, 8, 6.5][date.month];
    const noon = 13; const ang = (h - noon) / dayLen * Math.PI; // -π/2..π/2 — светлое время
    const elev = Math.cos(Math.min(Math.PI, Math.abs(ang))) * (date.month >= 4 && date.month <= 8 ? 0.85 : 0.45) - 0.1;
    const sunDir = new THREE.Vector3(Math.sin(ang) * 0.9, elev, -Math.cos(ang) * 0.5 + 0.35).normalize();
    const day = THREE.MathUtils.smoothstep(sunDir.y, -0.12, 0.18);
    this.daylight = day;
    const cloudy = { clear: 0, cloudy: 0.55, rain: 0.8, snow: 0.7, blizzard: 0.95, fog: 0.75 }[this.weather];
    const target = camera.userData.target || new THREE.Vector3();
    this.sun.position.copy(target).addScaledVector(sunDir, 600); this.sun.target.position.copy(target);
    this.sun.intensity = day * 2.6 * (1 - cloudy * 0.7) + 0.05;
    this.sun.color.setHSL(0.09, 0.6, 0.55 + 0.4 * THREE.MathUtils.smoothstep(sunDir.y, 0, 0.4));
    this.hemi.intensity = 0.35 + day * 0.6 + cloudy * 0.15 * day;
    // небо
    const top = new THREE.Color().setHSL(0.6, 0.55 * (1 - cloudy), 0.04 + 0.42 * day);
    const hor = new THREE.Color().setHSL(0.58, 0.3 * (1 - cloudy), 0.08 + 0.62 * day);
    const dusk = Math.max(0, 1 - Math.abs(sunDir.y) * 6) * (1 - cloudy);
    hor.lerp(new THREE.Color(1.0, 0.55, 0.3), dusk * 0.6);
    if (cloudy > 0.5) { top.lerp(new THREE.Color().setHSL(0, 0, 0.05 + 0.55 * day), cloudy * 0.8); hor.lerp(new THREE.Color().setHSL(0, 0, 0.07 + 0.65 * day), cloudy * 0.8); }
    this.skyU.top.value.copy(top); this.skyU.hor.value.copy(hor); this.skyU.sunDir.value.copy(sunDir);
    this.skyU.stars.value = (1 - day) * (1 - cloudy); this.skyU.camPos.value.copy(camera.position);
    this.sky.position.copy(camera.position);
    // туман
    const fogFar = this.weather === 'fog' ? 260 : this.weather === 'blizzard' ? 220 : this.weather === 'snow' ? 700 : this.weather === 'rain' ? 900 : 2000;
    this.game.scene.fog.color.copy(hor); this.game.scene.fog.far += (fogFar - this.game.scene.fog.far) * Math.min(1, dt * 0.2); this.game.scene.fog.near = this.game.scene.fog.far * 0.2;
    this.cloudMat.opacity = 0.5 + cloudy * 0.45; this.cloudMat.color.setHSL(0, 0, 0.3 + 0.7 * day * (1 - cloudy * 0.4));
    for (const c of this.clouds.children) { c.position.x += this.wind.x * dt * 3; c.position.z += this.wind.z * dt * 3; if (c.position.x > 1600) c.position.x -= 3200; if (c.position.z > 1600) c.position.z -= 3200; }
    // ночное освещение: фары, окна, прожекторы
    const night = 1 - day; const lit = night > 0.35 || this.weather === 'fog' || this.weather === 'blizzard';
    MAT.lightOn.emissiveIntensity = lit ? 2.2 : 0.0; MAT.tailLight.emissiveIntensity = lit ? 1.4 : 0.15;
    MAT.windowLit.emissiveIntensity = night > 0.3 ? 1.1 : 0.0;
    MAT.beacon.emissiveIntensity = 0.4 + Math.max(0, Math.sin(performance.now() * 0.012)) * 1.6;
    for (const L of this.nightLights) L.intensity = night > 0.3 ? L.userData.max * Math.min(1, (night - 0.3) * 3) : 0;
    this.game.fx.uniforms.light.value.setScalar(0.25 + day * 0.75);
    // осадки
    if (this.precipPts.visible) {
      const p = this.pp; const fall = this.weather === 'rain' ? 22 : this.weather === 'blizzard' ? 6 : 3; const wx = this.weather === 'blizzard' ? 9 : this.wind.x * 1.5;
      const cx = camera.position.x, cy = camera.position.y, cz = camera.position.z;
      for (let i = 0; i < p.length; i += 3) {
        p[i] += wx * dt; p[i + 1] -= fall * dt; p[i + 2] += this.wind.z * dt;
        if (p[i + 1] < cy - 40) { p[i + 1] += 80; }
        if (p[i] - cx > 80) p[i] -= 160; if (p[i] - cx < -80) p[i] += 160; if (p[i + 2] - cz > 80) p[i + 2] -= 160; if (p[i + 2] - cz < -80) p[i + 2] += 160;
        if (p[i + 1] > cy + 40) p[i + 1] -= 80;
      }
      this.precipPts.geometry.attributes.position.needsUpdate = true;
    }
    // снежный покров: накопление при снегопаде, таяние при плюсовой температуре
    if (this.weather === 'snow' || this.weather === 'blizzard') this.snowCover = Math.min(1, this.snowCover + dt * 0.0006);
    else if (this.temp > 1) this.snowCover = Math.max(0, this.snowCover - dt * 0.0002 * this.temp);
    if (Math.abs(this.snowCover - this._snowApplied) > 0.04) { this._snowApplied = this.snowCover; this.game.terrain.setSeason(this.snowCover); }
  }
  serialize() { return { weather: this.weather, snowCover: this.snowCover }; }
  load(o) { this.setWeather(o.weather); this.snowCover = o.snowCover; }
}
