import subprocess, os
B = "/workspace/work/minecraft-studio/boards"
OUT = "/workspace/work/minecraft-studio/clips"
os.makedirs(OUT, exist_ok=True)
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
FPS = 30
# (image, seconds, move, shake, caption_fa, shot_type)
S = [
 ("p01",2.0,"out",0,"استیو و آبی، طلوع","EWS low angle"),
 ("p02",1.2,"panr",0,"پرتاب استخوان","MS"),
 ("p03",1.2,"in",0,"خنده و لیسیدن","CU"),
 ("p04",1.0,"infast",0,"نشانه‌گیری از بوته","POV"),
 ("p05",1.0,"in",0,"چشم وارنده","ECU"),
 ("p06",1.0,"inslow",0,"رها شدن تیر - اسلوموشن","ECU slow-mo"),
 ("p07",1.0,"in",1,"آبی جلوی استیو می‌پرد","MS"),
 ("p08",1.2,"inslow",1,"تیر به آبی می‌خورد","Dutch slow-mo"),
 ("p09",1.4,"inslow",0,"شوک؛ فقط صدای قلب","CU"),
 ("p10",1.2,"panl",0,"وارنده‌ها آبی را می‌برند","WS"),
 ("p11",1.4,"out",0,"قلاده‌ی خالی","Low angle"),
 ("p12",1.4,"infast",1,"خشم؛ رعد","ECU"),
 ("p13a",0.53,"in",1,"زره و شمشیر","Flash cut"),
 ("p13b",0.53,"in",1,"زره و شمشیر","Flash cut"),
 ("p13c",0.54,"in",1,"زره و شمشیر","Flash cut"),
 ("p14",1.4,"in",1,"قدم قهرمانانه","Hero low angle"),
 ("p15",2.0,"down",0,"پرواز روی بدلندز","Drone"),
 ("p16",1.4,"in",0,"آبی در قفس؛ امید","CU"),
 ("p17",1.6,"panr",1,"سُر خوردن از تپه","Dutch tracking"),
 ("p18",2.0,"in",2,"برخورد شمشیر و تبر","OTS"),
 ("p19",1.4,"inslow",1,"دفع تیر با سپر","Slow-mo"),
 ("p20",2.0,"out",2,"انفجار بلوک‌ها","WS slow-mo"),
 ("p21",1.6,"in",2,"رئیس به ستون می‌خورد","MS"),
 ("p22",2.0,"in",0,"وصال","MS"),
 ("p23",2.0,"inslow",0,"معجون شفا","CU"),
 ("p24",2.5,"out",0,"برگشت به خانه، غروب","EWS"),
 ("p25",2.0,"inslow",0,"پرچم یورش...","Close"),
 ("card",1.5,"none",0,"","End card"),
]
crops = {"p13a":"p13","p13b":"p13","p13c":"p13"}
t = 0.0
files = []
labels=[]
k=0
for img,*_ in S:
    if img in ("p13b","p13c"): labels.append(labels[-1][:2]+("b" if img=="p13b" else "c"))
    else:
        k+=1; labels.append(f"{k:02d}"+("a" if img=="p13a" else ""))
for i,(img,dur,move,shake,cap,typ) in enumerate(S,1):
    n = int(round(dur*FPS))
    lab = labels[i-1]
    src = f"{B}/{crops.get(img,img)}.png"
    out = f"{OUT}/s{i:02d}.mp4"
    tc = f"{int(t//60)}\\:{t%60:04.1f}"
    if img == "card":
        vf = (f"color=c=black:s=1080x1920:d={dur}:r={FPS},"
              f"drawtext=fontfile={FONT}:text='تموم شد؟':fontsize=150:fontcolor=white:x=(w-tw)/2:y=(h-th)/2:alpha='min(1,t/0.4)'")
        cmd = ["ffmpeg","-loglevel","error","-y","-f","lavfi","-i",vf,"-t",str(dur),"-pix_fmt","yuv420p","-c:v","libx264","-crf","18",out]
    else:
        N = n
        zexpr = {"in":f"1.0+0.12*on/{N}","infast":f"1.0+0.25*on/{N}","inslow":f"1.0+0.06*on/{N}",
                 "out":f"1.15-0.15*on/{N}","panr":"1.15","panl":"1.15","down":"1.2","none":"1"}[move]
        xexpr = {"panr":f"(iw-iw/zoom)*on/{N}","panl":f"(iw-iw/zoom)*(1-on/{N})"}.get(move,"(iw-iw/zoom)/2")
        yexpr = {"down":f"(ih-ih/zoom)*on/{N}"}.get(move,"(ih-ih/zoom)/2")
        pre = ""
        if img=="p13a": pre="crop=iw*0.6:ih*0.6:iw*0.2:ih*0.15,"
        if img=="p13b": pre="crop=iw*0.6:ih*0.6:iw*0.35:ih*0.35,"
        if img=="p13c": pre=""
        vf = (f"{pre}scale=2160:3840:force_original_aspect_ratio=increase,crop=2160:3840,"
              f"zoompan=z='{zexpr}':x='{xexpr}':y='{yexpr}':d={N}:s=1080x1920:fps={FPS}")
        if shake:
            a = 10*shake
            vf += f",crop=1080-{2*a}:1920-{2*a}:{a}+{a}*sin(n*2.7):{a}+{a}*cos(n*3.3),scale=1080:1920"
        if img=="p09":
            vf += ",hue=s=0.45"
        if img in ("p12","p14"):
            vf += ",eq=brightness='0.35*between(t,0,0.08)':eval=frame"
        vf += (f",drawbox=x=0:y=0:w=iw:h=110:color=black@0.55:t=fill"
               f",drawtext=fontfile={FONT}:text='SHOT {lab}  |  {typ}  |  {tc}':fontsize=38:fontcolor=white:x=30:y=36"
               f",drawbox=x=0:y=ih-150:w=iw:h=150:color=black@0.55:t=fill"
               f",drawtext=fontfile={FONT}:text='{cap}':fontsize=56:fontcolor=yellow:x=(w-tw)/2:y=h-110")
        cmd = ["ffmpeg","-loglevel","error","-y","-loop","1","-i",src,"-vf",vf,"-frames:v",str(n),"-pix_fmt","yuv420p","-c:v","libx264","-crf","18",out]
    if i>=13 or not os.path.exists(out): subprocess.run(cmd, check=True)
    files.append(out)
    t += dur
with open(f"{OUT}/list.txt","w") as f:
    for p in files: f.write(f"file '{p}'\n")
print("total", round(t,2))
