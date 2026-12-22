# Проба «міра»: де річ лежить на тілі, виміряне на фото

Сторінка для читання — `СПОСІБ.md`.

- `міра.py` — проба: `вибірка` (жереб пар → `вибірка.json`), `міряти` (→ `виміри.json`: числа кожного кадру або
  причина, з якої кадр не міряється), `лічба` (→ `лічба.json`: пари тієї самої речі, вимір і чинний код), `звірка`
  (→ `звірка.json`: сукні з довжиною виробу й зростом моделі від крамниці, виміряне проти її числа).
- `рисунок.py` → `рисунок.json` — розмір плями рисунка в сантиметрах, лінійкою є тіло на фото: перша спроба, за
  світлотою. `рисунок.py --барва` → `рисунок-барва.json` — друга, за барвою; не краща.
- `блиск.py` → `блиск.json` — блиск із яскравості пікселів на тих самих кадрах: не міра.
- Прилади (відкриті, у репозиторій не кладуться, лежать у `/tmp/mira`):
  - точки тіла — MediaPipe Pose,
    `https://storage.googleapis.com/mediapipe-models/pose_landmarker/pose_landmarker_heavy/float16/latest/pose_landmarker_heavy.task`;
  - карта одягу — SegFormer B2, розбір одягу,
    `https://huggingface.co/mattmdjaga/segformer_b2_clothes/resolve/main/onnx/model.onnx` → `segformer.onnx`;
  - карта шкіри — сегментатор MediaPipe,
    `https://storage.googleapis.com/mediapipe-models/image_segmenter/selfie_multiclass_256x256/float32/latest/selfie_multiclass_256x256.tflite`.
  - пакунки Python: `mediapipe`, `onnxruntime`, `opencv-python-headless`; системна бібліотека `libegl1`.
- Фото крамниць беруться за адресами із записів у `/tmp/mira/foto`, прочитане приладами — у `/tmp/mira/cache`; у
  репозиторії їх нема.
- Порядок щаблів чинної довжини лічба бере з `грамотно/поля.py`.
