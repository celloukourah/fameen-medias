"""Montage Tonton Com ép. 8 « Fermé pour les fêtes ? » — 1080x1920, 30 i/s.
Plans parlants : clip de synchro labiale s'il existe dans in/, sinon plan fixe (maquette).
Usage : python3 montage.py video   puis   python3 montage.py audio <sortie.mp4>"""
import os, sys, json, subprocess, numpy as np, soundfile as sf, librosa, pyloudnorm as pyln
from PIL import Image, ImageFilter

IN = '/workspace/in'; TMP = '/workspace/ep8/work'; os.makedirs(TMP, exist_ok=True)
MODE = sys.argv[1]; OUT_MP4 = sys.argv[2] if len(sys.argv) > 2 else ''
W, H, FPS, SR = 1080, 1920, 30, 48000
SUB_Y = 150

def dur(p):
    return float(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', p],
                                capture_output=True, text=True).stdout)

# ---------- sources ----------
STILL = {'salon_t': f'{IN}/s_tonton.png', 'salon_a': f'{IN}/s_alpha.png', 'terrasse': f'{IN}/s_terrasse.png'}
# clip de synchro : fichier, plan fixe de repli, décalage (temps clip = temps source + off)
CLIP = {'tA': (f'{IN}/ls_tA.mp4', 'salon_t', +0.05), 'tB': (f'{IN}/ls_tB.mp4', 'salon_t', -7.90),
        'tC': (f'{IN}/ls_tC.mp4', 'terrasse', -17.65), 'al': (f'{IN}/ls_al.mp4', 'salon_a', +0.15)}
VOICE = {'T': f'{IN}/tonton.mp3', 'A': f'{IN}/alpha.mp3'}
FACE = {'salon_t': (540, 620), 'salon_a': (540, 0), 'terrasse': (865, 580)}  # point fixe du travelling

# réplique, voix, début, fin (s, fichier source), clip, zoom départ, zoom fin, sous-titres
SHOTS = [
    ('A1', 'A', 0.02, 3.65, 'al', 1.50, 1.56, ['A1a', 'A1b']),
    ('T1', 'T', 0.15, 4.28, 'tA', 1.00, 1.05, ['T1a', 'T1b']),
    ('A2', 'A', 4.04, 6.25, 'al', 1.62, 1.68, ['A2']),
    ('T2', 'T', 4.56, 7.84, 'tA', 1.28, 1.34, ['T2a', 'T2b']),
    ('A3', 'A', 6.56, 7.93, 'al', 1.50, 1.55, ['A3']),
    ('T3', 'T', 8.14, 12.43, 'tB', 1.00, 1.05, ['T3a', 'T3b']),
    ('A4', 'A', 8.21, 9.68, 'al', 1.62, 1.68, ['A4']),
    ('T4', 'T', 13.04, 17.77, 'tB', 1.28, 1.34, ['T4a', 'T4b']),
    ('A5', 'A', 9.98, 12.50, 'al', 1.50, 1.56, ['A5a', 'A5b']),
    ('T5', 'T', 17.84, 22.56, 'tC', 1.00, 1.05, ['T5a', 'T5b']),
    ('T6', 'T', 22.76, 25.36, 'tC', 1.30, 1.36, ['T6']),
]
SUBTXT = {'A1a': 49, 'A1b': 24, 'T1a': 20, 'T1b': 52, 'T2a': 40, 'T2b': 17, 'T3a': 37, 'T3b': 49,
          'T4a': 24, 'T4b': 45, 'A5a': 19, 'A5b': 33, 'T5a': 22, 'T5b': 44}  # longueur en caractères
PRE, POST = 0.25, 0.32
INTRO, OUTRO, XF = 2.5, 3.6, 0.4

atlas = Image.open(f'{IN}/atlas.png').convert('RGBA'); idx = json.load(open(f'{IN}/atlas.json'))
card = {k: atlas.crop((0, y, W, y + h)) for k, (y, h) in idx.items()}

