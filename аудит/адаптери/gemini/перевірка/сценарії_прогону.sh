#!/usr/bin/env bash
# Стенд обгортки М.2 без Windows (pwsh 7, git, python3): локальний «origin», фальшивий agy (fake_agy.py) і claude.
# Один сценарій: сценарії_прогону.sh <тека> <сценарій fake_agy> <stream|print> [модель]; pwsh — змінна PWSH.
# Усі 14: for s in "a abandon_then_done stream" "b github stream" "c github_renamed stream" "d wrapper stream" \
#   "e blocked stream" "f wrong_sha stream" "g dirty stream" "h never stream" "i hang stream" "j die stream" \
#   "k nothing stream" "l abandon_then_done print" "m hang print" "n abandon_then_done stream bad-model"; do
#   set -- $s; ./сценарії_прогону.sh "$@" 2>/dev/null | grep 'GEMINI ОБГОРТКА'; done
set -u
H=$(cd "$(dirname "$0")" && pwd); . "$H/середовище.sh"
PW="${PWSH:-pwsh}"
SRC=$(cd "$H/.." && pwd)
# Без аргументів — усі випадки стенда; з аргументами — один прогін для сусідніх стендів.
if [ "$#" -eq 0 ]; then
  BAD=0
  while read -r name scenario mode want model; do
    LOG=$(mktemp "${TMPDIR:-/tmp}/prohin.XXXXXX")
    bash "$0" "ci-$name" "$scenario" "$mode" "${model:-gemini-3.8-flash-high}" > "$LOG" 2>&1
    RC=$?
    if [ "$want" = ГОТОВО ]; then
      EXPECT='GEMINI ОБГОРТКА: ГОТОВО gemini/М.2-проба-обгортки '
    else
      EXPECT="GEMINI ОБГОРТКА: ЗАБЛОКОВАНО gemini/М.2-проба-обгортки $want"
    fi
    GOT=$(delivered "${TMPDIR:-/tmp}/gemini-obhortka/ci-$name/claude.log" 2>/dev/null)
    if [ "$RC" -eq 0 ] && [[ "$GOT" == *"$EXPECT"* ]]; then
      echo "  ✓ $name ($scenario, $mode)"
    else
      echo "  ✗ $name ($scenario, $mode), код $RC, очікування $want"
      cat "$LOG"
      BAD=1
    fi
    rm -f "$LOG"
  done <<'CASES'
a abandon_then_done stream ГОТОВО
b github stream GITHUB_DIR
c github_renamed stream GITHUB_DIR
d wrapper stream WRAPPER_FILES
e blocked stream BLOCKED_PUBLISHED
f wrong_sha stream ГОТОВО
g dirty stream ГОТОВО
h never stream NO_REPORT
i hang stream ГОТОВО
j die stream ГОТОВО
k nothing stream BLOCKED
l abandon_then_done print ГОТОВО
m hang print TIMEOUT_PUBLISHED
n abandon_then_done stream MODEL_INVALID bad-model
o error_after_report stream ГОТОВО
p error_after_report print ГОТОВО
q error_plain stream AGY_ERROR
r print_timeout stream ГОТОВО
s print_timeout_die stream AGY_ERROR_PUBLISHED
CASES
  # t: обрив мережі посеред ходу agy (01.12) — не AGY_ERROR: позначка чекає мережі (інтервал проходу), повтор — той самий
  # прогін у тій самій копії з догонкою в ту саму розмову (умови перевіряє fake_agy, інакше ЗАБЛОКОВАНО); /usage без
  # мережі (03.12) — NETWORK, не QUOTA. Повтор бере той самий або наступний запуск планувальника (гачок).
  LOG=$(mktemp "${TMPDIR:-/tmp}/prohin.XXXXXX")
  FAKE_USAGE=network EXTRA='{"PollMinutes":0.05}' bash "$0" ci-t network stream gemini-3.8-flash-high \
    'sleep 5; FAKE_USAGE=ok "$PW" -NoProfile -File "$(wp "$H/side.ps1")" -Script "$(wp "$SRC/gemini_run.ps1")" -ArgsJson "$GA"' > "$LOG" 2>&1
  RC=$?; T="${TMPDIR:-/tmp}/gemini-obhortka/ci-t"
  GOT=$(delivered "$T/claude.log" 2>/dev/null)
  if [ "$RC" -eq 0 ] && [[ "$GOT" == *'GEMINI ОБГОРТКА: ГОТОВО gemini/М.2-проба-обгортки '* ]] && [[ "$GOT" != *AGY_ERROR* ]] \
    && grep -q 'квота: agy /usage -> 1 (NETWORK)' "$T/runs/wrapper.log" && ! grep -q '/usage -> 1 (QUOTA)' "$T/runs/wrapper.log" \
    && grep -q 'лишається: чекає мережі' "$T/runs/wrapper.log" && grep -q 'повтор після обриву мережі у копії' "$T/runs/wrapper.log" \
    && [ "$(grep -c -- '--conversation' "$T/fake/argv.log")" -ge 1 ]; then
    echo "  ✓ t (network, stream): NETWORK — чекання, та сама копія й розмова; /usage без мережі — NETWORK"
  else
    echo "  ✗ t (network, stream), код $RC"; cat "$LOG"; BAD=1
  fi
  rm -f "$LOG"
  exit "$BAD"
