# Проба «міра»: край речі, виміряний на фото

Сторінка для читання — `СПОСІБ.md`.

- `міра.py` — проба: `вибірка` (жереб пар → `вибірка.json`), `міряти` (→ `виміри.json`: числа кожного кадру або
  причина, з якої кадр не міряється), `лічба` (→ `лічба.json`: пари тієї самої речі, вимір і чинний код).
- Прилади (відкриті, у репозиторій не кладуться, лежать у `/tmp/mira`):
  - точки тіла — MediaPipe Pose,
    `https://storage.googleapis.com/mediapipe-models/pose_landmarker/pose_landmarker_heavy/float16/latest/pose_landmarker_heavy.task`;
  - карта одягу — SegFormer B2, розбір одягу,
    `https://huggingface.co/mattmdjaga/segformer_b2_clothes/resolve/main/onnx/model.onnx` → `segformer.onnx`.
  - пакунки Python: `mediapipe`, `onnxruntime`, `opencv-python-headless`; системна бібліотека `libegl1`.
- Фото крамниць беруться за адресами із записів у `/tmp/mira/foto`; у репозиторії їх нема.
- Порядок щаблів чинної довжини лічба бере з `грамотно/поля.py`.
