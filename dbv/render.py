"""Brand renderer: HTML/CSS -> JPEG slides via Chromium, scenes -> MP4 via ffmpeg."""
import html, subprocess
from pathlib import Path
from playwright.sync_api import sync_playwright
from . import config

FONTS = config.ROOT / "assets" / "fonts"
def css(w, h):
    faces = "".join(f"@font-face{{font-family:I;font-weight:{x};src:url('{(FONTS/f'inter-latin-{x}-normal.woff2').as_uri()}')}}" for x in (400,600,800))
    return faces + f"""
*{{box-sizing:border-box;margin:0}}
body{{width:{w}px;height:{h}px;background:#F6F4EF;color:#141414;font-family:I,sans-serif;
 padding:96px 88px;display:flex;flex-direction:column}}
.top,.foot{{display:flex;justify-content:space-between;font-size:26px;color:#77736A;letter-spacing:.04em}}
.main{{flex:1;display:flex;flex-direction:column;justify-content:center}}
.k{{color:#4B3FE4;font-weight:600;font-size:28px;letter-spacing:.16em;text-transform:uppercase;margin-bottom:32px}}
h1{{font-size:88px;line-height:1.06;font-weight:800;letter-spacing:-.03em}}
p{{font-size:40px;line-height:1.42;color:#45423C;margin-top:40px}}
.rule{{width:88px;height:8px;background:#4B3FE4;border-radius:8px;margin-top:56px}}
body.dark{{background:#141414;color:#F6F4EF}} .dark p{{color:#C7C2B7}} .dark .k{{color:#A59DFF}}
"""

def page_html(s, i, n, w, h):
    e = lambda x: html.escape(x or "").replace("\n", "<br>")
    dark = "dark" if s.get("dark") else ""
    count = f"{i+1:02d} / {n:02d}" if n > 1 else ""
    return f"""<!doctype html><meta charset=utf-8><style>{css(w,h)}</style><body class="{dark}">
<div class=top><span>Designs by Vishu</span><span>{count}</span></div>
<div class=main><div class=k>{e(s.get('kicker'))}</div><h1>{e(s['title'])}</h1>
{'<p>'+e(s['body'])+'</p>' if s.get('body') else '<div class=rule></div>'}</div>
<div class=foot><span>@{config.USERNAME}</span><span>{e(s.get('foot'))}</span></div>"""

def images(slides, outdir, w=1080, h=1350):
    outdir = Path(outdir); outdir.mkdir(parents=True, exist_ok=True)
    for old in outdir.glob("*.jpg"): old.unlink()
    out = []
    with sync_playwright() as p:
        b = p.chromium.launch(); pg = b.new_page(viewport={"width": w, "height": h})
        for i, s in enumerate(slides):
            f = outdir / "_page.html"; f.write_text(page_html(s, i, len(slides), w, h))
            pg.goto(f.as_uri()); pg.evaluate("document.fonts.ready")
            if pg.evaluate(f"document.body.scrollHeight > {h}"):
                raise ValueError(f"text overflows on slide {i+1}; shorten it")
            path = outdir / f"{i+1:02d}.jpg"
            pg.screenshot(path=str(path), type="jpeg", quality=92); out.append(path); f.unlink()
        b.close()
    return out

def reel(scenes, outdir, fade=0.4):
    outdir = Path(outdir)
    frames = images(scenes, outdir, 1080, 1920)
    durs = [float(s.get("seconds", 4)) for s in scenes]
    cmd = ["ffmpeg", "-y", "-loglevel", "error"]
    for f, d in zip(frames, durs): cmd += ["-loop", "1", "-framerate", "30", "-t", str(d), "-i", str(f)]
    n = len(frames)
    cmd += ["-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo"]
    parts, last, t = [], "0:v", 0.0
    for i in range(1, n):
        t += durs[i-1] - fade
        parts.append(f"[{last}][{i}:v]xfade=transition=fade:duration={fade}:offset={t:.2f}[v{i}]"); last = f"v{i}"
    parts.append(f"[{last}]format=yuv420p[out]")
    mp4 = outdir / "reel.mp4"
    total = sum(durs) - fade * (n - 1)
    cmd += ["-filter_complex", ";".join(parts), "-map", "[out]", "-map", f"{n}:a", "-t", f"{total:.2f}",
            "-c:v", "libx264", "-crf", "20", "-r", "30", "-c:a", "aac", "-movflags", "+faststart", str(mp4)]
    subprocess.run(cmd, check=True)
    cover = outdir / "cover.jpg"; frames[0].rename(cover)
    for f in frames[1:]: f.unlink()
    return mp4, cover
