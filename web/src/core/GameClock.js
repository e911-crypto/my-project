// Игровое время. 1 секунда симуляции = 10 игровых секунд (скорость 1x).
export const MONTHS = ['января','февраля','марта','апреля','мая','июня','июля','августа','сентября','октября','ноября','декабря'];
export const MONTHS_NOM = ['Январь','Февраль','Март','Апрель','Май','Июнь','Июль','Август','Сентябрь','Октябрь','Ноябрь','Декабрь'];
const DIM = [31,28,31,30,31,30,31,31,30,31,30,31];
export class GameClock {
  constructor(bus) {
    this.bus = bus;
    this.minutes = 0;           // минуты с начала игры
    this.startYear = 2026; this.startMonth = 11; this.startDay = 1; // 1 декабря 2026
    this.startHour = 10;
    this.speed = 1; this.paused = false;
    this._lastHour = -1; this._lastDay = -1; this._lastMonth = -1;
  }
  get total() { return this.minutes + this.startHour * 60; }
  date() {
    let d = Math.floor(this.total / 1440);
    let y = this.startYear, m = this.startMonth, day = this.startDay - 1 + d;
    while (day >= DIM[m]) { day -= DIM[m]; m++; if (m > 11) { m = 0; y++; } }
    const mod = this.total % 1440;
    return { year: y, month: m, day: day + 1, hour: Math.floor(mod / 60), minute: Math.floor(mod % 60), dayIndex: d };
  }
  get hourF() { return (this.total % 1440) / 60; }
  get season() { const m = this.date().month; return (m === 11 || m <= 1) ? 'winter' : m <= 4 ? 'spring' : m <= 7 ? 'summer' : 'autumn'; }
  monthIndex() { const d = this.date(); return (d.year - this.startYear) * 12 + d.month - this.startMonth; }
  shift() { const h = this.hourF; return (h >= 8 && h < 20) ? 1 : 2; }
  format() { const d = this.date(); return `${d.day} ${MONTHS[d.month]} ${d.year}, ${String(d.hour).padStart(2,'0')}:${String(d.minute).padStart(2,'0')}`; }
  advance(simSec) {
    this.minutes += simSec / 6;
    const d = this.date();
    const hk = d.dayIndex * 24 + d.hour;
    if (hk !== this._lastHour) { this._lastHour = hk; this.bus.emit('hour', d); }
    if (d.dayIndex !== this._lastDay) { if (this._lastDay >= 0) this.bus.emit('day', d); this._lastDay = d.dayIndex; }
    const mk = d.year * 12 + d.month;
    if (mk !== this._lastMonth) { if (this._lastMonth >= 0) this.bus.emit('month', d); this._lastMonth = mk; }
  }
  serialize() { return { minutes: this.minutes, speed: this.speed }; }
  load(o) { this.minutes = o.minutes; this.speed = o.speed || 1; const d = this.date(); this._lastHour = d.dayIndex*24+d.hour; this._lastDay = d.dayIndex; this._lastMonth = d.year*12+d.month; }
}
