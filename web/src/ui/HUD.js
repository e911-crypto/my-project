import { WEATHER_NAMES } from '../world/Environment.js';
import { CATEGORY } from '../sim/Economy.js';
import { setLogoImage } from '../models/ModelKit.js';

const fmtMoney = (n) => (n < 0 ? '−' : '') + Math.abs(Math.round(n)).toLocaleString('ru-RU') + ' ₸';
const fmtT = (n) => Math.round(n).toLocaleString('ru-RU') + ' т';
const el = (tag, cls, html) => { const e = document.createElement(tag); if (cls) e.className = cls; if (html !== undefined) e.innerHTML = html; return e; };
const bar = (v) => { const p = Math.max(0, Math.min(1, v)); return `<div class="bar"><i class="${p < 0.25 ? 'low' : p < 0.55 ? 'mid' : ''}" style="width:${(p * 100).toFixed(0)}%"></i></div>`; };

// Интерфейс: верхняя панель (время, погода, счёт, скорость), вкладки управления, карточка выбранного объекта.
export class HUD {
  constructor(game) {
    this.g = game; const root = document.getElementById('hud'); this.root = root;
    this.top = el('div', 'topbar'); root.appendChild(this.top);
    this.cTime = el('div', 'chip'); this.cWeather = el('div', 'chip'); this.cMoney = el('div', 'chip money'); this.cProd = el('div', 'chip');
    this.speed = el('div', 'speed');
    [['⏸', 0], ['1×', 1], ['5×', 5], ['20×', 20], ['60×', 60], ['200×', 200]].forEach(([t, s]) => {
      const b = el('button', 'btn', t); b.onclick = () => { if (s === 0) game.clock.paused = !game.clock.paused; else { game.clock.speed = s; game.clock.paused = false; } this.refreshSpeed(); }; b.dataset.s = s; this.speed.appendChild(b);
    });
    this.top.append(this.cTime, this.speed, this.cMoney, this.cWeather, this.cProd);
    this.toasts = el('div', 'toasts'); root.appendChild(this.toasts);
    this.sel = el('div', 'select'); root.appendChild(this.sel);
    this.tabs = el('div', 'tabs'); root.appendChild(this.tabs);
    this.panel = el('div', 'panel'); root.appendChild(this.panel);
    this.tabDefs = [
      ['disp', '🚛 Диспетчерская', () => this.renderDispatch()],
      ['prod', '⛏ Производство', () => this.renderProduction()],
      ['fin', '₸ Финансы', () => this.renderFinance()],
      ['log', '📋 Журнал', () => this.renderLog()],
      ['menu', '⚙ Меню', () => this.renderMenu()],
    ];
    for (const [id, name] of this.tabDefs) { const b = el('button', 'btn', name); b.onclick = () => this.openTab(id); b.dataset.id = id; this.tabs.appendChild(b); }
    this.refreshSpeed();
    game.bus.on('log', (e) => this.toast(`<b>${e.who}:</b> ${e.text}`, e.kind));
    this.t = 0;
    // выбор объекта касанием (без перетаскивания)
    let down = null;
    game.canvas.addEventListener('pointerdown', (e) => { down = { x: e.clientX, y: e.clientY, t: performance.now() }; });
    game.canvas.addEventListener('pointerup', (e) => {
      if (!down) return; const moved = Math.hypot(e.clientX - down.x, e.clientY - down.y); if (moved < 8 && performance.now() - down.t < 500) { const ent = game.pick(e.clientX, e.clientY); this.select(ent); } down = null;
    });
  }
  refreshSpeed() { for (const b of this.speed.children) { const s = +b.dataset.s; b.classList.toggle('on', s === 0 ? this.g.clock.paused : (!this.g.clock.paused && this.g.clock.speed === s)); } }
  toast(html, kind = 'info') { const t = el('div', 'toast ' + (kind === 'bad' ? 'bad' : kind === 'good' ? 'good' : ''), html); this.toasts.prepend(t); setTimeout(() => t.remove(), 7000); while (this.toasts.children.length > 4) this.toasts.lastChild.remove(); }
  openTab(id) {
    if (this.tab === id) { this.tab = null; this.panel.classList.remove('open'); }
    else { this.tab = id; this.panel.classList.add('open'); this.renderPanel(); }
    for (const b of this.tabs.children) b.classList.toggle('on', b.dataset.id === this.tab);
  }
  renderPanel() { const d = this.tabDefs.find(t => t[0] === this.tab); if (d) d[2](); }
  frame(dt) {
    this.t += dt; if (this.t < 0.25) return; this.t = 0;
    const g = this.g; const env = g.env;
    this.cTime.innerHTML = `🕐 <b>${g.clock.format()}</b> · смена ${g.clock.shift()}`;
    this.cWeather.innerHTML = `${{ clear: '☀️', cloudy: '☁️', rain: '🌧', snow: '🌨', blizzard: '❄️', fog: '🌫' }[env.weather]} ${WEATHER_NAMES[env.weather]} ${env.temp > 0 ? '+' : ''}${env.temp.toFixed(0)}°C`;
    this.cMoney.innerHTML = `Счёт: <b>${fmtMoney(g.economy.balance)}</b>`; this.cMoney.classList.toggle('neg', g.economy.balance < 0);
    this.cProd.innerHTML = `Руда: <b>${fmtT(g.mining.oreT)}</b> · Вскрыша: <b>${fmtT(g.mining.dumpedT)}</b> · FPS ${g.fps.toFixed(0)}`;
    if (this.tab && this.tab !== 'menu') this.renderPanel();
    if (this.selected) this.renderSelected();
  }
  // ---------- карточка объекта ----------
  select(ent) { this.selected = ent; this.sel.classList.toggle('open', !!ent); if (ent) this.renderSelected(); }
  renderSelected() {
    const v = this.selected; if (!v) return;
    if (v.kind) {
      const h = v.health; const st = v.status;
      const rows = [
        ['Модель', v.modelName], ['Состояние', `<span class="st ${st}">${v.statusText}</span>`],
        ['Скорость', (Math.abs(v.speed) * 3.6).toFixed(0) + ' км/ч'],
        v.capacity ? ['Загрузка', `${v.loadT.toFixed(0)} / ${v.capacity} т`] : null,
        ['Топливо', `${bar(v.fuel / v.fuelCap)} ${v.fuel.toFixed(0)} л`],
        ['Наработка', v.engineHours.toFixed(0) + ' м/ч'],
        ['Двигатель', bar(h.engine)], ['Гидравлика', bar(h.hydraulics)], ['Шины / ходовая', bar(h.tires)],
        v.fault ? ['Неисправность', `<span class="st broken">${v.fault.name}</span>`] : null,
        v.waitReason && Math.abs(v.speed) < 0.2 && v.route ? ['Ожидание', v.waitReason] : null,
      ].filter(Boolean);
      this.sel.innerHTML = `<h4>${v.kindName} №${v.number}</h4><div class="sub">${v.statusText}</div>` + rows.map(([a, b]) => `<div class="row"><span>${a}</span><span>${b}</span></div>`).join('') +
        `<div class="acts"><button class="btn" id="s-follow">${this.g.following === v ? 'Не следовать' : '🎥 Следовать'}</button><button class="btn" id="s-close">✕</button></div>`;
    } else if (v.describe) { this.sel.innerHTML = v.describe() + `<div class="acts"><button class="btn" id="s-follow">🎥 Следовать</button><button class="btn" id="s-close">✕</button></div>`; }
    const f = this.sel.querySelector('#s-follow'); if (f) f.onclick = () => { this.g.follow(this.g.following === v ? null : v); this.renderSelected(); };
    const c = this.sel.querySelector('#s-close'); if (c) c.onclick = () => this.select(null);
  }
  // ---------- вкладки ----------
  renderDispatch() {
    const g = this.g; const order = { haul: 0, excavator: 1, drill: 2, dozer: 3, grader: 4, loader: 5, fuel: 6, ural_prm: 7, uaz: 8, crane: 9, forklift: 10 };
    const list = g.vehicles.filter(v => !v.visitor).sort((a, b) => (order[a.kind] ?? 20) - (order[b.kind] ?? 20));
    const plan = g.dispatcher.plan;
    this.panel.innerHTML = `<h3>Диспетчерская · рейсов: ${g.dispatcher.trips}</h3>
      <div style="margin-bottom:6px">Распределение самосвалов: руда <b>${Math.round(plan.EX1 * 100)}%</b> / вскрыша <b>${Math.round(plan.EX2 * 100)}%</b>
      <button class="btn" id="pl-">◀ руда</button> <button class="btn" id="pl+">руда ▶</button></div>
      <table><tr><th>№</th><th>Тип</th><th>Состояние</th><th>Топливо</th></tr>${list.map(v => `<tr class="click" data-n="${v.number}"><td><b>${v.number}</b></td><td>${v.kindName}</td><td><span class="st ${v.status}">${v.statusText}</span></td><td>${bar(v.fuel / v.fuelCap)}</td></tr>`).join('')}</table>`;
    this.panel.querySelectorAll('tr.click').forEach(tr => tr.onclick = () => { const v = g.vehicles.find(x => x.number === tr.dataset.n); this.select(v); g.flyTo(v.x, v.z, 70); g.follow(v); });
    this.panel.querySelector('#pl-').onclick = () => { plan.EX1 = Math.max(0.1, +(plan.EX1 - 0.1).toFixed(1)); plan.EX2 = +(1 - plan.EX1).toFixed(1); };
    this.panel.querySelector('#pl+').onclick = () => { plan.EX1 = Math.min(0.9, +(plan.EX1 + 0.1).toFixed(1)); plan.EX2 = +(1 - plan.EX1).toFixed(1); };
  }
  renderProduction() {
    const g = this.g, m = g.mining; const faces = Object.values(m.faces);
    this.panel.innerHTML = `<h3>Производство</h3><table>
      <tr><th>Показатель</th><th>Значение</th></tr>
      <tr><td>Добыто руды (всего)</td><td><b>${fmtT(m.oreT)}</b></td></tr>
      <tr><td>Вскрыша на отвал (всего)</td><td><b>${fmtT(m.dumpedT)}</b></td></tr>
      <tr><td>Руда за сутки</td><td>${fmtT(m.dayOre)}</td></tr><tr><td>Вскрыша за сутки</td><td>${fmtT(m.dayOver)}</td></tr>
      <tr><td>Остаток на рудном складе</td><td>${fmtT(m.romT)}</td></tr>
      <tr><td>Топливо на АЗС</td><td>${bar(g.fuelStation.stock / g.fuelStation.cap)} ${Math.round(g.fuelStation.stock).toLocaleString('ru')} л</td></tr>
      <tr><td>Расход ДТ (всего)</td><td>${Math.round(g.economy.fuelLiters).toLocaleString('ru')} л</td></tr>
      ${faces.map(f => `<tr><td>${f.name}</td><td>Развал: ${bar(f.pile.tonnes / f.pile.maxT)} ${fmtT(f.pile.tonnes)} · очередь ${f.queue.length}</td></tr>`).join('')}
      </table>`;
  }
  renderFinance() {
    const e = this.g.economy; const cats = Object.entries(e.month).sort((a, b) => a[1] - b[1]);
    this.panel.innerHTML = `<h3>Финансы · ${fmtMoney(e.balance)}</h3><b>Текущий месяц по статьям</b><table>${cats.map(([c, v]) => `<tr><td>${CATEGORY[c] || c}</td><td style="color:${v < 0 ? '#ff8a8a' : '#8ee0b0'}">${fmtMoney(v)}</td></tr>`).join('') || '<tr><td>Нет операций</td></tr>'}</table>
      <b style="display:block;margin-top:8px">Последние операции</b><table>${e.ledger.slice(-25).reverse().map(l => `<tr><td style="white-space:nowrap">${l.t}</td><td>${l.note || CATEGORY[l.cat]}</td><td style="color:${l.amount < 0 ? '#ff8a8a' : '#8ee0b0'};white-space:nowrap">${fmtMoney(l.amount)}</td></tr>`).join('')}</table>`;
  }
  renderLog() {
    const L = this.g.logEntries.slice(-60).reverse();
    this.panel.innerHTML = `<h3>Журнал событий</h3><table>${L.map(e => `<tr><td style="white-space:nowrap">${e.t}</td><td><b>${e.who}</b>: ${e.text}</td></tr>`).join('') || '<tr><td>Пока пусто</td></tr>'}</table>`;
  }
  renderMenu() {
    const g = this.g;
    this.panel.innerHTML = `<h3>Меню</h3><div class="acts" style="display:flex;flex-wrap:wrap;gap:6px">
      <button class="btn ok" id="m-save">💾 Сохранить</button><button class="btn" id="m-load">📂 Загрузить</button><button class="btn warn" id="m-new">Новая игра</button>
      <button class="btn" id="m-logo">🖼 Загрузить логотип</button><input type="file" id="m-logo-f" accept="image/*" style="display:none">
      <button class="btn" id="m-w">🌦 Сменить погоду</button></div>
      <p style="opacity:.75;margin:8px 0 0">Сохранение: ${g.lastSave || 'ещё не было'} (автосохранение раз в игровые сутки)</p>`;
    const $ = (id) => this.panel.querySelector(id);
    $('#m-save').onclick = () => this.toast(g.save() ? 'Игра сохранена' : 'Ошибка сохранения', 'good');
    $('#m-load').onclick = () => { if (g.hasSave()) location.reload(); };
    $('#m-new').onclick = () => { if (confirm('Начать новую игру? Текущий прогресс будет удалён.')) { g.resetSave(); localStorage.setItem('mis_new', '1'); location.reload(); } };
    $('#m-logo').onclick = () => $('#m-logo-f').click();
    $('#m-logo-f').onchange = (e) => { const f = e.target.files[0]; if (!f) return; const rd = new FileReader(); rd.onload = async () => { await setLogoImage(rd.result); try { localStorage.setItem('mis_logo', rd.result); } catch (er) {} this.toast('Логотип применён ко всем объектам', 'good'); }; rd.readAsDataURL(f); };
    $('#m-w').onclick = () => { const ws = ['clear', 'cloudy', 'rain', 'snow', 'blizzard', 'fog']; g.env.setWeather(ws[(ws.indexOf(g.env.weather) + 1) % ws.length]); };
  }
}
