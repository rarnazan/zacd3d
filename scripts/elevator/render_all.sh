#!/usr/bin/env bash
# Render every shot's preview (resumable), then assemble the captioned preview film.
cd "$(dirname "$0")/../.."
OUT=renders/previews/elevator
python3 scripts/elevator/status.py phase render
for n in ${@:-$(seq 1 24)}; do
  d=$OUT/shot_$(printf %02d $n)
  F=$(python3 -c "import sys;sys.path.insert(0,'scripts/elevator');from shotlist import frames;print(frames($n))")
  find "$d" -name '[0-9]*.png' -size 0 -delete 2>/dev/null
  have=$(ls "$d" 2>/dev/null | grep -c '^[0-9].*\.png$')
  if [ "$have" -ge "$F" ]; then python3 scripts/elevator/status.py shot $n done; continue; fi
  python3 scripts/elevator/status.py shot $n render
  python3 scripts/elevator/status.py step "Çekim $n render ediliyor"
  blender -b -P scripts/elevator/build_shot.py -- $n > $OUT/render_$n.log 2>&1
  if grep -q SHOT_DONE $OUT/render_$n.log; then python3 scripts/elevator/status.py shot $n done; else echo "shot $n FAILED"; fi
done
python3 scripts/elevator/status.py step "Önizleme filmi birleştiriliyor (altyazılar)"
python3 scripts/elevator/assemble.py preview
python3 scripts/elevator/status.py phase review
python3 scripts/elevator/status.py step "Önizlemeler hazır: senin onayın bekleniyor"
echo ALL_DONE
