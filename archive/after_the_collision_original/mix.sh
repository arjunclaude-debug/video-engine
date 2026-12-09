#!/bin/sh
# usage: mix.sh en|hi "Output name.mp4"
L=$1; O=out_$L
ls $O/[0-9][0-9]_*.mp4 | grep -v tmp | sort | sed "s#^#file '$PWD/#; s#\$#'#" > $O/list.txt
ffmpeg -y -loglevel error -f concat -safe 0 -i $O/list.txt -c copy $O/video.mp4
ffmpeg -y -loglevel error -i $O/video.mp4 -i $O/voice.wav -i $O/pad.wav -filter_complex \
"[1:a]aresample=44100,pan=stereo|c0=c0|c1=c0,asplit[v1][v2];[2:a]aresample=44100,volume=0.55,lowpass=f=3000[m];[m][v1]sidechaincompress=threshold=0.03:ratio=8:attack=20:release=400[md];[md][v2]amix=inputs=2:normalize=0:duration=first,loudnorm=I=-16:TP=-1.5:LRA=11[a]" \
-map 0:v -map "[a]" -c:v copy -c:a aac -b:a 192k -shortest "$O/$2"
