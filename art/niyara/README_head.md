# Голова Нияры — состояние (08.12.2026)
- Голова MakeHuman по фото: reom/mh_H.npz (позы reom/poses_mh2.json, привязка точек reom/mh_lm_bind2.npz, пары анфаса reom/mh_H_front.npz)
- Перенос кожи (анфас 1 в 1, тело 0 мм): work/mh_morph.py; запуск: SMD=0 PAIRS=reom/mh_H_front.npz MHF=reom/mh_H.npz python3 work/mh_morph.py -- reom/_q49.blend reom/_q52c.blend
- После переноса: nostril_dark.py (D0=0.0008 D1=0.003 SH=0), jaw_vis.py (TOL=0.0008 TW=0.0015)
- Волосы под новую форму: work/post48.sh (сделано для _q52b → reom/_q53.blend)
- Дальше: текстура боков со снимков: HCF=reom/mh_H.npz POSES=reom/poses_mh2.json python3 work/mv_prep.py -- model.blend; затем work/mv_bake.py
- Пожелания заказчика: анфас 1 в 1 как было; профиль/3/4 — как на фото (нос, губы, рот — естественные)

## Пауза до субботы (08.12.2026, вечер)
- Лучшая версия: reom/_q57.blend (анфас 1 в 1, текстура боков со снимков, волосы заново). _q58 (подгонка сбоку sil12) — хуже, не использовать.
- Решено: голову делать внешним инструментом (Meshy/Tripo по API или FaceBuilder у заказчика), затем перенести на текущее тело.
- Сеть к api.meshy.ai, assets.meshy.ai, api.tripo3d.ai открыта в среде my-project. Ключа API пока нет — заказчик получит сам.
