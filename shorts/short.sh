IN=the_last_survivor_voiced_v2.mp4
F=/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf
SEG="29.5 39.5|46 54|87 99|115 125"
fc=""; i=0; cat=""
IFS='|'; for s in $SEG; do set -- $(echo $s | tr ' ' '\n' | paste -sd' '); a=${s% *}; b=${s#* }; d=$(echo "$b-$a"|bc)
fc="$fc[0:v]trim=$a:$b,setpts=PTS-STARTPTS,fade=t=in:st=0:d=0.15,fade=t=out:st=$(echo "$d-0.15"|bc):d=0.15[v$i];[0:a]atrim=$a:$b,asetpts=PTS-STARTPTS,afade=t=in:st=0:d=0.1,afade=t=out:st=$(echo "$d-0.12"|bc):d=0.12[a$i];"
cat="$cat[v$i][a$i]"; i=$((i+1)); done
fc="${fc}${cat}concat=n=$i:v=1:a=1[cv][ca];[cv]split[c1][c2];[c1]scale=-2:1920,crop=1080:1920,boxblur=30:3,eq=brightness=-0.25[bg];[c2]crop=960:720,scale=1080:810[fg];[bg][fg]overlay=0:520,drawtext=fontfile=$F:text='THE LAST SURVIVOR':fontsize=96:fontcolor=white:borderw=6:bordercolor=black:x=(w-tw)/2:y=250,drawtext=fontfile=$F:text='PART 1':fontsize=56:fontcolor=0xff2a2a:borderw=4:bordercolor=black:x=(w-tw)/2:y=370,drawtext=fontfile=$F:text='WATCH THE FULL EPISODE':fontsize=80:fontcolor=white:borderw=6:bordercolor=black:x=(w-tw)/2:y=1440:enable='gte(t,34)',drawtext=fontfile=$F:text='Full video on my channel ▶':fontsize=58:fontcolor=0xffd400:borderw=5:bordercolor=black:x=(w-tw)/2:y=1560:enable='gte(t,34.4)'[ov];[ca]loudnorm=I=-14:TP=-1.5[oa]"
ffmpeg -v error -y -i $IN -filter_complex "$fc" -map "[ov]" -map "[oa]" -r 30 -c:v libx264 -preset medium -crf 20 -pix_fmt yuv420p -c:a aac -b:a 192k -movflags +faststart the_last_survivor_short.mp4
