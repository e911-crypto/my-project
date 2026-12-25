# Заметки разработчика (Godot 4.8, проект в game/)

## Запуск и проверка
- Быстрая проверка (без графики, ~5 с старт): `cd game && timeout 120 /tmp/Godot_v4.8-stable_linux.x86_64 --headless --path . -- --shot=none --newgame --sim=60 --speed=20 --wait=2 --report 2>&1 | grep "SCRIPT ERROR\|Parse Error\|== " -A2`
  - `--sim=N` — N сим-секунд (1 сим-с = 10 игровых с), `--speed` — ускорение (1..20), `--day=D --hour=H` — старт (декабрь 2026), `--newgame` — без загрузки сохранения, `--report` — печать состояния в конце (main.gd `_report`).
  - После добавления НОВОГО файла с `class_name` один раз: `timeout 240 /tmp/Godot_v4.8-stable_linux.x86_64 --headless --path . --import`.
- Скриншот (медленно, только при необходимости): `xvfb-run -a /tmp/Godot... --path . --rendering-driver vulkan --rendering-method forward_plus --resolution 1280x720 -- --shot=/tmp/x.png --newgame --cam=x,-999,z,yaw°,pitch°,dist --hour=12 --sim=0 --wait=6`.

## Архитектура
- `G` — автозагрузка `scripts/core/game_state.gd`: время (`G.minutes`, `G.date()`, `G.hour_f()`, `G.format_time()`, сигналы `hour_passed(d)`, `day_passed(d)`), деньги (`G.add_money(cat, amount, note)`, `G.fmt_money`, `G.CATEGORY`, `G.PRICES`), журнал (`G.add_log(who, text, kind)` kind: info/good/warn/bad), смены (`G.shift_info()` → {kind, crew, label}), `G.schedule` (график ТО), `G.staff` (Staff), `G.docs` (Documents), `G.inv` (Inventory), `G.world` (main.gd), сохранение `G.save_game()` / `G.load_save()`.
- `G.world` (scripts/main.gd): `terrain.height_at(x,z)`, `roads` (граф: `nodes`, `find_path`), `vehicles` (массив машин), `mining` (забои `faces`, взрывы), `dispatcher`, `warehouse`, `maintenance`, `faults`, `env_ctrl` (погода, `temp`), `fx` (частицы), `hud`, `rig` (камера), `parking`, `fuel_station`.
- Машины: `HaulTruck` (WheeledVehicle → VehicleBody3D, сценарий `run()` на await), `Excavator` (StaticBody3D), `AuxVehicle` (StaticBody3D, kinds: dozer, loader, grader, ural_prm, uaz, kamaz_bus, paz, hilux, l200, patriot). У всех: `number`, `kind`, `kind_name`, `model_name`, `status`, `status_text`, `fault`, `engine_hours`, `fuel`, `health{}`.
- Документы: `G.docs.create(type, {unit, responsible, fields{}, columns[], rows[], links[], status, text})` → Dictionary c `.no`; `G.docs.sign(doc, person, role)`; типы — словарь `TYPES` в `scripts/core/documents.gd` (добавляйте свои строки: ключ → [префикс, подразделение, наименование]).
- Персонал: `G.staff.people` (словарь на человека: name, position, crew, unit, diligence, cunning, skill, stamina…), `G.staff.on_duty("Должность")`, `G.staff.by_unit(number, crew)`, `G.staff.short(p)`.
- Склад: `G.inv.add_item(key, {cat, name, unit, kind, price, min})`, `receive`, `move(key, from, to, qty, doc)`, `write_off`, `available`, места: main, gsm, rmu, temp, reuse. Отрицательных остатков нет.
- Примеры готовых систем: `scripts/sim/maintenance.gd` (цикл ТО, документы, работники-`Warehouse.Worker`), `scripts/sim/faults.gd` (неисправности, простои, закупки, комиссия).
- HUD: `scripts/ui/hud.gd` — вкладки в массиве в `_ready`, содержимое — ветка `match tab` в `_render()` (BBCode-текст, ссылки `[url=doc:НОМЕР]`).
- Генплан: `scripts/world/layout.gd` (узлы, рёбра, площадки PADS/PAVED), здания — `scripts/world/infrastructure.gd`, благоустройство — `scripts/world/site_props.gd`. Координаты: x, y вверх, z; промплощадка x 0…345, z −10…250; карьер — центр (−420, −180).

