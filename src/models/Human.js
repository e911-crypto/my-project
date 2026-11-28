import * as THREE from 'three';
import { Kit, MAT } from './ModelKit.js';

// Модель работника в спецодежде с каской и светоотражающим жилетом.
// Анимации: walk, idle, work (ключ/молоток), weld (сварка), carry (несёт груз), drive (в кабине), throw (бросок в ковш)
const ROLE_LOOK = {
  dispatcher: { suit: MAT.white, helmet: MAT.helmetW },
  engineer: { suit: MAT.white, helmet: MAT.helmetW },
  mechanic: { suit: MAT.workwear, helmet: MAT.helmetO },
  welder: { suit: MAT.khaki, helmet: MAT.helmetO },
  electrician: { suit: MAT.workwear, helmet: MAT.helmetW },
  tire: { suit: MAT.workwear, helmet: MAT.helmetO },
  crane: { suit: MAT.workwear, helmet: MAT.red },
  storekeeper: { suit: MAT.green, helmet: MAT.helmetO },
  driver: { suit: MAT.workwear, helmet: MAT.helmetO },
  operator: { suit: MAT.workwear, helmet: MAT.helmetO },
  worker: { suit: MAT.workwear, helmet: MAT.helmetO },
  service: { suit: MAT.workwear, helmet: MAT.blue },
};
const limbGeo = { arm: new THREE.BoxGeometry(0.13, 0.62, 0.13), leg: new THREE.BoxGeometry(0.17, 0.82, 0.17) };
limbGeo.arm.translate(0, -0.29, 0); limbGeo.leg.translate(0, -0.41, 0);

export function buildHuman(role = 'worker') {
  const look = ROLE_LOOK[role] || ROLE_LOOK.worker;
  const root = new THREE.Group();
  const body = new THREE.Group(); body.position.y = 0.9; root.add(body);
  const k = new Kit();
  k.box(look.suit, 0.44, 0.62, 0.26, 0, 0.32, 0);
  k.box(MAT.hiviz, 0.46, 0.4, 0.28, 0, 0.38, 0);
  k.box(MAT.reflect, 0.47, 0.05, 0.29, 0, 0.3, 0); k.box(MAT.reflect, 0.47, 0.05, 0.29, 0, 0.45, 0);
  k.box(MAT.skin, 0.2, 0.22, 0.2, 0, 0.78, 0);
  k.sph(look.helmet, 0.14, 0, 0.9, 0, 8);
  k.box(look.helmet, 0.3, 0.03, 0.32, 0, 0.86, 0.03);
  k.logo(0.16, 0.08, 0, 0.46, -0.145, Math.PI); // логотип на спине
  k.build(body, { cast: true, receive: false });
  const mk = (geo, mat, x, y, parent) => { const g = new THREE.Group(); g.position.set(x, y, 0); const m = new THREE.Mesh(geo, mat); m.castShadow = true; g.add(m); parent.add(g); return g; };
  const armL = mk(limbGeo.arm, look.suit, -0.29, 0.6, body), armR = mk(limbGeo.arm, look.suit, 0.29, 0.6, body);
  const legL = mk(limbGeo.leg, MAT.workwear, -0.11, 0.9, root), legR = mk(limbGeo.leg, MAT.workwear, 0.11, 0.9, root);
  // инструмент в правой руке
  const tool = new THREE.Group(); tool.position.set(0, -0.6, 0.05); armR.add(tool);
  const tools = {
    wrench: new THREE.Mesh(new THREE.BoxGeometry(0.05, 0.04, 0.35), MAT.steelLight),
    hammer: (() => { const g = new THREE.Group(); const h = new THREE.Mesh(new THREE.BoxGeometry(0.04, 0.04, 0.4), MAT.wood); h.position.z = 0.15; const hd = new THREE.Mesh(new THREE.BoxGeometry(0.12, 0.08, 0.08), MAT.steel); hd.position.z = 0.35; g.add(h, hd); return g; })(),
    welder: (() => { const g = new THREE.Group(); const t = new THREE.Mesh(new THREE.BoxGeometry(0.05, 0.05, 0.3), MAT.steel); t.position.z = 0.12; g.add(t); return g; })(),
    tablet: new THREE.Mesh(new THREE.BoxGeometry(0.2, 0.03, 0.28), MAT.darkGrey),
  };
  for (const t of Object.values(tools)) { t.visible = false; tool.add(t); }
  // сварочная маска
  const mask = new THREE.Mesh(new THREE.BoxGeometry(0.24, 0.24, 0.05), MAT.darkGrey); mask.position.set(0, 0.8, 0.14); mask.visible = false; body.add(mask);
  // точка крепления переносимого груза
  const carry = new THREE.Group(); carry.position.set(0, 0.25, 0.42); body.add(carry);
  return { root, body, armL, armR, legL, legR, tools, mask, carry, phase: Math.random() * 6 };
}

