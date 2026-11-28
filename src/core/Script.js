// Сценарии поведения на генераторах: последовательность действий читается как техкарта.
// yield возвращает условие ожидания (dt) => boolean.
export const sleep = (t) => { let acc = 0; return (dt) => (acc += dt) >= t; };
export const until = (fn) => () => !!fn();
export class ScriptRunner {
  constructor() { this.gen = null; this.wait = null; this.name = ''; }
  run(gen, name = '') { this.gen = gen; this.wait = null; this.name = name; }
  stop() { this.gen = null; this.wait = null; this.name = ''; }
  get busy() { return !!this.gen; }
  tick(dt) {
    if (!this.gen) return;
    if (this.wait && !this.wait(dt)) return;
    for (let guard = 0; guard < 20; guard++) {
      const r = this.gen.next();
      if (r.done) { this.gen = null; this.wait = null; this.name = ''; return; }
      this.wait = r.value || null;
      if (this.wait && !this.wait(0)) return;
    }
  }
}