# ---------- plan de montage ----------
plan, t = [], INTRO
for name, spk, s, e, clip, z0, z1, subs in SHOTS:
    path, still, off = CLIP[clip]
    live = os.path.exists(path)
    pre, post = PRE, POST
    if live:
        d = dur(path)
        pre = min(pre, s + off); post = min(post, d - (e + off) - 0.02)
    D = pre + (e - s) + post
    # sous-titres : répartis au prorata du texte sur la durée parlée
    L = [SUBTXT.get(k, 1) for k in subs]; acc = t + pre; sub_t = []
    for i, k in enumerate(subs):
        span = (e - s) * L[i] / sum(L)
        st = t if i == 0 else acc
        en = t + D if i == len(subs) - 1 else acc + span
        sub_t.append((k, st, en)); acc += span
    plan.append(dict(name=name, spk=spk, s=s, e=e, start=t, D=D, pre=pre, live=live, path=path, still=still,
                     off=off, z0=z0, z1=z1, subs=sub_t))
    t += D
TOTAL = t + OUTRO
print('mode :', {p['name']: ('synchro' if p['live'] else 'plan fixe') for p in plan})
print('durée totale %.2f s' % TOTAL)

# ---------- image ----------
_still_cache = {}
def still_img(k):
    if k not in _still_cache:
        _still_cache[k] = Image.open(STILL[k]).convert('RGB')
    return _still_cache[k]

def framed(img, face, z):
    """Recadre img (format 9:16 approx.) avec un zoom z autour du point fixe face (coordonnées 1080x1920)."""
    k = img.width / W; yoff = (img.height - H * k) / 2
    cx, cy = face
    box = (cx - cx / z, cy - cy / z, cx + (W - cx) / z, cy + (H - cy) / z)
    box = (box[0] * k, box[1] * k + yoff, box[2] * k, box[3] * k + yoff)
    return img.resize((W, H), Image.BICUBIC, box=box, reducing_gap=2.0)

def clip_reader(path, t0, n):
    p = subprocess.Popen(['ffmpeg', '-v', 'error', '-ss', f'{max(t0, 0):.4f}', '-i', path, '-vf', f'fps={FPS}',
                          '-frames:v', str(n), '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], stdout=subprocess.PIPE)
    last = None
    for _ in range(n):
        b = p.stdout.read(W * H * 3)
        if len(b) == W * H * 3:
            last = Image.frombuffer('RGB', (W, H), b)
        yield last  # gèle la dernière image si le clip est un peu court
    p.wait()

def overlay_subs(fr, subs, tt):
    for k, st, en in subs:
        if st <= tt < en:
            a = min(1, (tt - st) / 0.12, (en - tt) / 0.08)
            c = card['sub_' + k]
            if a < 1:
                c = c.copy(); c.putalpha(c.getchannel('A').point(lambda v: int(v * a)))
            fr.paste(c, (0, SUB_Y), c)
    return fr

def encoder(path):
    return subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS),
                             '-i', '-', '-vf', 'eq=contrast=1.03:saturation=1.06', '-c:v', 'libx264', '-preset', 'veryfast',
                             '-crf', '15', '-pix_fmt', 'yuv420p', '-threads', '2', path], stdin=subprocess.PIPE)

def shot_frames(p):
    n = round((p['start'] + p['D']) * FPS) - round(p['start'] * FPS)
    src = clip_reader(p['path'], p['s'] + p['off'] - p['pre'], n) if p['live'] else None
    base = None if p['live'] else still_img(p['still'])
    for i in range(n):
        u = i / max(n - 1, 1); z = p['z0'] + (p['z1'] - p['z0']) * u
        img = next(src) if p['live'] else base
        fr = framed(img, FACE[p['still']], z).convert('RGBA')
        tt = round(p['start'] * FPS) / FPS + i / FPS
        yield overlay_subs(fr, p['subs'], tt)

