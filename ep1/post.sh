#!/usr/bin/env bash
# EP1 "WRONG CAT" v2 post: concat the 60 fps segments + the v1 audio mix (short2/audio.py, true-peak limited ->
# ep1/ep1_audio.wav, 22 s) + the v1 drop flash and end text (HE TOUCHED / THE WRONG CAT.). No fades: seamless loop. 22 s.
# Usage: ep1/post.sh parts_dir out.mp4
set -e
PARTS=$1; OUT=$2
F=/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf
ls $PARTS/seg_*.mp4 | sort | sed "s/^/file '/; s/$/'/" > list.txt
ffmpeg -y -loglevel error -f concat -safe 0 -i list.txt -c copy raw.mp4
ffprobe -v error -count_frames -select_streams v -show_entries stream=nb_read_frames -of csv=p=0 raw.mp4
ffmpeg -y -loglevel error -i raw.mp4 -i ep1/ep1_audio.wav -filter_complex "\
[0:v]scale=1080:1920:flags=lanczos,fps=60,trim=0:22,setpts=PTS-STARTPTS,\
drawbox=x=0:y=0:w=iw:h=ih:color=white@0.9:t=fill:enable='between(t,8.0,8.067)',\
drawbox=x=0:y=0:w=iw:h=ih:color=white@0.45:t=fill:enable='between(t,8.067,8.134)',\
noise=alls=3:allf=t,vignette=PI/5,\
drawtext=fontfile=$F:text='HE TOUCHED':fontsize=96:fontcolor=white:borderw=6:bordercolor=black:x=(w-tw)/2:y=h*0.40:enable='between(t,20.4,21.75)',\
drawtext=fontfile=$F:text='THE WRONG CAT.':fontsize=110:fontcolor=0xff7a1a:borderw=7:bordercolor=black:x=(w-tw)/2:y=h*0.47:enable='between(t,20.9,21.75)'[v]" \
  -map "[v]" -map 1:a -c:v libx264 -preset slow -crf 19 -maxrate 18M -bufsize 36M -pix_fmt yuv420p -r 60 -c:a aac -b:a 256k -t 22 -movflags +faststart $OUT
ffprobe -v error -show_entries format=duration,size -of compact $OUT
ffmpeg -nostats -i $OUT -map 0:a -af ebur128=peak=true -f null - 2>&1 | grep -E "I:|Peak:" | tail -2
