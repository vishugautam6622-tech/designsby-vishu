"""Animated explainer reel (38 s, 9:16): 3 UX mistakes in a medication-app concept. Run: python reels/ux_mistakes_meditrack.py OUTDIR"""
import subprocess, sys
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
FONTS = "".join(f"@font-face{{font-family:I;font-weight:{w};src:url('{(ROOT/'assets'/'fonts'/f'inter-latin-{w}-normal.woff2').as_uri()}')}}" for w in (400, 600, 800))
FPS, DUR = 15, 38.0

def cap(kicker, title, b1, b2, cls=""):
    return (f'<div class="cap"><div class="k">{kicker}</div><div class="t {cls}">{title}</div></div>'
            f'<div class="b b1">{b1}</div><div class="b b2">{b2}</div>')

def phone(inner): return f'<div class="phone"><div class="notch"></div><div class="ph-h">Today</div>{inner}</div>'
CARD = lambda name, time, right="", cls="": f'<div class="card {cls}"><div class="row"><div><div class="nm">{name}</div><div class="tm">{time}</div></div>{right}</div>'
HTML = f"""<!doctype html><meta charset=utf-8><style>{FONTS}
*{{box-sizing:border-box;margin:0}}
body{{width:540px;height:960px;overflow:hidden;background:#F6F4EF;font-family:I,sans-serif;color:#141414;position:relative}}
.top,.foot{{position:absolute;left:44px;right:44px;display:flex;justify-content:space-between;font-size:13px;color:#77736A;letter-spacing:.04em}}
.top{{top:44px}}.foot{{bottom:44px}}
.scene{{position:absolute;inset:0;opacity:0}}
.cap{{position:absolute;left:44px;right:44px;top:96px}}
.k{{color:#4B3FE4;font-weight:600;font-size:14px;letter-spacing:.16em;text-transform:uppercase;margin-bottom:12px}}
.t{{font-size:40px;line-height:1.08;font-weight:800;letter-spacing:-.03em}}.t.big{{font-size:44px}}
.b{{position:absolute;left:44px;right:44px;top:178px;font-size:24px;line-height:1.35;color:#45423C;opacity:0}}
.phone{{position:absolute;left:130px;top:330px;width:280px;height:540px;border:8px solid #141414;border-radius:40px;background:#fff;padding:36px 14px 14px;overflow:hidden}}
.notch{{position:absolute;top:8px;left:80px;width:80px;height:18px;border-radius:12px;background:#141414}}
.ph-h{{font-weight:800;font-size:20px;margin:6px 4px 14px}}
.swap{{position:relative;height:130px;margin-bottom:12px}}.swap>.card{{position:absolute;left:0;right:0;top:0;margin:0}}
.card{{background:#F6F4EF;border-radius:16px;padding:14px;margin-bottom:12px;border:2px solid transparent;position:relative}}
.row{{display:flex;justify-content:space-between;align-items:center}}
.nm{{font-weight:600;font-size:15px}}.tm{{font-size:12px;color:#77736A;margin-top:2px}}
.btn{{font-size:9px;background:#DAD6CC;border-radius:5px;padding:3px 6px;font-weight:600}}
.bigbtn{{margin-top:12px;height:46px;border-radius:12px;background:#4B3FE4;color:#fff;font-weight:600;font-size:15px;display:flex;align-items:center;justify-content:center}}
.red{{border-color:#D64545;background:#FDECEC}}
.ok{{color:#1F9D63;font-weight:600;font-size:13px}}
.chip{{position:absolute;right:14px;top:50%;margin-top:-13px;background:#D64545;color:#fff;font-size:12px;font-weight:600;padding:5px 10px 5px 6px;border-radius:999px;display:flex;gap:6px;align-items:center;opacity:0}}
.ic{{width:16px;height:16px;border-radius:50%;background:#fff;color:#D64545;font-size:11px;font-weight:800;display:flex;align-items:center;justify-content:center}}
.finger{{position:absolute;width:40px;height:40px;border-radius:50%;background:rgba(75,63,228,.28);border:2px solid #4B3FE4;opacity:0}}
.bubble{{position:absolute;background:#141414;color:#fff;font-size:12px;font-weight:600;padding:6px 10px;border-radius:999px;opacity:0}}
.phone::after{{content:'';position:absolute;left:90px;right:90px;bottom:10px;height:5px;border-radius:3px;background:#DAD6CC}}
.undo{{color:#4B3FE4;font-weight:600;font-size:13px}}
#s4{{background:#141414;color:#F6F4EF;z-index:5;display:flex;flex-direction:column;justify-content:center;padding:0 44px}}
#s4 .k{{color:#A59DFF}}#s4 .t{{font-size:46px}}#s4 p{{font-size:20px;color:#C7C2B7;margin-top:28px;line-height:1.4}}
</style><body>
<div class=top><span>Designs by Vishu</span><span>Concept project: MediTrack</span></div>
<div class=foot><span>@designsby.vishu</span><span>UX tips</span></div>

<div class=scene id=s0 style="opacity:1">{cap("Quick UX check","3 UX mistakes in a medication app","and how to fix each one.","", "big").replace('class="b b1"','class="b" style="opacity:1;top:240px"')}
{phone(CARD("Morning vitamin","8:00 AM",'<div class="btn">Done</div>')+"</div>"+CARD("Evening tablet","8:00 PM",'<div class="btn">Done</div>')+"</div>")}</div>

<div class=scene id=s1>{cap("Mistake 1 of 3","Tiny tap targets","Too small for a thumb.","Fix: make it about 44 px tall.")}
{phone('<div class="swap"><div id=c1a class=card><div class=row><div><div class=nm>Morning vitamin</div><div class=tm>8:00 AM</div></div><div class=btn>Done</div></div></div>'
 '<div id=c1b class=card><div class=row><div><div class=nm>Morning vitamin</div><div class=tm>8:00 AM</div></div></div><div class=bigbtn>Done</div></div></div>')}
<div class=finger id=f1 style="left:{130+8+14+14+200-20}px;top:{330+8+36+6+24+14+14+17-20}px"></div>
<div class=bubble id=bub style="left:300px;top:552px">about 44 px</div></div>

<div class=scene id=s2>{cap("Mistake 2 of 3","Colour as the only clue","Missed or not? Only colour says so.","Fix: add an icon and a word.")}
{phone(CARD("Morning vitamin","8:00 AM",'<div class="ok">Taken</div>')+"</div>"+CARD("Evening tablet","Yesterday, 8:00 PM",'<div style="width:70px"></div><div class="chip" id=chip><span class=ic>!</span>Missed</div>',"red")+"</div>")}</div>

<div class=scene id=s3>{cap("Mistake 3 of 3","No feedback after a tap","Tap, and nothing happens.","Fix: confirm it, and offer undo.")}
{phone('<div class="swap"><div id=c3a class=card><div class=row><div><div class=nm>Morning vitamin</div><div class=tm>8:00 AM</div></div><div class=btn style="font-size:11px;padding:6px 12px">Done</div></div></div>'
 '<div id=c3b class=card><div class=row><div><div class=nm>Morning vitamin</div><div class=tm>Taken at 8:05 AM</div></div><div class=undo>Undo</div></div></div></div>')}
<div class=finger id=f3 style="left:{130+8+14+14+195-20}px;top:{330+8+36+6+24+14+14+17-20}px"></div></div>

<div class=scene id=s4><div class=k>Your turn</div><div class=t>Which one have you seen?</div><p>Concept project: MediTrack.<br>Follow @designsby.vishu for more UX tips.</p></div>
<script>
const anims=[];
function A(sel,kf,start,dur,ease){{document.querySelectorAll(sel).forEach(e=>anims.push(e.animate(kf,{{delay:start*1000,duration:dur*1000,fill:'both',easing:ease||'cubic-bezier(.2,.8,.2,1)'}})))}}
function show(sel,a,b,f=.35){{const n=b-a;A(sel,[{{opacity:0}},{{opacity:1,offset:f/n}},{{opacity:1,offset:1-f/n}},{{opacity:0}}],a,n,'linear')}}
function appear(sel,a){{A(sel,[{{opacity:0,transform:'translateY(10px)'}},{{opacity:1,transform:'none'}}],a,.45)}}
function tapAt(sel,pts){{ // pts: [time,dx,dy,scale,opacity]
  const t0=pts[0][0],n=pts[pts.length-1][0]-t0;
  A(sel,pts.map(p=>({{offset:(p[0]-t0)/n,transform:`translate(${{p[1]}}px,${{p[2]}}px) scale(${{p[3]}})`,opacity:p[4]}})),t0,n,'ease-in-out')}}
A('#s0',[{{opacity:1}},{{opacity:1,offset:.92}},{{opacity:0}}],0,4.6,'linear');
show('#s1',4,13.4,.4);show('#s2',13,22.4,.4);show('#s3',22,31.4,.4);
A('#s4',[{{opacity:0}},{{opacity:1,offset:.06}},{{opacity:1}}],31,7,'linear');
// scene 1
show('#s1 .b1',4.6,9,.3);show('#s1 .b2',9,13.4,.3);show('#c1a',4,9.3,.3);show('#c1b',9,13.4,.3);
tapAt('#f1',[[5.5,-70,30,1,0],[6.0,-45,28,1,1],[6.4,-45,28,.8,1],[6.8,-45,28,1,1],[7.4,40,36,1,1],[7.8,40,36,.8,1],[8.2,40,36,1,1],[8.9,40,36,1,0]]);
appear('#bub',9.8);
// scene 2
show('#s2 .b1',13.6,18,.3);show('#s2 .b2',18,22.4,.3);appear('#chip',18.4);
// scene 3
show('#s3 .b1',22.6,27,.3);show('#s3 .b2',27,31.4,.3);show('#c3a',22,27.3,.3);show('#c3b',27,31.4,.3);
tapAt('#f3',[[23.6,0,0,1,0],[24.0,0,0,1,1],[24.3,0,0,.75,1],[24.6,0,0,1,1],[25.5,0,0,1,1],[25.8,0,0,.75,1],[26.1,0,0,1,1],[26.9,0,0,1,0]]);
window.seek=t=>{{anims.forEach(x=>{{x.pause();x.currentTime=t*1000}})}};
</script>"""

def main(out):
    out = Path(out); out.mkdir(parents=True, exist_ok=True)
    for f in out.glob("f*.jpg"): f.unlink()
    n = int(DUR * FPS)
    with sync_playwright() as p:
        b = p.chromium.launch(); pg = b.new_page(viewport={"width": 540, "height": 960}, device_scale_factor=2)
        h = out / "_reel.html"; h.write_text(HTML); pg.goto(h.as_uri()); pg.evaluate("document.fonts.ready")
        for i in range(n):
            pg.evaluate(f"seek({i / FPS})")
            pg.screenshot(path=str(out / f"f{i:04d}.jpg"), type="jpeg", quality=88)
            if i == int(1.6 * FPS): pg.screenshot(path=str(out / "cover.jpg"), type="jpeg", quality=92)
        b.close(); h.unlink()
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(FPS), "-i", str(out / "f%04d.jpg"),
        "-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo", "-t", str(DUR), "-r", "30", "-c:v", "libx264", "-crf", "20",
        "-pix_fmt", "yuv420p", "-c:a", "aac", "-shortest", "-movflags", "+faststart", str(out / "reel.mp4")], check=True)
    for f in out.glob("f*.jpg"): f.unlink()

if __name__ == "__main__": main(sys.argv[1])
