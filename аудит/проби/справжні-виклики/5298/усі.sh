cd "C:/Users/Admin/claude-run/w/20261204-191330-d5c3b81f0714/build"
export PYTHONUTF8=1 PYTHONIOENCODING=utf-8
W="C:/Users/Admin/claude-run/w/20261204-191330-d5c3b81f0714"
export NODE_OPTIONS="--require $W/tmp/capture.js"
run() { # назва сцена
  CAPTURE_DIR="$W/out/зах_$1" python ../tmp/обгортка/лише_розмова.py . /c/Users/Admin/stend-nout/pyodide ../out/$1 --сцена $2 > ../out/$1.log 2>&1
  echo "$1 rc=$? $(date -u +%T)" >> ../out/done.txt
}
for i in 1 2 3 4 5; do run m8_$i ж7_мінус_вісім_пішки; done
run p2_1 ж7_смуга_плюс_2
echo ALL >> ../out/done.txt
