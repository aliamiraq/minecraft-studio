import subprocess
F="/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
segs=[(29.5,39.5),(46,54),(87,99),(115,125)]
fc="";cat=""
for i,(a,b) in enumerate(segs):
    d=b-a
    fc+=f"[0:v]trim={a}:{b},setpts=PTS-STARTPTS,fade=t=in:st=0:d=0.15,fade=t=out:st={d-0.15}:d=0.15[v{i}];[0:a]atrim={a}:{b},asetpts=PTS-STARTPTS,afade=t=in:st=0:d=0.1,afade=t=out:st={d-0.12}:d=0.12[a{i}];"
    cat+=f"[v{i}][a{i}]"
dt=lambda t,size,col,y,extra="":f"drawtext=fontfile={F}:text='{t}':fontsize={size}:fontcolor={col}:borderw={size//14}:bordercolor=black:x=(w-tw)/2:y={y}{extra}"
fc+=f"{cat}concat=n={len(segs)}:v=1:a=1[cv][ca];[cv]split[c1][c2];[c1]scale=-2:1920,crop=1080:1920,boxblur=30:3,eq=brightness=-0.25[bg];[c2]crop=960:720,scale=1080:810[fg];[bg][fg]overlay=0:520,"
fc+=",".join([dt("THE LAST SURVIVOR",80,"white",250),dt("PART 1",56,"0xff2a2a",370),
 dt("WATCH THE FULL EPISODE",64,"white",1440,":enable='gte(t,34)'"),dt("Full video on my channel ▶",58,"0xffd400",1560,":enable='gte(t,34.4)'")])
fc+="[ov];[ca]loudnorm=I=-14:TP=-1.5[oa]"
subprocess.run(["ffmpeg","-v","error","-y","-i","the_last_survivor_voiced_v2.mp4","-filter_complex",fc,"-map","[ov]","-map","[oa]","-r","30","-c:v","libx264","-preset","medium","-crf","20","-pix_fmt","yuv420p","-c:a","aac","-b:a","192k","-ar","48000","-movflags","+faststart","the_last_survivor_short.mp4"],check=True)
