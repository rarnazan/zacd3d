#!/usr/bin/env bash
# Build every shot and render 3 test frames (start, middle, end) for checking.
cd "$(dirname "$0")/../.."
for n in ${@:-$(seq 1 24)}; do
  F=$(python3 -c "import sys;sys.path.insert(0,'scripts/elevator');from shotlist import frames;print(frames($n))")
  python3 scripts/elevator/status.py shot $n test
  python3 scripts/elevator/status.py step "Çekim $n kuruluyor ve test kareleri alınıyor"
  blender -b -P scripts/elevator/build_shot.py -- $n --test 2,$((F/2)),$((F-2)) > renders/previews/elevator/build_$n.log 2>&1
  if grep -q SHOT_DONE renders/previews/elevator/build_$n.log; then echo "shot $n ok"; else echo "shot $n FAILED"; python3 scripts/elevator/status.py shot $n build; fi
done
echo TESTS_DONE
