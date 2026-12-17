"""Pre-publish checks. Returns a list of problems; an empty list means safe to send."""
import json, re, subprocess
from PIL import Image
from . import config

RISKY = {
  "sponsored / partnership": r"#ad\b|sponsor|paid partner|affiliate|promo code|discount code|brand deal",
  "unverified claim": r"\d+\s?%|\bguaranteed\b|\bproven\b|studies show|research shows|\busers loved\b|testimonial",
  "financial": r"₹|\binvest(ment|ing)?\b|\breturns on\b",
  "legal or sensitive": r"\blawsuit\b|\blegal\b|\belection\b|\breligio|\bpolitic|\bcaste\b|\bsuicide\b",
}
MANUAL_PILLARS = {"Case study": "case study: owner confirms project facts",
                  "Personal design journey": "personal story: must come from the owner"}

def needs_approval(text, pillar):
    if pillar in MANUAL_PILLARS: return MANUAL_PILLARS[pillar]
    for label, pat in RISKY.items():
        if re.search(pat, text, re.I): return f"possible {label}"
    return None

def check(c, row):
    p = []
    cap = row["caption"] or ""
    media = json.loads(row["media"] or "[]")
    if not cap.strip(): p.append("caption is empty")
    if len(cap) > 2200: p.append("caption over 2,200 characters")
    if len(re.findall(r"#\w+", cap)) > 5: p.append("more than 5 hashtags")
    if c.execute("SELECT 1 FROM posts WHERE id<>? AND status='published' AND (content_hash=? OR caption=?)",
                 (row["id"], row["content_hash"], cap)).fetchone(): p.append("duplicate of a published post")
    if not media: p.append("no media")
    paths = [config.MEDIA_DIR / m for m in media]
    for f in paths:
        if not f.exists(): p.append(f"missing file {f.name}")
    if p: return p
    if row["kind"] == "reel":
        f = paths[0]
        info = json.loads(subprocess.check_output(["ffprobe","-v","error","-show_entries",
               "format=duration:stream=width,height,codec_type","-of","json",str(f)]))
        dur = float(info["format"]["duration"])
        v = next(s for s in info["streams"] if s["codec_type"] == "video")
        if f.suffix.lower() not in (".mp4", ".mov"): p.append("reel must be MP4 or MOV")
        if not 15 <= dur <= 45: p.append(f"reel is {dur:.1f}s; brand rule is 15-45s")
        if f.stat().st_size > 1024**3: p.append("reel over 1 GB")
        if abs(v["width"]/v["height"] - 9/16) > .01: p.append("reel is not 9:16")
    else:
        if row["kind"] == "carousel" and not 2 <= len(paths) <= 10: p.append("carousel needs 2-10 items")
        for f in paths:
            with Image.open(f) as im:
                if im.format != "JPEG": p.append(f"{f.name} is not JPEG")
                if not 0.8 <= im.width/im.height <= 1.91: p.append(f"{f.name} aspect ratio outside 4:5 to 1.91:1")
            if f.stat().st_size > 8*1024*1024: p.append(f"{f.name} over 8 MB")
    return p
