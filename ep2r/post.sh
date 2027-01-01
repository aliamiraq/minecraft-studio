#!/usr/bin/env bash
# EP2 v6 post (ep2r = v5 story rebuilt with the EP3 look): concat segments (real 60 fps) + the v5 audio mix unchanged
# (ep2/ep2_audio.wav, 30 s, -11.2 LUFS) + short red EDGE flashes + title text. No fades: seamless loop. 30 s.
# Usage: ep2/post.sh parts_dir out.mp4
set -e
PARTS=$1; OUT=$2
F=/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf
ls $PARTS/seg_*.mp4 | sort | sed "s/^/file '/; s/$/'/" > list.txt
ffmpeg -y -loglevel error -f concat -safe 0 -i list.txt -c copy raw.mp4
printf "HE LET IT IN." > title.txt
# red edge flash: a thick red border (t=110 px), 2-3 frames at 60 fps
RB="color=red@0.42:t=110"
ffmpeg -y -loglevel error -i raw.mp4 -i ep2/ep2_audio.wav -filter_complex "\
[0:v]scale=1080:1920:flags=lanczos,fps=60,trim=0:30,setpts=PTS-STARTPTS,\
drawbox=x=0:y=0:w=iw:h=ih:$RB:enable='between(t,0.167,0.2)',\
drawbox=x=0:y=0:w=iw:h=ih:color=white@0.5:t=60:enable='between(t,13.5,13.517)',\
drawbox=x=0:y=0:w=iw:h=ih:$RB:enable='between(t,13.517,13.55)',\
drawbox=x=0:y=0:w=iw:h=ih:color=red@0.32:t=90:enable='between(t,14.0,14.033)',\
drawbox=x=0:y=0:w=iw:h=ih:color=red@0.3:t=90:enable='between(t,15.75,15.783)',\
noise=alls=3:allf=t,vignette=PI/5,\
drawtext=fontfile=$F:textfile=title.txt:fontsize=86:fontcolor=white:borderw=6:bordercolor=black:x=(w-tw)/2:y=h*0.16:alpha='if(lt(t,26.35),0,if(lt(t,26.65),(t-26.35)/0.3,if(lt(t,28.1),1,max(0,(28.3-t)/0.2))))'[v]" \
  -map "[v]" -map 1:a -c:v libx264 -preset slow -crf 19 -maxrate 18M -bufsize 36M -pix_fmt yuv420p -r 60 -c:a aac -b:a 256k -t 30 -movflags +faststart $OUT
ffprobe -v error -show_entries format=duration,size -of compact $OUT
ffmpeg -nostats -i $OUT -map 0:a -af ebur128=peak=true -f null - 2>&1 | grep -E "I:|Peak:" | tail -2
