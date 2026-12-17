"""Turn a content spec into rendered assets and attach it to a calendar slot."""
import hashlib, json
from . import config, db, render, validate

def build(c, slot, spec):
    row = c.execute("SELECT * FROM posts WHERE slot=?", (slot,)).fetchone()
    if not row: raise ValueError(f"no calendar slot {slot}")
    if row["status"] in ("publishing", "published", "needs_check"):
        raise ValueError(f"slot {slot} is {row['status']}; refusing to replace it")
    kind = spec["kind"]
    d = config.MEDIA_DIR / slot
    if kind == "carousel":
        if not 5 <= len(spec["slides"]) <= 8: raise ValueError("a carousel needs 5-8 slides")
        files = render.images(spec["slides"], d)
    elif kind == "image":
        files = render.images(spec["slides"][:1], d)
    elif kind == "reel":
        files = list(render.reel(spec["slides"], d))
    else: raise ValueError(f"unknown kind {kind}")
    media = [str(f.relative_to(config.MEDIA_DIR)) for f in files]
    caption = spec["caption"].strip() + "\n\n" + " ".join(spec.get("hashtags", []))
    h = hashlib.sha256(json.dumps([kind, spec["slides"]], sort_keys=True).encode()).hexdigest()
    if c.execute("SELECT 1 FROM posts WHERE content_hash=? AND slot<>?", (h, slot)).fetchone():
        raise ValueError("duplicate: this exact content is already on another date")
    reason = spec.get("hold") or validate.needs_approval(caption + " " + json.dumps(spec["slides"]), row["pillar"])
    status = "held" if reason else "ready"
    c.execute("""UPDATE posts SET topic=?,kind=?,spec=?,caption=?,media=?,content_hash=?,status=?,hold_reason=?,error=NULL,attempts=0
                 WHERE slot=?""", (spec.get("topic", row["topic"]), kind, json.dumps(spec), caption, json.dumps(media), h, status, reason, slot))
    c.commit()
    db.log(c, "content", "info", f"{slot} {kind} rendered -> {status}", reason=reason)
    return status, files