- Самосвал HD785-7 (двойник): `TruckV2` (сетки, уровни подробности), `HaulDrive` (тяга, тормоза, подвеска и шины по фактической массе), `HoistDrive` (гидроцилиндры под нагрузкой), `RockLoad` (груз — отдельные камни: `lock` / `unlock` / `release`), `Soiling` (загрязнение машины), `DustClouds` (пыль, карта осевшей пыли `dust_map`).
- Отвал: `DumpSite` (подробная сетка, обломки, колеи), `RockShapes`, `RockMat` — одна порода в кузове, навале и обломках.
- Съёмка и проверки: `scripts/dev/dump_film.gd` (`--dumpfilm=папка --clip=1|2|3|8|9 [--dry] [--sec=] [--probe]`), `truck_shots.gd` (`--truckshots=папка [--truckview=N]`), `view_shots.gd` (`--viewshots`, `--views`).
- Живой мир: `LandData`/`tools/terrain` (рельеф степи и чаши), `CliffKit` (сканы скал на откосах), `StoneField`/`Scrub`/`SteppeGrass` (камни, кусты, трава вокруг камеры), `VegMap` (карты мест), `SnowField` (снег с толщиной), `SpillWorld`/`BladeWork` (россыпи и уборка ножом), `CloudField` (облака).
- Городок: `TownGround` — план фигурами (`plan()`), `top(x, z)` — высота тротуара или газона над рельефом, `kind_at` — вид покрытия. Материалы `shaders/town.gdshader`, разметка `town_paint.gdshader`, листва и газон `town_leaf.gdshader`, флаг `flag.gdshader` (движение из `assets/flags/cloth.bin`). Генераторы — `tools/town`.
- Кадр сезона и погоды: `scripts/dev/season_shots.gd` (`--seasons=папка --states="имя:месяц:день:час:погода:снег:намело:лёд:сырость" --view=x,y,z,yaw,pitch,dist [--truck=x,z,yaw]`). Проверка сборки шейдеров: `-s scripts/dev/shader_check.gd -- res://…`.
- Машину на стоянке нельзя держать записью в `linear_velocity` — теряются силы подвески; только силами.

- Дробильный комплекс: `crusher_plant.gd` (корпус, галереи, приёмный бункер), навалы руды — `rock_heap.gd` (`RockHeap`). АЗС — `fuel_site.gd` + `tools/town/fuel.py`.
- Магистральный конвейер: `overland_conveyor.gd` (трасса, перегрузка, галерея, склад, фабрика — только сборка) и `scripts/sim/ore_line.gd` (`OreLine`: пуск, остановка, аварии, масса руды по секциям, энергия, сохранение). Руду берёт через `mining.set_rom`. Источники и допущения — `docs/IDEAS_REAL_MINES.md`.
- Погода: завеса дождя `shaders/rain_veil.gdshader`, дымка и пыль в воздухе `air_volume.gd`, молния `lightning.gd`, перистые облака `assets/textures/sky/cirrus.png` (`tools/town/cirrus.py`).
- Проверка сборки всех сценариев: сцена `scripts/dev/load_check.tscn` (автозагрузка `G` доступна, в отличие от `--check-only`). Рельеф в файл: `scripts/dev/height_dump.tscn -- --out=папка`.
- Одна постройка на настоящем рельефе без остального мира: `scripts/dev/mini_world.tscn -- --what=conveyor --views=x,y,z,yaw,pitch,dist[,fov];… --out=папка`, расчёт линии — `--sim=секунд`.
- Крупные модели: `meshes/generate_lods=false` в `.import`, если на плоских панелях пропадают грани.

## Правила GDScript (частые ошибки)
- `var x := <значение из Dictionary/Array/Variant>` не компилируется — пишите тип явно: `var x: float = d.k`.
- Не называйте функции именами встроенных (`sign`, `floor`, `range`, `free`…).
- Корутины: `await get_tree().create_timer(sec, false).timeout`; игровое время: 1 игровой час = 360 сим-секунд.
- Лямбды захватывают переменные по значению; не изменяйте в них внешние локальные примитивы.

## Параллельная работа (ВАЖНО)
Одновременно над проектом работают несколько агентов. Чтобы не испортить чужую работу:
- Свою систему пишите в НОВЫХ файлах. В общие файлы (main.gd, hud.gd, documents.gd, game_state.gd) вносите только маленькие точечные правки инструментом Edit, перечитывая файл непосредственно перед правкой. НИКОГДА не перезаписывайте общий файл целиком и не правьте его скриптами по старой копии.
- Не делайте git commit/push, не трогайте чужие файлы без необходимости.
- Ничего не выдумывайте за заказчика: каталожные номера, нормы и цены, которых нет в данных, помечайте как «расчётное/условное значение».
- Валюта — тенге (₸). Язык интерфейса и документов — русский.
