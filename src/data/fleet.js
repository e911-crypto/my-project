// ПЕРЕЧЕНЬ ТЕХНИКИ проекта «Ёшлик-1» (ТОО «Горно-рудные технологии»).
// Источник по самосвалам и бульдозерам: «График ТО/ППР на декабрь 2026» (data/schedule_2026_12.json).
// Позиции с пометкой needsInfo — данные заказчиком не предоставлены (бортовой номер/модель требуют уточнения).
//
// kind: haul | excavator | dozer | grader | loader | drill | fuel | ural_prm | uaz | forklift | crane
// arrivalDay — день декабря 2026, с которого машина поступает на проект (разгрузка и сборка по графику ППР).
export const FLEET = [
  { number: '715', kind: 'haul', model: 'Komatsu HD785-7', capacity: 91, base: 'PARK', engineHours: 3 },
  { number: '716', kind: 'haul', model: 'Komatsu HD785-7', capacity: 91, base: 'PARK', engineHours: 3 },
  { number: '717', kind: 'haul', model: 'Komatsu HD785-7', capacity: 91, base: 'PARK', engineHours: 3 },
  { number: '718', kind: 'haul', model: 'Komatsu HD785-7', capacity: 91, base: 'PARK', engineHours: 3 },
  { number: '719', kind: 'haul', model: 'Komatsu HD785-7', capacity: 91, base: 'PARK', engineHours: 0, arrivalDay: 1, assemblyDays: [1, 6] },
  { number: '720', kind: 'haul', model: 'Komatsu HD785-7', capacity: 91, base: 'PARK', engineHours: 0, arrivalDay: 1, assemblyDays: [1, 6] },
  { number: '721', kind: 'haul', model: 'Komatsu HD785-7', capacity: 91, base: 'PARK', engineHours: 0, arrivalDay: 8, assemblyDays: [8, 14] },
  { number: '722', kind: 'haul', model: 'Komatsu HD785-7', capacity: 91, base: 'PARK', engineHours: 0, arrivalDay: 14, assemblyDays: [14, 21] },
  { number: '723', kind: 'haul', model: 'Komatsu HD785-7', capacity: 91, base: 'PARK', engineHours: 0, arrivalDay: 21, assemblyDays: [21, 28] },
  { number: '724', kind: 'haul', model: 'Komatsu HD785-7', capacity: 91, base: 'PARK', engineHours: 0, arrivalDay: 29, assemblyDays: [29, 31] },
  { number: 'ЭКС-1', kind: 'excavator', model: 'Komatsu PC1250SP-7', site: 'EX1', bucketT: 12, engineHours: 0, needsInfo: 'бортовой номер' },
  { number: 'ЭКС-2', kind: 'excavator', model: 'Komatsu PC1250SP-7', site: 'EX2', bucketT: 12, engineHours: 0, needsInfo: 'бортовой номер' },
  { number: 'SD32-1', kind: 'dozer', model: 'Shantui SD32', base: 'PARK', engineHours: 0, arrivalDay: 25, assemblyDays: [25, 25], needsInfo: 'бортовой номер' },
  { number: 'SD32-2', kind: 'dozer', model: 'Shantui SD32', base: 'PARK', engineHours: 0, arrivalDay: 25, assemblyDays: [25, 25], needsInfo: 'бортовой номер' },
  { number: 'ZL50G-1', kind: 'loader', model: 'ZL50G', base: 'RMB_YARD', engineHours: 0, needsInfo: 'бортовой номер' },
  { number: 'АГ-1', kind: 'grader', model: 'Автогрейдер', base: 'PARK', engineHours: 0, needsInfo: 'модель и бортовой номер' },
  { number: 'БС-1', kind: 'drill', model: 'Буровой станок', site: 'DRILL', engineHours: 0, needsInfo: 'модель и бортовой номер' },
  { number: 'ТЗ-1', kind: 'fuel', model: 'Топливозаправщик', base: 'FUEL', engineHours: 0, needsInfo: 'модель и бортовой номер' },
  { number: 'ПРМ', kind: 'ural_prm', model: 'УРАЛ ПРМ', base: 'RMB_YARD', engineHours: 0 },
  { number: 'УАЗ-1', kind: 'uaz', model: 'УАЗ Фермер', base: 'RMB_YARD', engineHours: 0 },
  { number: 'УАЗ-2', kind: 'uaz', model: 'УАЗ Фермер', base: 'RMB_YARD', engineHours: 0 },
  { number: 'ВП-1', kind: 'forklift', model: 'Вилочный погрузчик', base: 'RMB_E', engineHours: 0, needsInfo: 'модель' },
  { number: 'АК-1', kind: 'crane', model: 'Автокран', base: 'RMB_W', engineHours: 0, needsInfo: 'модель' },
];

