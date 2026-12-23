#!/bin/sh
# Коміт і пуш теки прогону; версійний ідентифікатор моделі в записах замінюється на «sonnet».
cd "$(dirname "$0")"
grep -rlIE 'claude-(sonnet|opus|haiku|fable)-[0-9]' . | xargs -r sed -i -E 's/claude-(sonnet|opus|haiku|fable)-[0-9][0-9-]*(\[1m\])?/\1/g'
git add -A . && git commit -qm "Записи-500, «після»: $1

Частина #7095

Co-Authored-By: Claude Sonnet 5.6 <noreply@anthropic.com>
Claude-Session: https://claude.ai/code/session_01FPQuiapJqDUPm4Xuzfq2pp" && git push -q 2>&1 | tail -1
