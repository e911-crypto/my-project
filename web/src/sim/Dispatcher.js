// Горный диспетчер: распределяет самосвалы по экскаваторам согласно плану,
// ведёт учёт рейсов, принимает заявки на ремонт и следит за выполнением сменного задания.
export class Dispatcher {
  constructor(game) {
    this.game = game;
    this.plan = { EX1: 0.4, EX2: 0.6 }; // доля самосвалов на руде / вскрыше (настраивает игрок)
    this.shiftPlan = { ore: 2400, overburden: 4800 }; // т за смену
    this.trips = 0; this.requests = [];
  }
  assignTruck(v) {
    const faces = Object.values(this.game.mining.faces).filter(f => f.ex && !f.ex.fault && !f.disabled && f.pile.tonnes > 30);
    if (!faces.length) return null;
    const trucks = this.game.vehicles.filter(x => x.kind === 'haul' && !x.fault && !x.inMaintenance);
    const n = trucks.length;
    let best = null, bestScore = Infinity;
    for (const f of faces) {
      const assigned = trucks.filter(t => t.assigned === f).length;
      const share = this.plan[f.id] ?? 0.5; const target = Math.max(1, Math.round(n * share));
      const score = assigned / target + f.queue.length * 0.15;
      if (score < bestScore) { bestScore = score; best = f; }
    }
    v.assigned = best;
    return best;
  }
  canDepart(v) {
    const now = this.game.clock.minutes; if (this.lastDepart !== undefined && now - this.lastDepart < 1.2) return false;
    this.lastDepart = now; this.game.log('Диспетчер', `Самосвал №${v.number}: выезд на линию разрешён`, 'info'); return true;
  }
  tripLoaded(v, face) { this.trips++; }
  update(dt) {}
}
