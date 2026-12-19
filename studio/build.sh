#!/bin/bash
# Повна збірка епізоду спільним рушієм. Запуск у теці епізоду:
#   bash <studio>/build.sh OUT.mp4 [--tts] [--tune] [--asr]
#     --tts   синтезувати змінені репліки (tts.py кешує незмінені)
#     --tune  автопідбір вимови проблемних реплік (tune.py)
#     --asr   після збірки перевірити озвучку Whisper (asr_check.py -> asr_report.txt)
# Кроки: [tts] -> [tune] -> polish (чистка й вирівнювання голосу) -> timeline -> audio (−14 LUFS, 2 проходи)
#        -> кадри паралельно на всі ядра -> mp4 (відео не перестискається, звук AAC 192k).
set -e
STUDIO="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
export PYTHONPATH="$STUDIO:$PYTHONPATH"
OUT=${1:-out.mp4}; shift || true
for a in "$@"; do
  case $a in
    --tts) python3 "$STUDIO/voice/tts.py" ;;
    --tune) python3 "$STUDIO/voice/tune.py" ;;
  esac
done
python3 "$STUDIO/voice/polish.py" > polish.log
python3 timeline.py > timeline.log
python3 audio.py
M=$(ffmpeg -hide_banner -i mix_raw.wav -af loudnorm=I=-14:TP=-1.5:LRA=11:print_format=json -f null - 2>&1 | sed -n '/^{/,/^}/p')
g(){ echo "$M" | python3 -c "import json,sys;print(json.load(sys.stdin)['$1'])"; }
ffmpeg -v error -y -i mix_raw.wav -af "loudnorm=I=-14:TP=-1.5:LRA=11:measured_I=$(g input_i):measured_TP=$(g input_tp):measured_LRA=$(g input_lra):measured_thresh=$(g input_thresh):offset=$(g target_offset):linear=true" -ar 48000 -ac 2 mix.wav
TOTAL=$(python3 -c "import json;print(json.load(open('timeline.json'))['total'])")
FPS=$(python3 -c "import json;print(json.load(open('timeline.json'))['fps'])")
N=$(python3 -c "import math;print(math.ceil($TOTAL*$FPS))")
P=${JOBS:-$(nproc)}; STEP=$(( (N + P - 1) / P ))
mkdir -p parts; : > parts/list.txt
for i in $(seq 0 $((P-1))); do
  A=$((i*STEP)); B=$(( (i+1)*STEP < N ? (i+1)*STEP : N ))
  [ $A -ge $B ] && continue
  python3 render.py frames $A $B parts/p$i.mp4 &
  echo "file 'p$i.mp4'" >> parts/list.txt
done
wait
ffmpeg -v error -y -f concat -safe 0 -i parts/list.txt -i mix.wav -map 0:v -map 1:a -c:v copy -c:a aac -b:a 192k -shortest "$OUT"
for a in "$@"; do [ "$a" = "--asr" ] && python3 "$STUDIO/voice/asr_check.py"; done
echo "built $OUT ($TOTAL s)"
