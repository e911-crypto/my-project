// Генеральный план предприятия: координаты участков, узлы и рёбра дорожной сети.
// Ось X — восток, ось Z — юг. Единицы — метры.
export const WORLD = { min: -1000, max: 1000 };

// Карьер: вытянутый неровный контур, 8 уступов по 12 м (глубина ~96 м)
export const PIT = { cx: -420, cz: -180, rx: 420, rz: 230, benchH: 12, benches: 8, floorE: 0.28 };
export const PIT_BOX = { x0: -880, x1: 40, z0: -450, z1: 90 }; // область детальной сетки рельефа (2 м)
const DEPTH = PIT.benchH * PIT.benches;
const SPAN = 5.0; // угол разворота спирального съезда, рад

// Главный спиральный съезд: t∈[0..1] от бровки до дна
export function rampPoint(t) {
  const th = -t * SPAN, e = 1 - (1 - PIT.floorE) * t;
  return { x: PIT.cx + e * PIT.rx * Math.cos(th), z: PIT.cz + e * PIT.rz * Math.sin(th), y: -DEPTH * t };
}
// Второй (южный) съезд — альтернативный маршрут: от южной бровки до гор. −57,6 с примыканием к главному
const R2_T = 0.6, R2_TH0 = 1.15, R2_TH1 = 2 * Math.PI - R2_T * SPAN;
export function ramp2Point(u) {
  const th = R2_TH0 + (R2_TH1 - R2_TH0) * u; const eEnd = 1 - (1 - PIT.floorE) * R2_T;
  const e = 1 - (1 - eEnd) * u; return { x: PIT.cx + e * PIT.rx * Math.cos(th), z: PIT.cz + e * PIT.rz * Math.sin(th), y: -DEPTH * R2_T * u };
}
export function pitPt(e, th) { return { x: PIT.cx + e * PIT.rx * Math.cos(th), z: PIT.cz + e * PIT.rz * Math.sin(th) }; }
function arcPts(e, y, th0, th1, n) { const p = []; for (let i = 0; i <= n; i++) { const q = pitPt(e, th0 + (th1 - th0) * i / n); p.push({ x: q.x, z: q.z, y }); } return p; }
function rampPts(t0, t1, n, fn = rampPoint) { const p = []; for (let i = 0; i <= n; i++) p.push(fn(t0 + (t1 - t0) * i / n)); return p; }
function nrm(x, z) { const l = Math.hypot(x, z); return { x: x / l, z: z / l }; }

// ---------- Забои ----------
// Локальная система забоя: f — направление на забой, s — сторона установки самосвала.
// Узел очереди Q находится на f = −33 от места погрузки S.
function faceFromQueue(Q, f) { const s = { x: -f.z, z: f.x }; const S = { x: Q.x + f.x * 33, z: Q.z + f.z * 33 }; const E = { x: S.x - s.x * 11.5 + f.x, z: S.z - s.z * 11.5 + f.z }; return { E, f, s, Q }; }
const B36_T = 3 / 8, B36 = rampPoint(B36_T), B36_TH = -B36_T * SPAN, EQ_TH = B36_TH - 0.2, E2_E = 0.765;
const Q2 = pitPt(E2_E, EQ_TH);
const F2 = nrm(PIT.rx * Math.sin(EQ_TH), -PIT.rz * Math.cos(EQ_TH));
const PB = rampPoint(1);
const F1 = nrm(-0.45, -1);
const Q1 = { x: -470, z: -150 };
export const FACES = {
  EX1: { id: 'EX1', name: 'Забой №1 (руда, дно карьера, гор. −96)', material: 'ore', queueNode: 'EX1_Q', level: -DEPTH, ...faceFromQueue(Q1, F1), pad: { f0: -50, f1: 24, s0: -16, s1: 40 } },
  EX2: { id: 'EX2', name: 'Забой №2 (вскрыша, гор. −36)', material: 'overburden', queueNode: 'B36_E', level: -36, ...faceFromQueue(Q2, F2), pad: { f0: -50, f1: 26, s0: -10, s1: 46 } },
};
export function faceLocal(F, fa, sa, origin = F.E) { return { x: origin.x + F.f.x * fa + F.s.x * sa, z: origin.z + F.f.z * fa + F.s.z * sa }; }

const R0 = rampPoint(0), R2A = ramp2Point(0), RJ = rampPoint(R2_T);

