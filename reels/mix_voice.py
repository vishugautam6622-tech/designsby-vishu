"""Mixes a recorded voiceover (one take, 5 parts) into the animated reel with generated sound effects.
Usage: python reels/mix_voice.py VIDEO_IN RECORDING_WAV_24K VIDEO_OUT"""
import subprocess, sys, tempfile
import numpy as np, soundfile as sf
sys.path.insert(0, __file__.rsplit("/", 1)[0])
from add_audio import SR, TOTAL, SFX, put

# (cut start s, cut end s in the recording) -> (place at s, must end by s)
PARTS = [((0.0, 4.75), 0.05, 4.6), ((5.05, 14.95), 4.75, 13.3), ((17.0, 23.65), 13.75, 22.3),
         ((24.05, 33.75), 22.75, 31.3), ((34.25, 40.6), 31.5, 37.9)]

def tighten(x, thr_db=-40, min_s=.45, keep_s=.3):
    """Shortens long silences inside a clip to keep_s; leaves the clip's start and end untouched."""
    fr = int(.01 * SR); n = x.size // fr
    rms = np.sqrt((x[:n*fr].reshape(n, fr) ** 2).mean(1) + 1e-12); quiet = 20*np.log10(rms) < thr_db
    out, i = [], 0
    while i < n:
        j = i
        while j < n and quiet[j] == quiet[i]: j += 1
        seg = x[i*fr:j*fr]
        if quiet[i] and i > 0 and j < n and (j - i) * fr / SR >= min_s:
            h = int(keep_s / 2 * SR); seg = np.concatenate([seg[:h] * np.linspace(1, 0, h), seg[-h:] * np.linspace(0, 1, h)])
        out.append(seg); i = j
    return np.concatenate(out + [x[n*fr:]])

def stretch(x, f):
    with tempfile.TemporaryDirectory() as d:
        sf.write(f"{d}/a.wav", x, SR)
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", f"{d}/a.wav", "-af", f"atempo={f}", f"{d}/b.wav"], check=True)
        return sf.read(f"{d}/b.wav")[0]

def main(vin, rec, vout):
    with tempfile.TemporaryDirectory() as d:   # clean the voice: rumble filter, noise reduction, gentle compression
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", rec, "-af",
            "highpass=f=70,afftdn=nr=10:nf=-40,acompressor=threshold=-20dB:ratio=3:attack=5:release=80", f"{d}/clean.wav"], check=True)
        voice = sf.read(f"{d}/clean.wav")[0]
        voice = voice if voice.ndim == 1 else voice.mean(1)
    vo = np.zeros(int(TOTAL * SR))
    for (a, b), start, limit in PARTS:
        x = tighten(voice[int(a * SR):int(b * SR)]); room = limit - start; used = x.size / SR
        if used > room: x = stretch(x, round(used / room * 1.01, 3)); print(f"part at {start}s sped up {used/room:.2f}x")
        x = x[: int(room * SR)] if x.size / SR > room else x
        put(vo, start, x); print(f"voice {start:5.2f} - {start + x.size/SR:5.2f}s (limit {limit})")
    fx = np.zeros_like(vo)
    for t, f in SFX: put(fx, t, f())
    mix = vo + fx * .45; mix = mix / max(1.0, np.abs(mix).max() / .9)
    with tempfile.TemporaryDirectory() as d:
        sf.write(f"{d}/mix.wav", mix, SR)
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", vin, "-i", f"{d}/mix.wav", "-map", "0:v", "-map", "1:a", "-c:v", "copy",
            "-af", "loudnorm=I=-16:TP=-1.5:LRA=11,aresample=48000", "-c:a", "aac", "-b:a", "160k", "-t", str(TOTAL), "-movflags", "+faststart", vout], check=True)

if __name__ == "__main__": main(*sys.argv[1:])
