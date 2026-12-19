#!/bin/sh
# Прогін #6618: усі сцени послідовно. Лог — прогін.лог
R=/home/user/kod-shi-data
cd "$R/аудит/проби/Розмова-суд-знайденого-6618" || exit 1
SHA=$(git -C "$R" rev-parse HEAD)
for P in z1 z2; do echo "== знайдене $P $(date -u +%T)"; timeout 900 sh run_сцени.sh сцена_знайдене.js "$P" x; echo rc=$?; done
echo "== с1 (27) $(date -u +%T)"; timeout 1500 sh run_сцени.sh сцена_1_день.js с1 x; echo rc=$?
echo '[["ж4_знайди_спідницю_паєтки","розмова","ПІСЛЯ_2"],["ж4_купити_яку_з_двох","повне +фото","ПІСЛЯ_1"]]' > /tmp/с2.json
echo "== ж4 ×2 $(date -u +%T)"; ZHYVA=sonnet timeout 1500 python3 "$R/аудит/проби/драйвер_хмарного_прогону.py" "$R/аудит/проби/Розмова-суд-знайденого-6618" /tmp/с2.json 0 1 "$SHA"; echo rc=$?
echo "== кінець $(date -u +%T)"