export const NODES = {
  PIT_TOP: { x: R0.x + 8, z: R0.z, y: 0 },
  B36: { x: B36.x, z: B36.z, y: B36.y },
  RJ57: { x: RJ.x, z: RJ.z, y: RJ.y },
  PIT_BOT: { x: PB.x, z: PB.z, y: PB.y },
  FLOOR: { x: -430, z: -135, y: -DEPTH },
  EX1_Q: { x: Q1.x, z: Q1.z, y: -DEPTH },
  B36_E: { x: Q2.x, z: Q2.z, y: -36 },
  PIT_S: { x: R2A.x, z: R2A.z + 10, y: 0 },
  S_J: { x: -200, z: 150, y: 0 },
  HJ: { x: 95, z: -60, y: 0 },
  DUMP_J: { x: 95, z: -480, y: 0 },
  DUMP_IN: { x: -240, z: -495, y: 0 },
  ORE_J: { x: 200, z: -110, y: 0 },
  ROM: { x: 245, z: -150, y: 0 },
  J_F: { x: 95, z: 30, y: 0 },
  FUEL: { x: 150, z: 30, y: 0 },
  J_W: { x: 95, z: 110, y: 0 },
  PARK: { x: 40, z: 130, y: 0 },
  DISP: { x: 40, z: -110, y: 0 },
  J_RMB: { x: 230, z: 110, y: 0 },
  RMB_GATE: { x: 230, z: 150, y: 0 },
  RMB_YARD: { x: 230, z: 205, y: 0 },
  RMB_W: { x: 160, z: 205, y: 0 },
  RMB_E: { x: 300, z: 205, y: 0 },
  J_CAMP: { x: 420, z: 110, y: 0 },
  CAMP: { x: 420, z: 220, y: 0 },
  CAMP_N: { x: 420, z: 300, y: 0 },
  GATE: { x: 560, z: 110, y: 0 },
  J_LF: { x: 620, z: 110, y: 0 },
  LF_TOP: { x: 660, z: 380, y: 0 },
  LF: { x: 690, z: 445, y: -10 },
  OUT: { x: 1300, z: 110, y: 0 },
};

// [a, b, ширина, тип, промежуточные точки?]
export const EDGES = [
  ['PIT_TOP', 'B36', 24, 'haul', rampPts(0.015, B36_T, 40)],
  ['B36', 'RJ57', 24, 'haul', rampPts(B36_T, R2_T, 30)],
  ['RJ57', 'PIT_BOT', 24, 'haul', rampPts(R2_T, 1, 40)],
  ['PIT_BOT', 'FLOOR', 24, 'haul'],
  ['FLOOR', 'EX1_Q', 24, 'haul'],
  ['B36', 'B36_E', 22, 'haul', arcPts(E2_E, -36, B36_TH, EQ_TH, 8)],
  ['PIT_S', 'RJ57', 20, 'haul', rampPts(0.02, 1, 50, ramp2Point)],
  ['PIT_S', 'S_J', 18, 'haul', [{ x: -260, z: 120, y: 0 }]],
  ['S_J', 'PARK', 16, 'service', [{ x: -80, z: 165, y: 0 }]],
  ['PIT_TOP', 'HJ', 24, 'haul', [{ x: 60, z: -140, y: 0 }]],
  ['HJ', 'DUMP_J', 24, 'haul', [{ x: 125, z: -270, y: 0 }]],
  ['DUMP_J', 'DUMP_IN', 24, 'haul', [{ x: -60, z: -510, y: 0 }]],
  ['HJ', 'ORE_J', 24, 'haul'],
  ['ORE_J', 'ROM', 24, 'haul'],
  ['HJ', 'DISP', 10, 'service'],
  ['HJ', 'J_F', 24, 'haul'],
  ['J_F', 'FUEL', 16, 'service'],
  ['J_F', 'J_W', 24, 'haul'],
  ['J_W', 'PARK', 16, 'service'],
  ['J_W', 'J_RMB', 16, 'main'],
  ['J_RMB', 'RMB_GATE', 16, 'main'],
  ['RMB_GATE', 'RMB_YARD', 18, 'yard'],
  ['RMB_YARD', 'RMB_W', 14, 'yard'],
  ['RMB_YARD', 'RMB_E', 14, 'yard'],
  ['J_RMB', 'J_CAMP', 12, 'main'],
  ['J_CAMP', 'CAMP', 10, 'main'],
  ['CAMP', 'CAMP_N', 8, 'main'],
  ['J_CAMP', 'GATE', 12, 'main'],
  ['GATE', 'J_LF', 12, 'main'],
  ['J_LF', 'OUT', 12, 'main'],
  ['J_LF', 'LF_TOP', 10, 'service', [{ x: 640, z: 250, y: 0 }]],
  ['LF_TOP', 'LF', 10, 'service'],
];

// Площадки, выравниваемые на рельефе: {x,z,w,d,y}
export const PADS = [
  { x: 230, z: 235, w: 240, d: 190, y: 0 },   // РМУ
  { x: 425, z: 245, w: 170, d: 190, y: 0 },   // вахтовый городок
  { x: 150, z: 35, w: 70, d: 50, y: 0 },      // АЗС
  { x: 40, z: 160, w: 90, d: 70, y: 0 },      // стоянка самосвалов
  { x: 40, z: -112, w: 40, d: 34, y: 0 },     // диспетчерская
  { x: 245, z: -160, w: 110, d: 90, y: 0 },   // приёмный бункер / рудный склад
  { x: -450, z: -550, w: 460, d: 140, y: 0 }, // отвал вскрыши
  { x: 560, z: 110, w: 40, d: 30, y: 0 },     // КПП
];

export const SITES = {
  ROM_DUMP: { x: 250, z: -165, dir: Math.PI / 2 },
  DUMP_ZONE: { x0: -660, x1: -260, z0: -610, z1: -505 },
  LANDFILL: { x: 700, z: 470, r: 55, depth: 14 },
  RMB: { x: 230, z: 235 },
  CAMP: { x: 425, z: 245 },
  DISP: { x: 40, z: -118 },
};
