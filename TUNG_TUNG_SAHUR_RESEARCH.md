# Tung Tung Tung Sahur — Ресерч, референсы и 3D-план (Three.js + Blender)

## 1. Кратко о персонаже и происхождении

- **Имя:** *Tung Tung Tung Sahur* (также *Triple T*, *T³*).
- **Происхождение:** Вирусный мем, созданный индонезийским автором Fernanda Bagas Indrastata (**Noxa**, `@noxaasht`) с помощью DALL-E в феврале 2025 года. Позже стал одним из самых известных персонажей волны «Italian brainrot», несмотря на чисто индонезийские корни.
- **Культурный смысл:** *«Tung tung tung»* — звукоподражание ударам по традиционному индонезийскому щелевому деревянному барабану **kentongan** (или колотушке *pentungan*), которым во время Рамадана будят людей на предутренний приём пищи (*sahur*). По мему, если позвать человека три раза и он не проснётся — приходит эта деревянная фигура с битой.
- **Юридический статус:** Оригинальное изображение сгенерировано ИИ и широко используется как public-domain интернет-мем (доступно на Wikimedia Commons).

---

## 2. Собранные референсные фото

Все файлы сохранены локально в папке [`references/tung-tung-sahur/`](./references/tung-tung-sahur/):

### 2.0 Студийный рендер коллекционной фигурки ($500 Edition)
![Коллекционная фигурка Tung Tung Tung Sahur](./references/tung-tung-sahur/collectible_figure.jpg)
- **Файл:** [`collectible_figure.jpg`](./references/tung-tung-sahur/collectible_figure.jpg)

### 2.1 Оригинальное изображение мема (Wikimedia Commons, 1170×1180 PNG)
![Оригинал Tung Tung Tung Sahur](./references/tung-tung-sahur/01_tung_tung_sahur_original.png)
- **Файл:** [`01_tung_tung_sahur_original.png`](./references/tung-tung-sahur/01_tung_tung_sahur_original.png)
- **Что важно для 3D:**
  - Длинное вертикальное деревянное тело (*kentongan*) с едва заметным расширением в районе щёк и слегка купольной верхушкой.
  - Огромные круглые немигающие глаза с тёмными веками/ободком, крупными зрачками и яркими бликами.
  - Густые изогнутые тёмные брови, вытянутый округлый нос и широкая застывшая улыбка.
  - Непропорционально тонкие руки и ноги, большие босые ступни с 5 растопыренными пальцами.
  - В правой руке — крупная деревянная бита (удлинённый *pentungan*).
  - Свет сцены: **тёплый жёлто-оранжевый фонарь** (*pos ronda* сзади слева) + контрастная ночная темнота.

### 2.2 Настоящий индонезийский kentongan с колотушкой (Wikimedia Commons)
![Индонезийский kentongan и pentungan](./references/tung-tung-sahur/02_kentongan_pentungan_ref.jpg)
- **Файл:** [`02_kentongan_pentungan_ref.jpg`](./references/tung-tung-sahur/02_kentongan_pentungan_ref.jpg)
- **Что важно для 3D:** Фактура состаренного дерева (тик/махагон), вертикальные волокна, сучки, матово-сатиновый отблеск.

### 2.3 Низкополигональный 3D-референс (T-pose, Steal a Brainrot Wiki)
![3D-референс в T-pose](./references/tung-tung-sahur/03_tung_cutout.webp)
- **Файл:** [`03_tung_cutout.webp`](./references/tung-tung-sahur/03_tung_cutout.webp)
- **Что важно для 3D:** Удобен для проверки пропорций рук/ног относительно туловища и крепления биты.

---

## 3. Пропорции и анатомия для моделирования

| Часть тела | Пропорции (от полной высоты) | Материал / особенности |
|---|---|---|
| Туловище (*kentongan*) | ~55% высоты, вытянутый цилиндр с лёгким уплощением по глубине (`Z`) | Тёплый тик (`#a86228`–`#c98541`), вертикальные волокна, 2–3 тёмных сучка |
| Лицо | Верхние 25–30% туловища, чуть выступает вперёд | Крупные глаза (sclera `#f7f4ef`), гигантские зрачки, толстые брови, скульптурный нос, статичная улыбка |
| Руки | Тонкие цилиндрические палки с круглыми локтями и ладонями | Крепятся сбоку на уровне ~62% высоты туловища |
| Бита (*pentungan*) | Почти равна длине туловища, сильно расширяется к концу | Более тёмное дерево (`#8d4e1e`), закруглённая пятка и широкий колпачок |
| Ноги | ~35–40% высоты, тонкие, с заметными коленями | Переходят в непропорционально крупные босые ступни |
| Ступни | Длинные, плоские, по 5 раздельных пальцев | Обеспечивают комичный контраст и устойчивый силуэт |

