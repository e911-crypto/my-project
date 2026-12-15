export const meta = {
  name: 'hd785-look-vs-photo',
  description: 'HD785-7: camera-matched renders vs customer photos (4 sides), list discrepancies with code pointers',
  phases: [
    { title: 'Camera', detail: 'fit camera to each customer photo' },
    { title: 'Compare', detail: 'render matched view and list discrepancies' },
    { title: 'Plan', detail: 'dedupe and rank fixes' },
  ],
}
const S = '/tmp/claude-0/s/704453742176/scratchpad'
const PY = `PYTHONPATH=${S}/bpy_site:${S}/mp_site python3`
const PHOTOS = [
  { id: 'front', file: '/home/user/my-project/docs/reference/hd785_site/1_front_IMG_1618.jpg', side: 'спереди (нос машины к камере)' },
  { id: 'left', file: '/home/user/my-project/docs/reference/hd785_site/2_left_IMG_1621.jpg', side: 'левый борт (сторона кабины, x+), нос слева в кадре' },
  { id: 'rear', file: '/home/user/my-project/docs/reference/hd785_site/3_rear_IMG_1620.jpg', side: 'сзади (корма кузова к камере)' },
  { id: 'right', file: '/home/user/my-project/docs/reference/hd785_site/4_right_IMG_1619.jpg', side: 'правый борт (x−), нос справа в кадре' },
]
const COMMON = `
Проект: модель самосвала Komatsu HD785-7 (Blender bpy, сборщики в /home/user/my-project/tools/blender: hd785.py — главный,
hd785_body_build.py — кузов, hd785_frame.py — рама, hd785_cab_*.py — кабина, hd785_lights.py, hd785_wheel.py, hd785_mounts.py,
hd785_steering.py, hd785_rear_axle.py, hd785_susp_*.py и др.). Последняя полная сборка: ${S}/full51 (hd785_chassis.glb, hd785_body.glb,
колёса; ведомости *.parts.json: у каждой детали name и local=[cx,cy,cz,sx,sy,sz] — центр и размер в координатах Godot).
Координаты Godot (машинные): x — левый борт (+, сторона кабины), y — вверх (0 — грунт), z — вперёд. Метры.
Ключевые размеры модели (hd785.py): шина R 1,345 (на кадрах центр колеса y 1,305 — колесо просажено на 4 см), ширина шины 0,749;
передние колёса центр (±2,1625; 1,305; 2,85); задние внутренние (±1,304; 1,305; −2,10), наружные (±2,196; 1,305; −2,10);
палуба y 3,20; кабина x 1,14…2,71, z 2,165…4,36, крыша y 4,689; верх борта кузова y 4,295, наружная ширина кузова 5,48 (x ±2,74);
козырёк кузова до y 5,05; ось опрокидывания кузова (0; 2,709; −3,235); корма кузова z ≈ −5,29; перед машины z ≈ 5,0.
Фото заказчика — 2016×1512 пикс. Правила: ничего не менять в /home/user/my-project (только читать); свои файлы — в ${S}/look/.
Язык отчёта — русский. Не выдумывать: каждое утверждение — по пикселям фото и кадра модели, с числом.
Python3 с numpy есть; Blender как модуль: ${PY} (PYTHONPATH уже в команде). Изображения смотреть инструментом Read (PNG/JPG).`

const CAM_SCHEMA = {
  type: 'object',
  properties: {
    photo: { type: 'string' }, cam_json: { type: 'string' }, overlay_png: { type: 'string' },
    rms_px: { type: 'number' }, n_points: { type: 'number' }, notes: { type: 'string' },
  },
  required: ['photo', 'cam_json', 'rms_px', 'n_points'],
}
const FIND_SCHEMA = {
  type: 'object',
  properties: {
    photo: { type: 'string' }, render_png: { type: 'string' }, compare_pngs: { type: 'array', items: { type: 'string' } },
    findings: {
      type: 'array',
      items: {
        type: 'object',
        properties: {
          element: { type: 'string' }, severity: { type: 'number' }, photo_desc: { type: 'string' }, model_desc: { type: 'string' },
          measure: { type: 'string' }, module: { type: 'string' }, symbol: { type: 'string' }, proposed_change: { type: 'string' },
          confidence: { type: 'string' }, evidence: { type: 'string' },
        },
        required: ['element', 'severity', 'photo_desc', 'model_desc', 'measure', 'module', 'proposed_change', 'confidence'],
      },
    },
  },
  required: ['photo', 'findings'],
}

