import { Game } from './core/Game.js';
import { HUD } from './ui/HUD.js';

const fill = document.getElementById('ld-fill'), sub = document.getElementById('ld-sub');
const game = new Game(document.getElementById('view'), (p, msg) => { fill.style.width = (p * 100) + '%'; sub.textContent = msg; });
window.game = game; // для отладки из консоли

(async () => {
  try {
    await game.init();
    const fresh = localStorage.getItem('mis_new'); localStorage.removeItem('mis_new');
    if (!fresh && game.hasSave()) game.loadSave();
    else game.log('Директор', 'Добро пожаловать на предприятие! Смена началась, техника выходит на линию.', 'good');
    game.hud = new HUD(game);
    document.getElementById('loading').remove();
    game.start();
  } catch (e) {
    sub.textContent = 'Ошибка: ' + e.message; console.error(e);
  }
})();
