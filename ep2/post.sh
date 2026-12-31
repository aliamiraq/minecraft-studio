#!/usr/bin/env bash
# EP2 post: concat segments + committed audio mix (ep2/ep2_audio.wav from ep2/audio.py) + flashes, title text, loop fades.
# Usage: ep2/post.sh parts_dir out.mp4
set -e
PARTS=$1; OUT=$2
F=/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf
ls $PARTS/seg_*.mp4 | sort | sed "s/^/file '/; s/$/'/" > list.txt
ffmpeg -y -loglevel error -f concat -safe 0 -i list.txt -c copy raw.mp4
printf "HE WASN'T ALONE." > title.txt
S=$(ffprobe -v error -select_streams v:0 -show_entries stream=height -of csv=p=0 raw.mp4)
fs() { printf "%.0f" $(echo "$1*1920/1920" | bc -l); }
ffmpeg -y -loglevel error -i raw.mp4 -i ep2/ep2_audio.wav -filter_complex "\
[0:v]scale=1080:1920:flags=lanczos,fps=30,trim=0:22,setpts=PTS-STARTPTS,\
drawbox=x=0:y=0:w=iw:h=ih:color=red@0.55:t=fill:enable='between(t,0.165,0.235)',\
drawbox=x=0:y=0:w=iw:h=ih:color=white@0.85:t=fill:enable='between(t,8.0,8.04)',\
drawbox=x=0:y=0:w=iw:h=ih:color=red@0.5:t=fill:enable='between(t,8.04,8.12)',\
drawbox=x=0:y=0:w=iw:h=ih:color=red@0.45:t=fill:enable='between(t,8.5,8.57)',\
drawbox=x=0:y=0:w=iw:h=ih:color=red@0.3:t=fill:enable='between(t,10.0,10.07)',\
noise=alls=3:allf=t,vignette=PI/5,\
drawtext=fontfile=$F:textfile=title.txt:fontsize=104:fontcolor=white:borderw=7:bordercolor=black:x=(w-tw)/2:y=h*0.16:alpha='if(lt(t,18.5),0,if(lt(t,18.8),(t-18.5)/0.3,if(lt(t,19.85),1,max(0,(20.0-t)/0.15))))',\
fade=t=in:st=0:d=0.07,fade=t=out:st=21.8:d=0.2[v]" \
  -map "[v]" -map 1:a -c:v libx264 -preset slow -crf 19 -maxrate 14M -bufsize 28M -pix_fmt yuv420p -c:a aac -b:a 256k -t 22 -movflags +faststart $OUT
ffprobe -v error -show_entries format=duration,size -of compact $OUT