const results = await pipeline(
  PHOTOS,
  p => agent(`${COMMON}

ЗАДАЧА: подобрать камеру под фото ${p.file} (${p.side}).
Модель камеры (её же использует рендер ${S}/look/render_matched.py): точка камеры C, точка цели T, фокус lens (мм, сенсор 36 мм по ширине кадра,
f_px = lens/36·W), крен roll (град). fw=(T−C)/|T−C|; right=норм(fw×(0,1,0)); up=right×fw; R=right·cos r+up·sin r; U=−right·sin r+up·cos r;
u = W/2 + f_px·((P−C)·R)/((P−C)·fw); v = H/2 − f_px·((P−C)·U)/((P−C)·fw).
Как: 1) рассмотреть фото крупно (вырезки PIL с сеткой пикселей) и выбрать ≥ 12 опорных точек с известными 3D-координатами модели
(центры ступиц колёс, верх/низ шин в плоскости колеса, углы кабины, углы кузова, концы борта, перила/зеркала — только то, что точно
известно в модели; координаты брать из констант выше или из ведомостей parts.json по имени детали); 2) подобрать C, T, lens, roll
методом наименьших квадратов (Гаусс–Ньютон на numpy, несколько стартов); 3) отбросить точки с ошибкой > 3σ только если понятна
причина; 4) нарисовать на фото проекцию опорных точек и контуров (окружности колёс в их плоскостях, коробка кабины, верх борта)
— файл ${S}/look/cam_${p.id}_overlay.png — и посмотреть его крупно; добиться rms ≤ 8 пикс. (если не выходит — объяснить почему).
Записать ${S}/look/cam_${p.id}.json: {"photo":..., "W":2016, "H":1512, "cam":[x,y,z], "target":[x,y,z], "lens":..., "roll":..., "rms_px":...,
"landmarks":[{"name":..., "xyz":[...], "uv":[...], "err_px":...}]}. Вернуть сводку.`,
    { label: `camera:${p.id}`, phase: 'Camera', schema: CAM_SCHEMA }),
  (cam, p) => cam && agent(`${COMMON}

ЗАДАЧА: сравнить модель с фото ${p.file} (${p.side}) один в один и найти ВСЕ видимые расхождения внешнего вида.
Камера уже подобрана: ${cam.cam_json} (rms ${cam.rms_px} пикс.).
1) Отрендерить модель этой камерой: cd ${S} && ${PY} look/render_matched.py -- ${cam.cam_json} ${S}/look/render_${p.id}.png 20
   (сцена грузится ~2 мин, рендер ~3–5 мин; цилиндров подъёма кузова на кадре нет — они пересобираются, это известно).
2) Сделать сравнения (PIL): рядом, наложение 50 %, контуры краёв фото поверх модели; вырезки ×2…×3 по зонам: колёса и шины, кабина
   (окна, дверь, крыша, поручни, зеркала, лестница), палуба и перила, капот/решётка/фары/бампер (если видны), кузов (борта, рёбра,
   козырёк, корма, хвост), рама и всё под кузовом между колёсами (баки, ящики, трубы, кронштейны, ступени), задние фонари, брызговики.
   Файлы — ${S}/look/cmp_${p.id}_*.png. Каждую вырезку посмотреть.
3) Для каждого расхождения: что на фото, что на модели, замер (пиксели и метры: масштаб по камере на глубине детали), в каком
   модуле/функции/константе сборщика это строится (найти grep'ом в /home/user/my-project/tools/blender), конкретная правка (новые числа)
   и уверенность. Сначала крупные (форма, пропорции, отсутствующие или лишние узлы, цвет), потом мелкие. Не включать: цилиндры подъёма
   кузова, детали заднего моста кольцами вокруг картера (известно), насос аварийного руления у земли (известно) — только упомянуть.
Вернуть список находок.`,
    { label: `compare:${p.id}`, phase: 'Compare', schema: FIND_SCHEMA }),
)
const ok = results.filter(Boolean)
log(`сравнений готово: ${ok.length} из ${PHOTOS.length}`)
phase('Plan')
const plan = await agent(`${COMMON}

ЗАДАЧА: свести находки сравнения модели HD785-7 с четырьмя фото заказчика в один план исправлений.
Находки (JSON): ${JSON.stringify(ok)}
1) Объединить дубли (одно расхождение, видное на нескольких фото, — одна позиция; сверить замеры между фото; при противоречии — указать).
2) Проверить каждую позицию по коду (открыть модуль/константу) — правка должна быть выполнима и не ломать соседей (кто ещё использует константу).
3) Расставить по важности для внешнего вида (что сильнее всего отличает модель от фото — первым).
4) Записать ${S}/look/plan.md: таблица «№ | узел | расхождение (фото / модель, замер) | файл:константа | правка (числа) | уверенность | фото».
Вернуть план текстом (кратко, по пунктам, до 40 пунктов).`, { label: 'plan', phase: 'Plan' })
return { cams: results.map(r => r ? r.photo : null), plan }
