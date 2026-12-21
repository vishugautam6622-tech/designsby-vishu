"""Mixes a recorded voiceover (one take, 5 parts) into the animated reel with generated sound effects.
Usage: python reels/mix_voice.py VIDEO_IN RECORDING_WAV_24K VIDEO_OUT"""
import subprocess, sys, tempfile
import numpy as np, soundfile as sf
sys.path.insert(0, __file__.rsplit("/", 1)[0])
from add_audio import SR, TOTAL, SFX, put, T

# Voice polish: rumble filter, light noise reduction, warmth, less mud, more clarity, de-ess, gentle compression, limiter
VOICE_CHAIN = ("highpass=f=80,afftdn=nr=7:nf=-45,"
               "equalizer=f=120:width_type=q:width=1:g=2,equalizer=f=250:width_type=q:width=1:g=-1.5,"
               "equalizer=f=3200:width_type=q:width=1.2:g=2.5,deesser=i=0.35,"
               "acompressor=threshold=-22dB:ratio=3:attack=8:release=120:makeup=3,alimiter=limit=0.9")

# Energetic variant: brighter, punchier voice, slightly faster pace, upbeat music underneath
ENERGY_CHAIN = ("highpass=f=90,afftdn=nr=7:nf=-45,equalizer=f=140:width_type=q:width=1:g=1.5,equalizer=f=250:width_type=q:width=1:g=-2,"
                "equalizer=f=3500:width_type=q:width=1.2:g=4,equalizer=f=9000:width_type=h:width=4000:g=2,deesser=i=0.4,"
                "acompressor=threshold=-24dB:ratio=4:attack=6:release=100:makeup=5,alimiter=limit=0.9")
PACE = 1.07

def music(bpm=118):
    rng = np.random.default_rng(3); n = int(TOTAL * SR); out = np.zeros(n); beat = 60 / bpm
    note = lambda f, d, sh=0.0: np.sin(2*np.pi*f*T(d)) * np.exp(-T(d) * sh)
    chords = [(110, (220, 261.6, 329.6)), (87.3, (174.6, 220, 261.6)), (130.8, (261.6, 329.6, 392)), (98, (196, 246.9, 293.7))]
    for b in range(int(TOTAL / beat)):
        t0 = b * beat; bar = b // 4; root, tones = chords[bar % 4]
        k = T(.25); kick = np.sin(2*np.pi*np.cumsum(45 + 100*np.exp(-k*30))/SR) * np.exp(-k*14) * .9
        put(out, t0, kick)
        if b % 4 in (1, 3):
            c = T(.12); put(out, t0, rng.normal(0, 1, c.size) * np.exp(-c * 35) * .25)            # clap
        h = T(.05); hat = np.diff(rng.normal(0, 1, h.size + 1)) * np.exp(-h * 90) * .12
        put(out, t0 + beat / 2, hat)
        put(out, t0, note(root, beat * .95, 3) * .45)                                             # bass
        for i, f in enumerate((tones[0], tones[1], tones[2], tones[1])):                          # arpeggio, 16th-note pairs
            put(out, t0 + i * beat / 4, note(f, .22, 12) * .18)
    fade = np.minimum(1, np.minimum(np.arange(n) / SR / 1.0, (n - np.arange(n)) / SR / 2.0))
    return out * fade

# (cut start s, cut end s in the recording) -> (place at s, must end by s)
PARTS = [((0.0, 4.75), 0.05, 4.6), ((5.05, 14.95), 4.75, 13.3), ((17.0, 23.65), 13.75, 22.3),
         ((24.05, 33.75), 22.75, 31.3), ((34.25, 40.6), 31.5, 37.9)]

def tighten(x, thr_db=None, min_s=.45, keep_s=.3):
    """Shortens long silences inside a clip to keep_s; leaves the clip's start and end untouched."""
    fr = int(.01 * SR); n = x.size // fr
    rms = np.sqrt((x[:n*fr].reshape(n, fr) ** 2).mean(1) + 1e-12); db = 20*np.log10(rms)
    quiet = db < (np.percentile(db, 8) + 9 if thr_db is None else thr_db)   # "quiet" = just above this clip's own noise floor
    out, i = [], 0
    while i < n:
        j = i
        while j < n and quiet[j] == quiet[i]: j += 1
        seg = x[i*fr:j*fr]
        if quiet[i] and i > 0 and j < n and (j - i) * fr / SR >= min_s:
            h = int(keep_s / 2 * SR); seg = np.concatenate([seg[:h] * np.linspace(1, 0, h), seg[-h:] * np.linspace(0, 1, h)])
        out.append(seg); i = j
    return np.concatenate(out + [x[n*fr:]])

def polish(x, chain=None):
    with tempfile.TemporaryDirectory() as d:
        sf.write(f"{d}/a.wav", np.concatenate([np.zeros(int(.3*SR)), x]), SR)   # lead-in lets the noise reducer learn the room tone
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", f"{d}/a.wav", "-af", chain or VOICE_CHAIN, f"{d}/b.wav"], check=True)
        return sf.read(f"{d}/b.wav")[0][int(.3*SR):]

def stretch(x, f):
    with tempfile.TemporaryDirectory() as d:
        sf.write(f"{d}/a.wav", x, SR)
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", f"{d}/a.wav", "-af", f"atempo={f}", f"{d}/b.wav"], check=True)
        return sf.read(f"{d}/b.wav")[0]

def main(vin, rec, vout, mode="clean"):
    energetic = mode == "energetic"
    voice = sf.read(rec)[0]; voice = voice if voice.ndim == 1 else voice.mean(1)
    vo = np.zeros(int(TOTAL * SR))
    for (a, b), start, limit in PARTS:
        x = tighten(voice[int(a * SR):int(b * SR)], thr_db=-40); room = limit - start
        if energetic: x = stretch(x, PACE)
        used = x.size / SR
        if used > room: x = stretch(x, round(used / room * 1.01, 3)); print(f"part at {start}s sped up {used/room:.2f}x")
        x = polish(x[: int(room * SR)] if x.size / SR > room else x, ENERGY_CHAIN if energetic else None)
        put(vo, start, x); print(f"voice {start:5.2f} - {start + x.size/SR:5.2f}s (limit {limit})")
    fx = np.zeros_like(vo)
    for t, f in SFX: put(fx, t, f())
    with tempfile.TemporaryDirectory() as d:   # effects and music duck (get quieter) whenever the voice is speaking
        mu = music() * .5 if energetic else np.zeros_like(vo)
        sf.write(f"{d}/vo.wav", vo, SR); sf.write(f"{d}/fx.wav", fx * .6, SR); sf.write(f"{d}/mu.wav", mu, SR)
        graph = ("[2:a]asplit=3[vs1][vs2][vm];[1:a][vs1]sidechaincompress=threshold=0.02:ratio=10:attack=5:release=300[fd];"
                 "[3:a][vs2]sidechaincompress=threshold=0.015:ratio=8:attack=10:release=400[md];"
                 "[vm][fd][md]amix=inputs=3:normalize=0,loudnorm=I=-15:TP=-1.5:LRA=9,aresample=48000[a]")
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", vin, "-i", f"{d}/fx.wav", "-i", f"{d}/vo.wav", "-i", f"{d}/mu.wav", "-filter_complex", graph,
            "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-b:a", "160k", "-t", str(TOTAL), "-movflags", "+faststart", vout], check=True)

if __name__ == "__main__": main(*sys.argv[1:])
