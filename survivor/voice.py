"""Character voices for THE LAST SURVIVOR.

Offline Piper TTS per character, shaped with ffmpeg, time-fitted to the
mouth-flap windows that film.py animates (so lips and words line up without
re-rendering), then mixed over the music/SFX bed with ducking.

usage: python3 voice.py <bed.wav> <out.wav> <voices_dir>
"""
import json, os, subprocess, sys, wave
import numpy as np

SR = 44100
bed_p, out_p, VD = sys.argv[1], sys.argv[2], sys.argv[3]
HERE = os.path.dirname(os.path.abspath(__file__))
TMP = os.path.join(VD, 'tmp'); os.makedirs(TMP, exist_ok=True)


def flap(a, line):  # identical to film.py _talk()
    return a + 0.15, min(5.5, 0.45 + 0.3 * len(line.split()))


# speaker, start sec, line, fit duration (None = natural), extra
LINES = []
for sc in json.load(open(os.path.join(HERE, 'voice_script.json')))['scenes']:
    for s in sc['speaking_characters']:
        a = sum(int(x) * m for x, m in zip(s['t'].split('-')[0].split(':'), (60, 1)))
        if s.get('lip_sync'):
            st, d = flap(a, s['line'])
        else:
            st, d = a + 0.4, None
        LINES.append((s['speaker'], st, s['line'], d))

VOICE = {
    'steve':      dict(model='en_US-joe-medium', ls=1.0, pitch=1.04,
                       fx='highpass=f=90,acompressor=threshold=0.2:ratio=3,aecho=0.8:0.5:35:0.18'),
    'evil_steve': dict(model='en_US-ryan-low', ls=1.25, pitch=0.80, evil=True,
                       fx='bass=g=7,acompressor=threshold=0.15:ratio=4,aecho=0.8:0.75:90|210|380:0.45|0.3|0.18'),
    'unknown':    dict(model='en_GB-alan-medium', ls=1.45, pitch=0.86,
                       fx='highpass=f=250,lowpass=f=3200,aecho=0.8:0.88:260|540|880:0.55|0.38|0.22,tremolo=f=5:d=0.25'),
    'book':       dict(model='en_US-amy-medium', ls=1.2, pitch=1.0, whisper=True,
                       fx='highpass=f=400,aecho=0.8:0.6:70|140:0.3|0.15'),
}
# acting per line (index in script order): chatterbox exaggeration, cfg, temperature, gain, extra fx
EMO = {
    0: (0.60, 0.50, 0.75, 0.85, 'tremolo=f=6:d=0.12'),                 # uneasy, hushed
    1: (0.80, 0.40, 0.80, 1.00, ''),                                      # nervous call-out
    2: (0.75, 0.40, 0.80, 0.95, 'tremolo=f=6:d=0.10'),                  # shaken
    3: (0.85, 0.40, 0.80, 0.90, ''),                                      # urgent whisper (book)
    4: (1.30, 0.25, 0.90, 1.25, 'acrusher=bits=14:mix=0.1'),            # panic shout
    5: (1.10, 0.30, 0.90, 1.15, 'tremolo=f=3.2:d=0.35'),                # breathless, running
    6: (0.70, 0.45, 0.80, 0.85, 'tremolo=f=6:d=0.12'),                  # awe and fear, quiet
    7: (0.55, 0.60, 0.70, 0.90, ''),                                      # hollow, slow threat
    8: (1.50, 0.25, 0.95, 1.30, 'acrusher=bits=13:mix=0.15'),           # scream
    9: (0.90, 0.40, 0.85, 0.90, 'vibrato=f=7:d=0.25'),                  # trembling
    10: (0.75, 0.55, 0.75, 1.10, ''),                                     # cold, menacing
    11: (0.85, 0.50, 0.75, 1.15, ''),                                     # gloating
}
REF_TEXT = {
    'steve': "I have been walking through this forest for hours, and I still have no idea where I am going.",
    'evil_steve': "Everything you see around you belongs to me. Every block, every tree, every world.",
    'unknown': "Far below the stone, something old is waiting in the dark for anyone foolish enough to come.",
    'book': "Whoever finds these pages, listen to me carefully, because there is very little time left.",
}
ENGINE = os.environ.get('VOICE_ENGINE', 'piper')
_CB = None


