#!/usr/bin/env bash
# EP4 post: concat the rendered segments (real 60 fps) + committed audio (ep4/ep4_audio.wav from ep4/audio.py, frame-locked:
# HIT 11.6 s = frame 697) + one short white/red EDGE flash on the hit + title IT KNOWS HER NAME. (26.7-28.3 s) + hard cut to
# black on the opening door (29.75-30.0 s) -> loops to frame 1 (same face framing). No fades elsewhere (seamless loop).
# Also writes a contact sheet (one frame per shot) and VERIFY.txt (duration / size / fps / LUFS / true peak).
# Usage: ep4/post.sh parts_dir out.mp4
set -e
PARTS=$1; OUT=$2; D=$(dirname $OUT)
F=/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf
W=1080; H=1920; FS=72; TY=0.15
ls $PARTS/seg_*.mp4 | sort | sed "s/^/file '/; s/$/'/" > list.txt
N=$(wc -l < list.txt); echo "segments: $N"
ffmpeg -y -loglevel error -f concat -safe 0 -i list.txt -c copy raw.mp4
printf "IT KNOWS HER NAME." > title.txt
RB="color=red@0.4:t=100"
ffmpeg -y -loglevel error -i raw.mp4 -i ep4/ep4_audio.wav -filter_complex "\
[0:v]scale=$W:$H:flags=lanczos,fps=60,trim=0:30,setpts=PTS-STARTPTS,\
drawbox=x=0:y=0:w=iw:h=ih:color=white@0.45:t=60:enable='between(t,11.6,11.617)',\
drawbox=x=0:y=0:w=iw:h=ih:$RB:enable='between(t,11.617,11.65)',\
noise=alls=3:allf=t,vignette=PI/5,\
drawtext=fontfile=$F:textfile=title.txt:fontsize=$FS:fontcolor=white:borderw=6:bordercolor=black:x=(w-tw)/2:y=h*$TY:alpha='if(lt(t,26.7),0,if(lt(t,27.0),(t-26.7)/0.3,if(lt(t,28.1),1,max(0,(28.3-t)/0.2))))',\
drawbox=x=0:y=0:w=iw:h=ih:color=black:t=fill:enable='gte(t,29.75)'[v]" \
  -map "[v]" -map 1:a -c:v libx264 -preset slow -crf 19 -maxrate 18M -bufsize 36M -pix_fmt yuv420p -r 60 -c:a aac -b:a 256k -t 30 -movflags +faststart $OUT
# contact sheet: one frame from every shot (same times as the preview stills) + the first frame and the hit frame
TS="0.0 0.55 2.1 3.3 4.6 6.1 7.6 9.3 10.7 11.6 12.4 13.9 14.85 16.15 17.6 18.75 20.1 21.5 23.0 24.3 25.5 27.4 29.0 29.73"
i=0; for t in $TS; do ffmpeg -y -loglevel error -ss $t -i $OUT -frames:v 1 -vf scale=270:480 cs_$(printf %02d $i).png; i=$((i+1)); done
ffmpeg -y -loglevel error -framerate 1 -i cs_%02d.png -vf "tile=8x3:padding=4:color=black" -frames:v 1 $D/it_knows_her_name_contact_sheet.jpg
{
  echo "file: $(basename $OUT)"
  ffprobe -v error -select_streams v:0 -show_entries stream=width,height,r_frame_rate,nb_frames -of compact $OUT
  ffprobe -v error -show_entries format=duration,size -of compact $OUT
  ffmpeg -nostats -i $OUT -map 0:a -af ebur128=peak=true -f null - 2>&1 | grep -E "^ +I:|^ +Peak:" | tail -2
} | tee $D/VERIFY.txt
