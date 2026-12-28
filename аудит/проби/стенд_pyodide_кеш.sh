#!/bin/sh
# Офлайн-кеш Pyodide 0.26.4 для `рв6_стенд.js` (рядок 26 дошки).
#
# НАВІЩО. Стенд навмисне глушить усю мережу сторінки через `route()`: прилад
# міряє продукт, а не швидкість CDN. Єдиний виняток — `cdn.jsdelivr.net/pyodide/**`,
# і той віддається З ДИСКА, з теки, яку стенд бере четвертим аргументом
# (`ТЕКА_PYODIDE`). Поки тієї теки нема, сторінка дістає 404 на `pyodide.js`, і
# ЖОДНА звірка стенда не виконується (РВ-6 §5, БЕКЛОГ рядок 26 і §5). Цей скрипт
# наповнює теку один раз; далі стенд мережі не потребує взагалі.
#
# ЧОМУ ІМЕНА ЗМІННИХ І env ТУТ ЛАТИНИЦЕЮ, хоч усе решта кирилицею: `sh` (dash)
# не має кириличних імен змінних — ні в env, ні навіть у присвоєнні всередині
# скрипта. `ТЕКА=…` дає `not found`, а `ТЕКА_PYODIDE=… sh …` — rc 127 (виміряно
# 19.09.2026). Той самий урок уже записано в `zbirka.yml` про `LYUSTERKO_CATALOG`.
# Кирилична `ТЕКА_PYODIDE` лишається там, де вона працює, — аргументом стенда.
#
# Запуск:  sh аудит/проби/стенд_pyodide_кеш.sh /tmp/pyodide
# Друкує рядок на кожен файл і падає (rc 1), якщо бракує хоч одного.
#
# ДЖЕРЕЛА (#7565: CDN відповідав ранеру 403 і валив збірку). Ту саму версію 0.26.4 беруть по черзі:
# три хости jsdelivr, пакет `pyodide` з реєстру npm, офіційний випуск `pyodide-core` на GitHub. Файл із
# будь-якого джерела (і з кешу) мусить збігтися з контрольною сумою нижче. Змінюючи версію, заміни й суми.
# Адреси можна підмінити, щоб перевірити відмову джерела: `PYODIDE_CDN` (через пробіл), `PYODIDE_NPM`,
# `PYODIDE_GH`.
set -eu
DIR="${1:-${PYODIDE_DIR:-/tmp/pyodide}}"
CDN="${PYODIDE_CDN:-https://cdn.jsdelivr.net/pyodide/v0.26.4/full https://fastly.jsdelivr.net/pyodide/v0.26.4/full https://gcore.jsdelivr.net/pyodide/v0.26.4/full}"
NPM="${PYODIDE_NPM:-https://registry.npmjs.org/pyodide/-/pyodide-0.26.4.tgz}"
GH="${PYODIDE_GH:-https://github.com/pyodide/pyodide/releases/download/0.26.4/pyodide-core-0.26.4.tar.bz2}"
# Рівно ті п'ять файлів, які тягне воркер моста показу (4.1-Б-3): `pyodide.js` — `fetch` з
# `integrity`, і далі сам `loadPyodide` за `indexURL` (`ДЗЕРКАЛА_П` у `показ/воркер_міст.js`).
SUMS="c0069107621d5b942a659e737a12e774cc0451feaa2256f475d72e071d844ec7  pyodide.js
919560652ed3dad3707cb3a394785da1e046fb13dc0defa162058ff230cb7eed  pyodide.asm.js
b7e66a19427a55010ac3367c1b6c64b893f9826f783412945fdf0c3337f3bc94  pyodide.asm.wasm
72894522b791858b9d613ac786b951d8b5094035dcf376313ea24a466810f336  python_stdlib.zip
cd50b49de944c579045e122fe8628b31f9ce446379f032f36c05e273d38766e0  pyodide-lock.json"
mkdir -p "$DIR"
TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT

sum_ok() { [ -s "$1" ] && [ "$(sha256sum < "$1" | cut -d' ' -f1)" = "$2" ]; }

# `--retry-all-errors` ловить і збій DNS (rc 6): на ранері він бував разовим, і один такий збій
# валив шард «записаний живий шлях у Pyodide», а за ним — підсумок записаних сцен (#6055).
# Друге й третє значення: куди писати і звідки. У разі відмови лишає у `$why` відповідь джерела.
get() {
  if code="$(curl -fsSL --retry 2 --retry-delay 3 --retry-all-errors --retry-max-time 60 --connect-timeout 20 \
      --max-time 300 -w '%{http_code}' -o "$1" "$2" 2>"$TMP/err")"; then return 0; fi
  why="HTTP $code · $(tail -n 1 "$TMP/err")"
  rm -f "$1"; return 1
}

# Архів тягнеться один раз на запуск; невдала спроба теж запам'ятовується.
from_archive() { # $1 назва джерела, $2 адреса, $3 тека всередині архіву, $4 файл
  if [ ! -f "$TMP/$1.arc" ] && [ ! -f "$TMP/$1.why" ]; then
    get "$TMP/$1.arc" "$2" || echo "$why" > "$TMP/$1.why"
  fi
  if [ -f "$TMP/$1.why" ]; then why="$(cat "$TMP/$1.why")"; return 1; fi
  tar -xOf "$TMP/$1.arc" "$3/$4" > "$DIR/$4.частина" 2>"$TMP/err" || { why="архів: $(tail -n 1 "$TMP/err")"; return 1; }
}

# Приймає `$DIR/$f.частина`, лише коли сума збіглась.
accept() { # $1 звідки
  if sum_ok "$DIR/$f.частина" "$want"; then
    mv "$DIR/$f.частина" "$DIR/$f"; echo "  + $f стягнуто ($(wc -c < "$DIR/$f") Б) · $1"; return 0
  fi
  echo "    $f · $1: не та контрольна сума"; rm -f "$DIR/$f.частина"; return 1
}

fetch() {
  for base in $CDN; do
    if get "$DIR/$f.частина" "$base/$f"; then accept "$base" && return 0
    else echo "    $f · $base: $why"; fi
  done
  if from_archive npm "$NPM" package "$f"; then accept "$NPM" && return 0
  else echo "    $f · $NPM: $why"; rm -f "$DIR/$f.частина"; fi
  if from_archive github "$GH" pyodide "$f"; then accept "$GH" && return 0
  else echo "    $f · $GH: $why"; rm -f "$DIR/$f.частина"; fi
  return 1
}

miss=0
for f in pyodide.js pyodide.asm.js pyodide.asm.wasm python_stdlib.zip pyodide-lock.json; do
  want="$(printf '%s\n' "$SUMS" | awk -v f="$f" '$2 == f { print $1 }')"
  if sum_ok "$DIR/$f" "$want"; then echo "  = $f уже в кеші ($(wc -c < "$DIR/$f") Б)"; continue; fi
  rm -f "$DIR/$f"
  fetch || { echo "  ✗ $f НЕ стягнуто"; miss=$((miss + 1)); }
done
echo "кеш Pyodide 0.26.4: $DIR · бракує $miss"
[ "$miss" -eq 0 ]