def chatter(i, spk, line, out):
    global _CB
    import torch, torchaudio as ta
    from chatterbox.tts import ChatterboxTTS
    if _CB is None:
        import perth
        if getattr(perth, 'PerthImplicitWatermarker', None) is None:
            perth.PerthImplicitWatermarker = perth.DummyWatermarker
        torch.manual_seed(7)
        torch.set_num_threads(os.cpu_count() or 2)
        _CB = ChatterboxTTS.from_pretrained(device='cpu')
    ref = f'{TMP}/ref_{spk}.wav'
    if not os.path.exists(ref):
        v = VOICE[spk]
        subprocess.run([sys.executable, '-m', 'piper', '-m', os.path.join(VD, v['model'] + '.onnx'), '-f', ref],
                       input=REF_TEXT[spk].encode(), check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    ex, cfg, temp = EMO[i][:3]
    # ALL-CAPS gets spelled out letter by letter; keep the shout in the acting, not the casing
    text = ' '.join(wd.capitalize() if wd.isupper() and len(wd) > 1 else wd for wd in line.split())
    best = None
    for k in range(5):
        torch.manual_seed(7 + 101 * k)
        e = ex if k < 2 else ex * 0.85
        w = _CB.generate(text, audio_prompt_path=ref, exaggeration=e, cfg_weight=cfg, temperature=temp)
        ta.save(out, w, _CB.sr)
        sc = asr_score(out, line)
        print(f'   take {k}: score {sc:.2f}', flush=True)
        if best is None or sc > best[0]:
            best = (sc, w.clone())
        if sc >= 0.9:
            break
    ta.save(out, best[1], _CB.sr)


_ASR = None


def asr_score(p, line):
    global _ASR
    import re
    from difflib import SequenceMatcher
    from faster_whisper import WhisperModel
    if _ASR is None:
        _ASR = WhisperModel('base.en', device='cpu', compute_type='int8')
    b = subprocess.check_output(['ffmpeg', '-v', 'error', '-i', p, '-f', 's16le', '-ac', '1', '-ar', '16000', '-'])
    segs, _ = _ASR.transcribe(np.frombuffer(b, np.int16).astype(np.float32) / 32768, beam_size=3)
    norm = lambda x: re.sub(r'[^a-z ]', '', x.lower().replace("'", '')).split()
    return SequenceMatcher(None, norm(' '.join(sg.text for sg in segs)), norm(line)).ratio()


LOUD = {'steve': 1.0, 'evil_steve': 1.15, 'unknown': 0.9, 'book': 0.85}


def sh(args):
    subprocess.run(args, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def dur(p):
    return float(subprocess.check_output(['ffprobe', '-v', 'error', '-show_entries', 'format=duration',
                                          '-of', 'csv=p=0', p]).decode())


def tempo_chain(r):
    parts = []
    while r > 2.0: parts.append('atempo=2.0'); r /= 2.0
    while r < 0.5: parts.append('atempo=0.5'); r /= 0.5
    parts.append(f'atempo={r:.4f}')
    return ','.join(parts)


def read(p):
    w = wave.open(p); n = w.getnframes(); ch = w.getnchannels()
    a = np.frombuffer(w.readframes(n), np.int16).astype(np.float32) / 32768
    return a.reshape(-1, ch)


def render(i, spk, line, fit):
    v = VOICE[spk]
    raw = f'{TMP}/{i}_raw.wav'
    trim = f'{TMP}/{i}_trim.wav'

    def tts(ls):
        subprocess.run([sys.executable, '-m', 'piper', '-m', os.path.join(VD, v['model'] + '.onnx'),
                        '--length-scale', f'{ls:.3f}', '--sentence-silence', '0.25', '-f', raw],
                       input=line.encode(), check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        sh(['ffmpeg', '-y', '-i', raw, '-af',
            'silenceremove=start_periods=1:start_threshold=-45dB,areverse,'
            'silenceremove=start_periods=1:start_threshold=-45dB,areverse', trim])
        return dur(trim)
    ls = v['ls']
    if ENGINE == 'chatterbox':
        chatter(i, spk, line, raw)
        sh(['ffmpeg', '-y', '-i', raw, '-af',
            'silenceremove=start_periods=1:start_threshold=-45dB,areverse,'
            'silenceremove=start_periods=1:start_threshold=-45dB,areverse', trim])
        fit = None if fit is None else max(fit, dur(trim) / v['pitch'] / 1.25)
    else:
        d0 = tts(ls)
    if fit and ENGINE != 'chatterbox':
        # let the voice itself speak slower/faster (natural), leave only a small time-stretch
        want = fit * v['pitch']
        ls2 = max(0.75, min(1.9, ls * want / d0))
        if abs(ls2 - ls) > 0.03:
            tts(ls2)
    sr0 = int(subprocess.check_output(['ffprobe', '-v', 'error', '-show_entries', 'stream=sample_rate',
                                       '-of', 'csv=p=0', raw]).decode())
    base = dur(trim) / v['pitch']          # length after pitch shift
    f = [f'asetrate={int(sr0 * v["pitch"])}', f'aresample={SR}']
    if fit:
        f.append(tempo_chain(max(0.85, min(1.2, base / fit))))
    chain = ','.join(f)
    if v.get('whisper'):  # book
        chain += (",afftfilt=real='hypot(re,im)*cos((random(0)*2-1)*2*3.14)'"
                  ":imag='hypot(re,im)*sin((random(1)*2-1)*2*3.14)':win_size=512:overlap=0.75")
    chain += ',' + v['fx']
    if EMO.get(i, (0,) * 5)[4]:
        chain += ',' + EMO[i][4]
    out = f'{TMP}/{i}.wav'
    if v.get('evil'):
        # second layer an octave-ish lower, blended under the main voice, light grit
        sh(['ffmpeg', '-y', '-i', trim, '-filter_complex',
            f'[0:a]{chain},asplit=2[a][b];'
            f'[b]asetrate={int(SR * 0.75)},aresample={SR},atempo=1.3333,volume=0.38[c];'
            f'[a][c]amix=inputs=2:normalize=0,acrusher=bits=12:mix=0.08,alimiter=limit=0.9[o]',
            '-map', '[o]', '-ac', '1', '-ar', str(SR), out])
    else:
        sh(['ffmpeg', '-y', '-i', trim, '-af', chain + ',alimiter=limit=0.9', '-ac', '1', '-ar', str(SR), out])
    a = read(out)[:, 0]
    a /= (np.abs(a).max() + 1e-9)
    return a * 0.8 * LOUD[spk] * EMO.get(i, (0, 0, 0, 1.0))[3]


bed = read(bed_p)
N = bed.shape[0]
vox = np.zeros((N, 2), np.float32)
duck = np.ones(N, np.float32)
for i, (spk, st, line, fit) in enumerate(LINES):
    a = render(i, spk, line, fit)
    s = int(st * SR); e = min(N, s + len(a)); a = a[:e - s]
    pan = 0.0
    vox[s:e, 0] += a * (1 - pan); vox[s:e, 1] += a * (1 + pan)
    ds, de = max(0, s - int(0.15 * SR)), min(N, e + int(0.3 * SR))
    duck[ds:de] = np.minimum(duck[ds:de], 0.42)
    print(f'{spk:11s} {st:6.2f}s {len(a)/SR:5.2f}s  {line}')
k = int(0.12 * SR)
duck = np.convolve(duck, np.ones(k) / k, mode='same')
mix = bed * duck[:, None] + vox
mix = np.tanh(mix * 1.3) / np.tanh(1.3) * 0.95
w = wave.open(out_p, 'wb'); w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
w.writeframes((np.clip(mix, -1, 1) * 32767).astype(np.int16).tobytes()); w.close()
print('voice mix ok', out_p)
