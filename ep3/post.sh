#!/usr/bin/env bash
# EP3 post: concat segments (real 60 fps) + committed audio (ep3/ep3_audio.wav from ep3/audio.py) + one short red EDGE flash
# on the reveal hit (15.2 s) + title FOLLOW THE PAWS. (26.8-28.4 s). No fades: seamless loop. 30 s.
# Usage: ep3/post.sh parts_dir out.mp4 [short|long]
set -e
PARTS=$1; OUT=$2; CAM=${3:-short}
F=/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf
if [ "$CAM" = "long" ]; then W=1920; H=1080; FS=78; TY=0.14; else W=1080; H=1920; FS=84; TY=0.16; fi
ls $PARTS/seg_*.mp4 | sort | sed "s/^/file '/; s/$/'/" > list.txt
ffmpeg -y -loglevel error -f concat -safe 0 -i list.txt -c copy raw.mp4
printf "FOLLOW THE PAWS." > title.txt
RB="color=red@0.4:t=100"
ffmpeg -y -loglevel error -i raw.mp4 -i ep3/ep3_audio.wav -filter_complex "\
[0:v]scale=$W:$H:flags=lanczos,fps=60,trim=0:30,setpts=PTS-STARTPTS,\
drawbox=x=0:y=0:w=iw:h=ih:color=white@0.45:t=60:enable='between(t,15.2,15.217)',\
drawbox=x=0:y=0:w=iw:h=ih:$RB:enable='between(t,15.217,15.25)',\
noise=alls=3:allf=t,vignette=PI/5,\
drawtext=fontfile=$F:textfile=title.txt:fontsize=$FS:fontcolor=white:borderw=6:bordercolor=black:x=(w-tw)/2:y=h*$TY:alpha='if(lt(t,26.8),0,if(lt(t,27.1),(t-26.8)/0.3,if(lt(t,28.2),1,max(0,(28.4-t)/0.2))))'[v]" \
  -map "[v]" -map 1:a -c:v libx264 -preset slow -crf 19 -maxrate 18M -bufsize 36M -pix_fmt yuv420p -r 60 -c:a aac -b:a 256k -t 30 -movflags +faststart $OUT
ffprobe -v error -show_entries format=duration,size -of compact $OUT
ffmpeg -nostats -i $OUT -map 0:a -af ebur128=peak=true -f null - 2>&1 | grep -E "I:|Peak:" | tail -2