export function animateHuman(h, anim, dt, speed = 1) {
  h.phase += dt * (anim === 'walk' || anim === 'carry' ? 7 * speed : 4);
  const s = Math.sin(h.phase);
  for (const t of Object.values(h.tools)) t.visible = false;
  h.mask.visible = false; h.body.rotation.x = 0; h.body.position.y = 0.9;
  if (anim === 'walk' || anim === 'carry') {
    h.legL.rotation.x = s * 0.6; h.legR.rotation.x = -s * 0.6;
    if (anim === 'carry') { h.armL.rotation.x = -1.2; h.armR.rotation.x = -1.2; h.armL.rotation.z = 0.15; h.armR.rotation.z = -0.15; }
    else { h.armL.rotation.x = -s * 0.5; h.armR.rotation.x = s * 0.5; h.armL.rotation.z = 0; h.armR.rotation.z = 0; }
    h.body.position.y = 0.9 + Math.abs(Math.cos(h.phase)) * 0.04;
  } else if (anim === 'work' || anim === 'hammer') {
    h.legL.rotation.x = 0.2; h.legR.rotation.x = -0.1;
    h.body.rotation.x = 0.25;
    h.armR.rotation.x = -1.3 + Math.sin(h.phase * 2.2) * 0.45; h.armL.rotation.x = -0.9;
    (anim === 'hammer' ? h.tools.hammer : h.tools.wrench).visible = true;
  } else if (anim === 'kneel') {
    h.legL.rotation.x = -1.5; h.legR.rotation.x = 0.3; h.body.position.y = 0.55; h.body.rotation.x = 0.3;
    h.armR.rotation.x = -1.0 + Math.sin(h.phase * 2.0) * 0.3; h.armL.rotation.x = -0.8; h.tools.wrench.visible = true;
  } else if (anim === 'weld') {
    h.legL.rotation.x = 0.1; h.legR.rotation.x = 0.1; h.body.rotation.x = 0.3;
    h.armR.rotation.x = -1.1 + Math.sin(h.phase * 5) * 0.05; h.armL.rotation.x = -1.0; h.tools.welder.visible = true; h.mask.visible = true;
  } else if (anim === 'throw') {
    const t = (Math.sin(h.phase * 1.5) + 1) / 2; h.armL.rotation.x = -0.5 - t * 2.2; h.armR.rotation.x = -0.5 - t * 2.2; h.legL.rotation.x = 0; h.legR.rotation.x = 0;
  } else if (anim === 'inspect') {
    h.armR.rotation.x = -0.9; h.armL.rotation.x = -0.9; h.tools.tablet.visible = true; h.legL.rotation.x = 0; h.legR.rotation.x = 0;
  } else if (anim === 'signal') {
    h.armR.rotation.x = -2.6 + Math.sin(h.phase * 2) * 0.4; h.armL.rotation.x = 0; h.legL.rotation.x = 0; h.legR.rotation.x = 0;
  } else { // idle
    h.legL.rotation.x = 0; h.legR.rotation.x = 0; h.armL.rotation.x = Math.sin(h.phase * 0.3) * 0.05; h.armR.rotation.x = -Math.sin(h.phase * 0.3) * 0.05; h.armL.rotation.z = 0; h.armR.rotation.z = 0;
  }
}