def render(job):
    kind, i = job
    out = f'{TMP}/seg_{i:02d}.mp4'; enc = encoder(out); w = enc.stdin.write
    if kind == 'intro':
        ibg = framed(still_img('salon_t'), FACE['salon_t'], 1.0).filter(ImageFilter.GaussianBlur(16))
        for j in range(round(INTRO * FPS)):
            tt = j / FPS; z = 1.0 + 0.03 * tt / INTRO
            fr = ibg.resize((W, H), Image.BICUBIC, box=((W - W / z) / 2, (H - H / z) / 2, (W + W / z) / 2, (H + H / z) / 2)).convert('RGBA')
            fr.alpha_composite(card['intro'])
            a = min(1, tt / 0.3)
            if a < 1: fr = Image.blend(Image.new('RGBA', (W, H), (0, 0, 0, 255)), fr, a)
            w(fr.convert('RGB').tobytes())
    elif kind == 'outro':
        last = None
        for last in shot_frames(plan[-1]): pass
        oc = card['outro'].convert('RGBA')
        nO = round(TOTAL * FPS) - round((TOTAL - OUTRO) * FPS)
        for j in range(nO):
            a = min(1, (j / FPS) / XF)
            fr = Image.blend(last, oc, a) if a < 1 else oc
            w(fr.convert('RGB').tobytes())
    else:
        for fr in shot_frames(plan[i - 1]): w(fr.convert('RGB').tobytes())
    enc.stdin.close(); enc.wait(); return out

if MODE == 'video':
    from multiprocessing import Pool
    jobs = [('intro', 0)] + [('shot', i + 1) for i in range(len(plan))] + [('outro', len(plan) + 1)]
    # les plus longs d'abord
    order = sorted(jobs, key=lambda j: -(plan[j[1] - 1]['D'] if j[0] == 'shot' else (9 if j[0] == 'outro' else INTRO)))
    with Pool(4) as pool: pool.map(render, order)
    with open(f'{TMP}/list.txt', 'w') as f:
        for k, i in jobs: f.write(f"file '{TMP}/seg_{i:02d}.mp4'\n")
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', f'{TMP}/list.txt', '-c', 'copy', f'{TMP}/video.mp4'], check=True)
    print('video ok %.2f s' % dur(f'{TMP}/video.mp4'))
    json.dump([{k: v for k, v in p.items() if k != 'path'} for p in plan], open(f'{TMP}/plan.json', 'w'), indent=1)
    sys.exit(0)

N = int(round(TOTAL * SR)) + SR
voice = np.zeros(N); duck = np.zeros(N)
meter = pyln.Meter(SR)
src_audio = {k: librosa.load(v, sr=SR, mono=True)[0] for k, v in VOICE.items()}
for p in plan:
    y = src_audio[p['spk']][int(p['s'] * SR):int(p['e'] * SR)].copy()
    f = int(0.012 * SR); y[:f] *= np.linspace(0, 1, f); y[-f:] *= np.linspace(1, 0, f)
    g = 10 ** ((-16 - meter.integrated_loudness(y)) / 20)   # chaque réplique à -16 LUFS
    i0 = int((p['start'] + p['pre']) * SR); voice[i0:i0 + len(y)] += y * g
    duck[int((p['start'] + p['pre'] - 0.15) * SR):int((p['start'] + p['pre'] + (p['e'] - p['s']) + 0.2) * SR)] = 1
# lissage du ducking (0,25 s)
k = int(0.25 * SR); duck = np.convolve(duck, np.ones(k) / k, mode='same')

def synth_whoosh(d=0.7, up=True):
    n = int(d * SR); x = np.random.randn(n)
    S = np.fft.rfft(x); fr = np.fft.rfftfreq(n, 1 / SR); S /= (1 + (fr / 3000) ** 2); x = np.fft.irfft(S, n)
    env = np.sin(np.linspace(0, np.pi, n)) ** 2
    sweep = np.linspace(0.3, 1, n) if up else np.linspace(1, 0.3, n)
    y = x * env * sweep; return y / np.abs(y).max()
