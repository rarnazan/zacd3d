#!/usr/bin/env bash
# Renders the 8-second look test in all 5 looks, then makes one MP4 per look
# and a side-by-side comparison. Progress goes to renders/previews/looks/status.json
set -u
cd "$(dirname "$0")/../.."
OUT=renders/previews/looks
LOOKS="clay cinematic toon paper xray"
mkdir -p "$OUT"
[ -f "$OUT/status.json" ] || echo '{}' > "$OUT/status.json"

status() {  # status <key> <field> <value>
  python3 - "$OUT/status.json" "$1" "$2" "$3" <<'EOF'
import json, sys, time
p, key, field, val = sys.argv[1:]
d = json.load(open(p))
if key.startswith("_"):
    d[key] = val
else:
    e = d.setdefault(key, {})
    e[field] = time.time() if val == "now" else val
json.dump(d, open(p, "w"))
EOF
}

for L in $LOOKS; do
  # resume support: skip finished looks, keep frames already rendered
  if [ -f "$OUT/$L.mp4" ]; then continue; fi
  mkdir -p "$OUT/$L"
  status "$L" state run; status "$L" start now; status _step "" "$L görünümü render ediliyor"
  blender -b -P scripts/looks/look_test.py -- "$L" > "$OUT/$L.log" 2>&1
  status _step "" "$L videosu birleştiriliyor"
  if [ "$L" = clay ]; then  # rendered on twos: 15 images per second, each shown twice
    ffmpeg -v error -y -framerate 15 -pattern_type glob -i "$OUT/$L/[0-9]*.png" -r 30 -c:v libx264 -pix_fmt yuv420p -crf 18 "$OUT/$L.mp4"
  else
    ffmpeg -v error -y -framerate 30 -pattern_type glob -i "$OUT/$L/[0-9]*.png" -c:v libx264 -pix_fmt yuv420p -crf 18 "$OUT/$L.mp4"
  fi
  status "$L" state done; status "$L" video "$OUT/$L.mp4"
done

status _step "" "Karşılaştırma videosu hazırlanıyor"
ffmpeg -v error -y $(for L in $LOOKS; do printf -- "-i $OUT/$L.mp4 "; done) \
  -filter_complex "[0]scale=216:384[a];[1]scale=216:384[b];[2]scale=216:384[c];[3]scale=216:384[d];[4]scale=216:384[e];[a][b][c][d][e]hstack=5" \
  -c:v libx264 -pix_fmt yuv420p -crf 18 "$OUT/all_looks_side_by_side.mp4"
status _final "" done
status _step "" "Hepsi bitti"
echo ALL_DONE
