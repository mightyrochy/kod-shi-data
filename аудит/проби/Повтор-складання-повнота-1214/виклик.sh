#!/bin/bash
# Один виклик моделі: виклик.sh <сцена> <стар|нов> <номер 1..4>. Запит — запити/<сцена>__<варіант>.json (як є, на вхід).
# Прапори й системний текст — як у аудит/проби/хмара-проба-1211/сервер_claude.py; нейтральна тека (CLAUDE.md не підхоплюється).
set -u
ROOT="$(cd "$(dirname "$0")" && pwd)"
S="$1"; V="$2"; N="$3"
SYS="You are the model behind a mobile styling app. The user message is the application prompt, verbatim. Do exactly what it asks and output only the answer it asks for: raw JSON with no code fence when it asks for JSON, plain prose when it asks for prose. No preamble, no commentary, no tools, no questions back."
WD=$(mktemp -d /tmp/claude-povtor-XXXXXX)
cd "$WD"
CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC=1 timeout 600 claude -p --model sonnet --tools "" --strict-mcp-config \
  --no-session-persistence --output-format json --system-prompt "$SYS" \
  < "$ROOT/запити/${S}__${V}.json" > "$ROOT/відповіді/${S}__${V}__${N}.json" 2> "$ROOT/відповіді/${S}__${V}__${N}.err"
echo "rc=$? ${S} ${V} ${N}"
rm -rf "$WD"
