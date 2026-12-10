#!/usr/bin/env bash
# encode.sh <framesdir> <banda.wav> <duración_s> <out.mp4>  -> H.264 + AAC, fundido de audio de 0.7 s al final
set -e; F=$1; A=$2; D=$3; O=$4; FO=$(python3 -c "print(round($D-0.7,2))")
ffmpeg -y -loglevel error -framerate 30 -i "$F/f%05d.png" -i "$A" -map 0:v -map 1:a -c:v libx264 -preset slow -crf 19 \
  -pix_fmt yuv420p -c:a aac -b:a 192k -af "afade=t=out:st=$FO:d=0.7" -t "$D" -movflags +faststart "$O"