def synth_chime(d=1.6, f0=1318.5):
    tt = np.arange(int(d * SR)) / SR
    y = sum(a * np.sin(2 * np.pi * f0 * m * tt) * np.exp(-tt * (3 + 2 * m)) for m, a in ((1, 1), (2, .35), (3, .15)))
    y[:int(.004 * SR)] *= np.linspace(0, 1, int(.004 * SR)); return y / np.abs(y).max()
sfx = np.zeros(N)
def put(y, t0, db):
    i = int(t0 * SR); sfx[i:i + len(y)] += y[:len(sfx) - i] * 10 ** (db / 20)
put(synth_whoosh(0.8), INTRO - 0.55, -22)                                  # entrée dans le sketch
put(synth_whoosh(0.7), [p for p in plan if p['name'] == 'T5'][0]['start'] - 0.35, -24)  # passage à la terrasse
put(synth_chime(1.2, 1567.98), [p for p in plan if p['name'] == 'T5'][0]['subs'][-1][1] + 0.05, -30)  # mantra
put(synth_whoosh(0.8, False), TOTAL - OUTRO - 0.3, -24)                   # vers l'outro
put(synth_chime(1.8), TOTAL - OUTRO + 0.35, -26)                           # logo

music = np.zeros(N)
mp = f'{IN}/music.mp3'
if os.path.exists(mp):
    m = librosa.load(mp, sr=SR, mono=True)[0]
    m = m / (10 ** (meter.integrated_loudness(m) / 20)) * 10 ** (-16 / 20)   # référence -16 LUFS
    reps = int(np.ceil(N / len(m))); m = np.tile(m, reps)[:N]
    gain_db = -6 - 13 * duck            # -22 LUFS hors voix, ~-35 sous la voix
    fade = np.ones(N); fo = int(1.2 * SR); end = int(TOTAL * SR); fade[end - fo:end] = np.linspace(1, 0, fo); fade[end:] = 0
    music = m * 10 ** (gain_db / 20) * fade
mix = (voice + sfx + music)[:int(TOTAL * SR)]
sf.write(f'{TMP}/mix.wav', np.stack([mix, mix], 1).astype(np.float32), SR)

# ---------- master -14 LUFS / -1 dBTP + multiplexage ----------
r = subprocess.run(['ffmpeg', '-hide_banner', '-i', f'{TMP}/mix.wav', '-af', 'loudnorm=I=-14:TP=-1:LRA=11:print_format=json',
                    '-f', 'null', '-'], capture_output=True, text=True).stderr
ln = json.loads(r[r.rindex('{'):r.rindex('}') + 1])
af = (f"loudnorm=I=-14:TP=-2:LRA=11:measured_I={ln['input_i']}:measured_TP={ln['input_tp']}:measured_LRA={ln['input_lra']}"
      f":measured_thresh={ln['input_thresh']}:offset={ln['target_offset']}:linear=true,aformat=sample_fmts=fltp:sample_rates=48000:channel_layouts=stereo")
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', f'{TMP}/video.mp4', '-i', f'{TMP}/mix.wav', '-af', af,
                '-c:v', 'libx264', '-preset', 'fast', '-crf', '20', '-maxrate', '3.8M', '-bufsize', '7.6M', '-pix_fmt', 'yuv420p',
                '-c:a', 'aac', '-b:a', '192k', '-movflags', '+faststart', '-shortest', OUT_MP4], check=True)
r = subprocess.run(['ffmpeg', '-hide_banner', '-i', OUT_MP4, '-af', 'ebur128=peak=true', '-f', 'null', '-'],
                   capture_output=True, text=True).stderr
print('master :', ' | '.join(l.strip() for l in r.splitlines()[-12:] if any(x in l for x in ('I:', 'Peak:', 'LRA:'))))
print('taille %.1f Mo' % (os.path.getsize(OUT_MP4) / 1e6))
