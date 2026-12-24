#!/bin/sh
# Версійні ідентифікатори моделей у записах — на «sonnet»/«haiku»/«opus» (у репозиторій вони не йдуть).
cd "$(dirname "$0")"
grep -rlIE 'claude-(sonnet|haiku|opus)-[0-9]' . | while read -r f; do
  sed -i -E 's/claude-(sonnet|haiku|opus)-[0-9][0-9a-z.-]*(\[1m\])?/\1/g' "$f"
done