---

## 4. Анимация по референсу Hugo Hilaire (`https://youtu.be/1J-q8iX_Lv8`)

Снята раскадровка (16 кадров) через `yt-dlp` + `ffmpeg`, сохранена в [`references/hugo-dance/contact_sheet.jpg`](./references/hugo-dance/contact_sheet.jpg). Оба рига (**Three.js** и **Blender 5.3**) обновлены раздельными шарнирами бедра, колена и стопы для точного 16-тактного цикла (192 кадра @ 24 fps / ~8 сек):

![Раскадровка Hugo Hilaire](./references/hugo-dance/contact_sheet.jpg)

| Frog Squat (кадр 1) | Knock-Knees (кадр 49) | Shrug Pop (кадр 121) | Side-Kick Scoop (кадр 169) |
|---|---|---|---|
| ![Frog Squat](./blender/hugo_01_frog_squat.png) | ![Knock-Knees](./blender/hugo_02_knock_knees.png) | ![Shrug Pop](./blender/hugo_03_shrug_pop.png) | ![Side-Kick Scoop](./blender/hugo_04_side_kick_scoop.png) |

---

## 5. Реализованные версии (обе готовы!)

### Версия 1 — Three.js (процедурная, встроена в hero)
- **Встроен в главную страницу:** [`index.html`](./index.html) (`#hero3dCanvas`, режим **`Sahur`** по умолчанию).
- **Отдельная студия-просмотрщик:** [`threejs/tung-tung-sahur.html`](./threejs/tung-tung-sahur.html) (с `OrbitControls`, ползунком скорости, паузой, индикатором ударов `TUNG! / SAHUR!` и переключателем между Three.js и Blender `.glb`).
- **Свет под палитру сайта:** тёплый ключевой свет (`#ffd099`, отсылка к фонарю *pos ronda*) + холодный синий контровой (`#5ea0ff`, акцент `olzhas.app` `#4f8ff7`).
- **Процедурная текстура дерева:** генерируется на Canvas 256×512 (вертикальные волокна и сучки) без внешних картинок.
- **Интерактив:** параллакс за мышью + вращение перетаскиванием.
- **Переключатель в HUD снизу справа:** `Sahur` | `Blender` | `Torus` | `Geodesic` | `Lorenz`.

### Версия 2 — Blender 5.3 (процедурный генератор + `.blend` + `.glb` + Cycles-рендеры)
- **Скрипт сборки и анимации:** [`blender/build_tung_tung_sahur.py`](./blender/build_tung_tung_sahur.py)
- **Сцена Blender:** [`blender/tung_tung_sahur.blend`](./blender/tung_tung_sahur.blend) (процедурный шейдер `ShaderNodeTexWave` + `ShaderNodeTexNoise`, освещение, камера, ключевые кадры 1–96 @ 24 fps).
- **Экспорт для веба:** [`blender/tung_tung_sahur.glb`](./blender/tung_tung_sahur.glb) (с запечённой анимацией).
- **Скрипт рендера превью:** [`blender/render_previews.py`](./blender/render_previews.py)

#### Превью Blender 5.3 (Cycles CPU)
| Стойка (кадр 1) | Замах (кадр 48) | Удар (кадр 56) |
|---|---|---|
| ![Blender Front](./blender/render_front.png) | ![Blender Swing](./blender/render_swing.png) | ![Blender Impact](./blender/render_impact.png) |

> [!TIP]
> Чтобы режим **`Blender`** (загрузка `blender/tung_tung_sahur.glb` через `GLTFLoader`) работал в браузере без ошибок CORS, открывайте папку через локальный сервер:
> ```powershell
> cd "C:\Users\aurabook\OneDrive\Desktop\EASY WIn"
> python -m http.server 8000
> ```
> При открытии `index.html` напрямую через `file://` автоматически работает процедурная версия **Three.js**.

---

## 6. Проверка и источники

- [Wikipedia — Tung Tung Tung Sahur](https://en.wikipedia.org/wiki/Tung_Tung_Tung_Sahur)
- [Wikimedia Commons — Full image of Tung Tung Tung Sahur.png](https://commons.wikimedia.org/wiki/File:Full_image_of_Tung_Tung_Tung_Sahur.png)
- [Wikimedia Commons — Otuk atau pentungan besar 2.jpg](https://commons.wikimedia.org/wiki/File:Otuk_atau_pentungan_besar_2.jpg)
- [Know Your Meme — Tung Tung Tung Sahur](https://knowyourmeme.com/memes/tung-tung-tung-sahur)
