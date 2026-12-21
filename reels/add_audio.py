"""Adds a synthetic voiceover and generated sound effects to the animated UX-mistakes reel.
Usage: python reels/add_audio.py VIDEO_IN VIDEO_OUT MODEL.onnx VOICES.bin [voice]"""
import subprocess, sys, tempfile
import numpy as np, soundfile as sf
from kokoro_onnx import Kokoro

SR, TOTAL = 24000, 38.0
LINES = [  # (start s, latest end s, text)
 (0.25, 4.5,  "Three UX mistakes in a medication app, and how to fix each one."),
 (4.75, 13.2, "Mistake one. Tiny tap targets. A small button is hard to hit with a thumb. Make it about forty-four pixels tall."),
 (13.75, 22.2, "Mistake two. Colour as the only clue. If colour is the only signal, some people will miss it. Add an icon and a word."),
 (22.75, 31.2, "Mistake three. No feedback after a tap. If nothing happens, people tap again. Confirm it, and offer undo."),
 (31.5, 37.6, "Which one have you seen? Follow for more UX tips."),
]
rng = np.random.default_rng(7)
T = lambda d: np.arange(int(d * SR)) / SR

def click():  t = T(.07); return (np.sin(2*np.pi*1900*t)*np.exp(-t*90) + rng.normal(0, .4, t.size)*np.exp(-t*220)) * .5
def thud():   t = T(.2);  return np.sin(2*np.pi*(150 - 60*t)*t)*np.exp(-t*24) * .8
def pop():    t = T(.12); return np.sin(2*np.pi*(700 - 3000*t)*t)*np.exp(-t*30) * .6
def whoosh():
    t = T(.45); f = 250 + 2600*(t/.45)**2; ph = 2*np.pi*np.cumsum(f)/SR
    n = np.convolve(rng.normal(0, 1, t.size), np.ones(6)/6, mode="same")
    return (np.sin(ph)*.35 + n*.35) * np.hanning(t.size) * .55
def chime(f0=784):
    t = T(.9); out = np.zeros(t.size)
    for i, f in enumerate((f0, f0*1.5, f0*2)):
        s = int(i*.09*SR); n = t.size - s
        out[s:] += (np.sin(2*np.pi*f*t[:n]) + .3*np.sin(2*np.pi*2*f*t[:n]))*np.exp(-t[:n]*5)
    return out * .22

SFX = [(4.05, whoosh), (6.4, thud), (7.8, thud), (9.2, chime), (9.8, pop), (13.05, whoosh), (18.4, pop), (18.45, chime),
       (22.05, whoosh), (24.3, click), (25.8, click), (27.1, chime), (31.05, whoosh), (31.5, lambda: chime(659))]

def put(buf, start, x):
    i = int(start * SR); x = x[: max(0, buf.size - i)]; buf[i:i + x.size] += x

def main(vin, vout, model, voices, voice="am_michael"):
    k = Kokoro(model, voices); voice = voice if voice in k.get_voices() else "am_adam"
    vo = np.zeros(int(TOTAL * SR)); report = []
    for start, end, text in LINES:
        x, sr = k.create(text, voice=voice, speed=1.0, lang="en-us"); assert sr == SR, sr
        if x.size / SR > end - start:                      # too long for its scene: speed up, never cut
            x, _ = k.create(text, voice=voice, speed=min(1.3, x.size / SR / (end - start) * 1.03), lang="en-us")
        put(vo, start, x); report.append((start, start + x.size / SR, end))
    fx = np.zeros_like(vo)
    for t, f in SFX: put(fx, t, f())
    mix = vo * 1.0 + fx * .55
    mix = mix / max(1.0, np.abs(mix).max() / .9)
    with tempfile.TemporaryDirectory() as d:
        sf.write(f"{d}/mix.wav", mix, SR)
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", vin, "-i", f"{d}/mix.wav", "-map", "0:v", "-map", "1:a",
            "-c:v", "copy", "-af", "loudnorm=I=-16:TP=-1.5:LRA=11,aresample=48000", "-c:a", "aac", "-b:a", "160k",
            "-t", str(TOTAL), "-movflags", "+faststart", vout], check=True)
    for s, e, lim in report: print(f"voice {s:5.2f}-{e:5.2f}s (scene allows until {lim}s) {'OK' if e <= lim + .3 else 'RUNS LONG'}")
    print("voice used:", voice)

if __name__ == "__main__": main(*sys.argv[1:])
