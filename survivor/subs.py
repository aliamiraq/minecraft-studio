# English subtitles + title card for THE LAST SURVIVOR (ASS format, burned in by ffmpeg)
import sys
LINES = [
    (1, 7, 'Steve', "Okay... Why is it so quiet tonight?"),
    (8, 14, 'Steve', "Hello? Is someone there?"),
    (15, 20, 'Narrator', "A mysterious red light pulses between the trees."),
    (21, 28, 'Steve', "What happened here? Where is everybody?"),
    (29, 38, 'Book', "If you are reading this... RUN. He's coming."),
    (46, 53, 'Steve', "WHAT?! That's not a normal zombie!"),
    (54, 62, 'Steve', "I need to get out of here!"),
    (76, 86, 'Steve', "Wait... What is this place?"),
    (87, 96, 'Unknown', "You shouldn't have come here..."),
    (97, 101, 'Steve', "WHO SAID THAT?!"),
    (106, 114, 'Steve', "Who... are you?"),
    (115, 124, 'Evil', "I'm the real Steve."),
    (125, 132.4, 'Evil', "And you've been living in my world."),
]
STYLE = {'Steve': 'Sub', 'Narrator': 'Narr', 'Book': 'Book', 'Unknown': 'Evil', 'Evil': 'Evil'}

def ts(t):
    h = int(t // 3600); m = int(t % 3600 // 60); s = t % 60
    return "%d:%02d:%05.2f" % (h, m, s)

def main(out, w=1280, h=720):
    k = h / 720
    hdr = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {w}
PlayResY: {h}
WrapStyle: 0

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Sub,DejaVu Sans,{int(40*k)},&H00FFFFFF,&H00FFFFFF,&H00000000,&H80000000,1,0,0,0,100,100,0,0,1,{2.6*k:.1f},{1.2*k:.1f},2,40,40,{int(46*k)},1
Style: Narr,DejaVu Serif,{int(38*k)},&H00E6E6E6,&H00FFFFFF,&H00000000,&H80000000,0,1,0,0,100,100,0,0,1,{2.4*k:.1f},{1.0*k:.1f},2,40,40,{int(46*k)},1
Style: Book,DejaVu Serif,{int(40*k)},&H0080D0FF,&H00FFFFFF,&H00000000,&H80000000,1,1,0,0,100,100,0,0,1,{2.6*k:.1f},{1.0*k:.1f},2,40,40,{int(46*k)},1
Style: Evil,DejaVu Sans,{int(42*k)},&H003C3CFF,&H00FFFFFF,&H00000000,&H80000000,1,0,0,0,100,100,1,0,1,{2.8*k:.1f},{1.2*k:.1f},2,40,40,{int(46*k)},1
Style: Title,DejaVu Sans,{int(64*k)},&H00FFFFFF,&H00FFFFFF,&H00000000,&H00000000,1,0,0,0,100,100,4,0,1,{3*k:.1f},0,5,40,40,0,1
Style: Title2,DejaVu Sans,{int(34*k)},&H003C3CFF,&H00FFFFFF,&H00000000,&H00000000,1,0,0,0,100,100,3,0,1,{2*k:.1f},0,5,40,40,0,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    ev = []
    for a, b, who, line in LINES:
        ev.append(f"Dialogue: 0,{ts(a)},{ts(b)},{STYLE[who]},{who},0,0,0,,{{\\fad(150,200)}}{line}")
    ev.append(f"Dialogue: 1,{ts(132.7)},{ts(135)},Title,,0,0,0,,{{\\fad(400,300)\\pos({w//2},{int(h*0.45)})}}TO BE CONTINUED...")
    ev.append(f"Dialogue: 1,{ts(133.3)},{ts(135)},Title2,,0,0,0,,{{\\fad(300,300)\\pos({w//2},{int(h*0.58)})}}PART 2 COMING SOON!")
    open(out, 'w').write(hdr + "\n".join(ev) + "\n")
    print('subs ok')

if __name__ == '__main__':
    main(sys.argv[1], int(sys.argv[2]), int(sys.argv[3]))
