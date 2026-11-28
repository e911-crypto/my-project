import { PRICES } from '../data/fleet.js';

// Экономика предприятия: расчётный счёт и журнал операций по статьям.
export const CATEGORY = {
  ore: 'Реализация руды', fuel: 'Топливо (ДТ)', salary: 'Заработная плата', parts: 'Запасные части и материалы',
  repair: 'Ремонт и сервис', scrap: 'Сдача металлолома', usedOil: 'Сдача отработанного масла', waste: 'Вывоз и утилизация ТБО',
  penalty: 'Штрафы и ущерб', build: 'Строительство', bonus: 'Премии', overburden: 'Вскрышные работы', other: 'Прочее', blast: 'Буровзрывные работы',
};
export class Economy {
  constructor(game) {
    this.game = game; this.balance = PRICES.startBudget; this.ledger = []; this.month = {}; this.total = {};
    this.fuelLiters = 0; this.fuelLitersMonth = 0;
    this.fuelByUnit = {};
  }
  add(cat, amount, note = '') {
    if (!amount) return;
    this.balance += amount;
    this.month[cat] = (this.month[cat] || 0) + amount; this.total[cat] = (this.total[cat] || 0) + amount;
    // мелкие однотипные операции (продажа руды по рейсам) агрегируются в журнале
    const last = this.ledger[this.ledger.length - 1]; const ts = this.game.clock.format();
    if (last && last.cat === cat && cat === 'ore' && this.game.clock.minutes - last.m < 60) { last.amount += amount; last.note = 'Реализация руды (сводно)'; }
    else this.ledger.push({ t: ts, m: this.game.clock.minutes, cat, amount, note });
    if (this.ledger.length > 400) this.ledger.splice(0, this.ledger.length - 400);
    this.game.bus.emit('money', { cat, amount });
  }
  fuelUsed(v, liters) { this.fuelLiters += liters; this.fuelLitersMonth += liters; this.fuelByUnit[v.number] = (this.fuelByUnit[v.number] || 0) + liters; }
  closeMonth() { const r = { ...this.month }; this.month = {}; this.fuelLitersMonth = 0; return r; }
  serialize() { return { balance: this.balance, ledger: this.ledger.slice(-150), month: this.month, total: this.total, fuelLiters: this.fuelLiters, fuelByUnit: this.fuelByUnit }; }
  load(o) { Object.assign(this, o); }
}