fi
NAME=$1; SC=$2; MODE=$3; MODEL=${4:-gemini-3.8-flash-high}; HOOK=${5:-}
W="${TMPDIR:-/tmp}/gemini-obhortka/$NAME"; rm -rf "$W"; mkdir -p "$W"/{fake,runs,out,pub}
SLUG='М.2-проба-обгортки'
export GIT_AUTHOR_NAME=t GIT_AUTHOR_EMAIL=t@x GIT_COMMITTER_NAME=t GIT_COMMITTER_EMAIL=t@x
git init -q --bare "$W/origin.git"
git clone -q "$W/origin.git" "$W/seed" 2>/dev/null
cd "$W/seed"; git checkout -q -b main
mkdir -p аудит/наряди аудит/адаптери/gemini .github/workflows
printf 'Т | наряд\n\n%sЗроби щось.\n%s' "${TASK_ROLE:+Роль — $TASK_ROLE (\`аудит/$TASK_ROLE.md\`), ядро — \`AGENTS.md\`. Наряд самодостатній.
}" "${TASK_TAIL:-}" > "аудит/наряди/$SLUG.md"
printf '| роль | сесія |\n|---|---|\n| диспетчер | session_01TEST (ДИСПЕТЧЕР) | x |\n' > аудит/СТАН.md
echo 'on: push' > .github/workflows/x.yml; echo '#' > аудит/адаптери/gemini/gemini_publish.ps1
[ -n "${CHAIN_JSON:-}" ] && printf '%s' "$CHAIN_JSON" > аудит/адаптери/gemini/ланцюг.json  # ланцюг.json на origin/main: пауза Codex (codex_pause_until)
git add -A; git commit -q -m init; git push -q origin main
git push -q origin "main:refs/heads/gemini-queue/$SLUG/$MODEL/1"
cd "$W"; git clone -q origin.git clone; git -C clone config user.name g; git -C clone config user.email g@x
export FAKE_SCENARIO=$SC FAKE_STATE="$(wp "$W/fake")" FAKE_CLAUDE_LOG="$(wp "$W/claude.log")" FAKE_RUNS="$(wp "$W/runs")"
export CODEX_HOME="$(wp "$W/codexhome")"  # журнал сесій фальшивого Codex — у теці прогону, не в профілі
GA=$($PY -c "import json,os;print(json.dumps({**dict(RepoDir='$(wp "$W/clone")',RunsDir='$(wp "$W/runs")',OutDir='$(wp "$W/out")',RepoUrl='$(wp "$W/origin.git")',AgyExe='$(stub fake_agy)',CodexExe='$(stub fake_codex)',Mode='$MODE',TurnMinutes=0.05,TotalMinutes=0.5,MaxNudges=3),**json.loads(os.environ.get('EXTRA','{}'))}))")
"$PW" -NoProfile -File "$(wp "$H/side.ps1")" -Script "$(wp "$SRC/gemini_run.ps1")" -ArgsJson "$GA"; echo "gemini exit=$?"
[ -n "$HOOK" ] && (cd "$W" && eval "$HOOK")
PA=$($PY -c "import json;print(json.dumps(dict(WorkDir='$(wp "$W/pub")',OutDir='$(wp "$W/out")',RepoUrl='$(wp "$W/origin.git")',ClaudeExe='$(stub fake_claude)',SendRetryDelaySeconds=0)))")
"$PW" -NoProfile -File "$(wp "$H/side.ps1")" -Script "$(wp "$SRC/gemini_publish.ps1")" -ArgsJson "$PA"; echo "publish exit=$?"
echo "--- out:"; ls "$W/out"; cat "$W"/out/*.json 2>/dev/null | grep -v heartbeat; echo
echo "--- wrapper.log:"; cat "$W/runs/wrapper.log"
echo "--- publish.log:"; cat "$W/pub/publish.log" 2>/dev/null
echo "--- claude:"; cat "$W/claude.log" 2>/dev/null
echo "--- origin gemini/:"; git -C "$W/origin.git" for-each-ref --format='%(refname) %(objectname)' refs/heads/gemini/

exit 0
