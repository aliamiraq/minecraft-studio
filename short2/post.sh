#!/usr/bin/env bash
# Combine rendered segments + synthesized audio + end card. Usage: short2/post.sh parts_dir out.mp4
set -e
PARTS=$1; OUT=$2
F=/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf
ls $PARTS/seg_*.mp4 | sort | sed "s/^/file '/; s/$/'/" > list.txt
ffmpeg -y -loglevel error -f concat -safe 0 -i list.txt -c copy raw.mp4
W=$(ffprobe -v error -select_streams v -show_entries stream=width -of csv=p=0 raw.mp4)
python3 short2/audio.py audio.wav
S=$(echo "$W/1080" | bc -l)
fs() { printf "%.0f" $(echo "$1*$S" | bc -l); }
ffmpeg -y -loglevel error -i raw.mp4 -i audio.wav -filter_complex "\
[0:v]fps=30,tpad=stop_mode=add:stop_duration=3:color=black,trim=0:22,setpts=PTS-STARTPTS,\
drawbox=x=0:y=0:w=iw:h=ih:color=white@0.9:t=fill:enable='between(t,8.0,8.07)',\
drawbox=x=0:y=0:w=iw:h=ih:color=white@0.45:t=fill:enable='between(t,8.07,8.14)',\
drawbox=x=0:y=0:w=iw:h=ih:color=black:t=fill:enable='gte(t,20.2)',\
noise=alls=6:allf=t,vignette=PI/5,\
drawtext=fontfile=$F:text='HE TOUCHED':fontsize=$(fs 96):fontcolor=white:borderw=$(fs 6):bordercolor=black:x=(w-tw)/2:y=h*0.40:enable='gte(t,20.4)',\
drawtext=fontfile=$F:text='THE WRONG CAT.':fontsize=$(fs 110):fontcolor=0xff7a1a:borderw=$(fs 7):bordercolor=black:x=(w-tw)/2:y=h*0.47:enable='gte(t,20.9)',\
drawtext=fontfile=$F:text='meow.':fontsize=$(fs 54):fontcolor=0xcccccc:x=(w-tw)/2:y=h*0.58:enable='gte(t,21.4)'[v]" \
  -map "[v]" -map 1:a -c:v libx264 -preset slow -crf 17 -pix_fmt yuv420p -c:a aac -b:a 192k -t 22 -movflags +faststart $OUT
ffprobe -v error -show_entries format=duration,size -of compact $OUT