// Паспортные характеристики по типам
export const KIND_SPEC = {
  haul: { maxSpeed: 11, accel: 0.6, decel: 1.6, fuelCap: 1100, fuelRate: 95, maxSteer: 0.6, priority: 3, name: 'Карьерный самосвал' },
  excavator: { maxSpeed: 1.0, accel: 0.2, decel: 0.5, fuelCap: 1360, fuelRate: 110, priority: 4, name: 'Экскаватор' },
  dozer: { maxSpeed: 2.8, accel: 0.4, decel: 1.2, fuelCap: 625, fuelRate: 45, maxSteer: 0.7, priority: 2, name: 'Бульдозер' },
  grader: { maxSpeed: 6, accel: 0.5, decel: 1.5, fuelCap: 420, fuelRate: 22, maxSteer: 0.6, priority: 2, name: 'Автогрейдер' },
  loader: { maxSpeed: 6, accel: 0.6, decel: 1.8, fuelCap: 250, fuelRate: 16, maxSteer: 0.65, priority: 2, name: 'Фронтальный погрузчик' },
  drill: { maxSpeed: 0.8, accel: 0.2, decel: 0.5, fuelCap: 900, fuelRate: 60, priority: 2, name: 'Буровой станок' },
  fuel: { maxSpeed: 12, accel: 0.8, decel: 2.2, fuelCap: 350, fuelRate: 14, maxSteer: 0.6, priority: 2, name: 'Топливозаправщик' },
  ural_prm: { maxSpeed: 13, accel: 0.9, decel: 2.4, fuelCap: 300, fuelRate: 12, maxSteer: 0.6, priority: 2, name: 'Передвижная ремонтная мастерская' },
  uaz: { maxSpeed: 16, accel: 1.6, decel: 3.0, fuelCap: 80, fuelRate: 4, maxSteer: 0.65, priority: 1, name: 'Служебный автомобиль' },
  forklift: { maxSpeed: 4, accel: 0.8, decel: 2.0, fuelCap: 80, fuelRate: 4, maxSteer: 0.7, priority: 1, name: 'Вилочный погрузчик' },
  crane: { maxSpeed: 11, accel: 0.7, decel: 2.2, fuelCap: 300, fuelRate: 12, maxSteer: 0.55, priority: 2, name: 'Автокран' },
  semi: { maxSpeed: 14, accel: 0.6, decel: 2.0, fuelCap: 600, fuelRate: 10, maxSteer: 0.5, priority: 2, name: 'Грузовой автомобиль (фура)' },
  kamaz_scrap: { maxSpeed: 13, accel: 0.7, decel: 2.2, fuelCap: 350, fuelRate: 12, maxSteer: 0.55, priority: 2, name: 'Ломовоз' },
  bus: { maxSpeed: 13, accel: 0.8, decel: 2.2, fuelCap: 250, fuelRate: 10, maxSteer: 0.55, priority: 2, name: 'Вахтовый автобус' },
};

// Экономические параметры, ₸ (тенге).
// Цены масел и фильтров берутся из графика ТО (data/schedule_2026_12.json).
// Цены ниже, помеченные «условно», заказчиком не предоставлены и подлежат уточнению.
export const PRICES = {
  ore: 14000,          // условно: ₸ за тонну руды, отгруженной в ж/д вагоны
  overburden: 0,
  diesel: 310,         // условно: ₸ за литр ДТ
  scrap: 95000,        // условно: ₸ за тонну лома чёрных металлов
  usedOil: 60,         // условно: ₸ за литр отработанного масла
  wagePerDay: 26000,   // условно: средний ФОТ на 1 работника в сутки
  startBudget: 4_000_000_000,
};
export const CURRENCY = '₸';
