"""Publishes at most one due, validated post. Never retries a publish whose outcome is unknown."""
import json, os, re, urllib.request
from datetime import datetime, time, timedelta
from . import config, db, validate, windsor

def due(c, now):
    forced = os.getenv("DBV_PUBLISH_SLOT", "").strip()   # owner asked for this slot to go out now
    if forced: return c.execute("SELECT * FROM posts WHERE slot=? AND status='ready'", (forced,)).fetchone()
    hh, mm = map(int, db.get(c, "post_time").split(":"))
    for row in c.execute("SELECT * FROM posts WHERE status='ready' ORDER BY slot"):
        at = datetime.combine(datetime.fromisoformat(row["slot"]).date(), time(hh, mm), config.TZ)
        if at <= now <= at + timedelta(hours=config.LATE_WINDOW_HOURS): return row
    return None

def media_url(base, path):
    # raw.githubusercontent.com serves MP4 as application/octet-stream, so videos go through jsDelivr
    gh = re.fullmatch(r"https://raw\.githubusercontent\.com/([^/]+/[^/]+)/main/(.+)", base)
    if gh and path.lower().endswith(".mp4"):
        return f"https://cdn.jsdelivr.net/gh/{gh[1]}@{os.getenv('GITHUB_SHA') or 'main'}/{gh[2]}/{path}"
    return f"{base}/{path}"

def request_for(row):
    base = config.media_base_url()
    if not base.startswith("https://"): raise ValueError("MEDIA_BASE_URL must be a public https URL")
    urls = [media_url(base, m) for m in json.loads(row["media"])]
    cap = row["caption"]
    if row["kind"] == "image": return "create_image_post", {"image_url": urls[0], "caption": cap}, urls
    if row["kind"] == "carousel": return "create_carousel_post", {"image_urls": urls, "caption": cap}, urls
    return "create_video_post", {"video_url": urls[0], "cover_url": urls[1], "caption": cap, "share_to_feed": True}, urls

def reachable(url):
    for i in range(config.MAX_RETRIES):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, method="HEAD"), timeout=20) as r:
                video_ok = not url.lower().endswith(".mp4") or r.headers.get_content_type() == "video/mp4"
                if r.status == 200 and video_ok: return True
        except Exception: pass
    return False

def find_live(caption):
    norm = lambda s: " ".join((s or "").split())
    for m in windsor.read(["media_id", "media_caption", "media_permalink"], "last_7dT"):
        if norm(m.get("media_caption")) == norm(caption): return m
    return None

def run(c, now=None, live=None):
    now = now or db.now(); live = config.live() if live is None else live
    for stuck in c.execute("SELECT * FROM posts WHERE status IN ('publishing','needs_check')").fetchall():
        if not live: break
        m = find_live(stuck["caption"])
        if m: _done(c, stuck, m, now)
        else:
            db.log(c, "publish", "error", f"{stuck['slot']} has an unknown outcome; publishing paused until you check Instagram")
            return "needs_check"
    row = due(c, now)
    if not row: db.log(c, "publish", "info", "nothing due"); return "nothing_due"
    today = now.date().isoformat()
    n = c.execute("SELECT count(*) FROM posts WHERE status='published' AND substr(published_at,1,10)=?", (today,)).fetchone()[0]
    if n >= config.MAX_POSTS_PER_DAY and not os.getenv("DBV_PUBLISH_SLOT"): return "daily_cap"
    problems = validate.check(c, row)
    if problems:
        c.execute("UPDATE posts SET status='held', hold_reason=? WHERE id=?", ("; ".join(problems), row["id"])); c.commit()
        db.log(c, "publish", "warn", f"{row['slot']} failed validation", problems=problems); return "invalid"
    if not live:
        db.log(c, "publish", "info", f"DRY RUN: {row['slot']} {row['kind']} passed all checks and would publish now"); return "dry_run"
    if db.get(c, "automation_enabled") != "true":
        db.log(c, "publish", "info", "automation is switched off"); return "disabled"
    action, params, urls = request_for(row)
    if not all(reachable(u) for u in urls):
        c.execute("UPDATE posts SET attempts=attempts+1, error='media URL not reachable' WHERE id=?", (row["id"],))
        c.execute("UPDATE posts SET status='failed' WHERE id=? AND attempts>=?", (row["id"], config.MAX_RETRIES)); c.commit()
        db.log(c, "publish", "error", "media URL not reachable; nothing was sent"); return "media_unreachable"
    if find_live(row["caption"]):
        _done(c, row, find_live(row["caption"]), now); return "already_live"
    c.execute("UPDATE posts SET status='publishing', attempts=attempts+1 WHERE id=?", (row["id"],)); c.commit()
    try:
        windsor.action(action, params)
    except Exception as e:
        c.execute("UPDATE posts SET status='needs_check', error=? WHERE id=?", (str(e)[:500], row["id"])); c.commit()
        db.log(c, "publish", "error", f"{row['slot']}: publish call failed, outcome unknown", error=str(e)[:500]); return "needs_check"
    _done(c, row, find_live(row["caption"]) or {}, now)
    return "published"

def _done(c, row, m, now):
    c.execute("UPDATE posts SET status='published', published_at=?, media_id=?, permalink=?, error=NULL WHERE id=?",
              (now.isoformat(timespec="seconds"), m.get("media_id"), m.get("media_permalink"), row["id"])); c.commit()
    db.log(c, "publish", "info", f"{row['slot']} published", permalink=m.get("media_permalink"))
