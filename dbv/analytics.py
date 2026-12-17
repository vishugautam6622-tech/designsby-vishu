"""Pulls real metrics, writes reports, and runs the weekly learning loop. Missing stays missing."""
import json
from datetime import timedelta
from . import config, db, windsor

TOTALS = ["views","likes","comments","saves","shares","accounts_engaged","total_interactions"]
MEDIA = ["media_id","timestamp","media_type","media_permalink","media_like_count","media_comments_count",
         "media_reach","media_saved","media_shares","media_views"]

def pull(c):
    day = db.now().date().isoformat()
    def save(d, k, v):
        if v is not None: c.execute("INSERT OR REPLACE INTO account_metrics VALUES(?,?,?)", (d, k, v))
    for r in windsor.read(["followers_count","media_count"], None):
        for k, v in r.items(): save(day, k, v)
    for r in windsor.read(["date","reach_1d","follower_count_1d"]):
        for k in ("reach_1d","follower_count_1d"): save(r["date"], k, r.get(k))
    for r in windsor.read(["date"] + TOTALS, "last_7d"):
        for k in TOTALS: save(r["date"], k, r.get(k))
    for r in windsor.read(["date","profile_views_1d"], "last_7d"): save(r["date"], "profile_views_1d", r.get("profile_views_1d"))
    for m in windsor.read(MEDIA, "last_28dT"):
        if m.get("media_id"):
            c.execute("INSERT OR REPLACE INTO media_metrics VALUES(?,?,?)", (m["media_id"], day, json.dumps(m)))
    c.commit(); db.log(c, "analytics", "info", "metrics pulled")

def report(c, days, name):
    end = db.now().date(); start = end - timedelta(days=days)
    out = [f"# {name} report: {start} to {end}", "", "| Metric | Value |", "|---|---|"]
    for k, label, how in [("followers_count","Followers","last"),("follower_count_1d","New followers","sum"),
        ("reach_1d","Reach (sum of daily)","sum"),("views","Views / impressions","sum"),("likes","Likes","sum"),
        ("comments","Comments","sum"),("saves","Saves","sum"),("shares","Shares","sum"),
        ("total_interactions","Interactions","sum"),("profile_views_1d","Profile visits","sum")]:
        rows = c.execute("SELECT value FROM account_metrics WHERE metric=? AND day>=? ORDER BY day", (k, start.isoformat())).fetchall()
        v = "not available" if not rows else f"{(rows[-1][0] if how=='last' else sum(r[0] for r in rows)):,.0f}  ({len(rows)} day(s) of data)"
        out.append(f"| {label} | {v} |")
    d = config.DB_PATH.parent / "reports"; d.mkdir(exist_ok=True)
    f = d / f"{name.lower()}-{end}.md"; f.write_text("\n".join(out) + "\n"); return f

def learn(c, min_posts=8):
    latest = {}
    for r in c.execute("SELECT media_id, data FROM media_metrics ORDER BY day"): latest[r[0]] = json.loads(r[1])
    groups, n = {}, 0
    for p in c.execute("SELECT * FROM posts WHERE status='published' AND media_id IS NOT NULL"):
        m = latest.get(p["media_id"])
        if not m or not m.get("media_reach"): continue
        score = ((m.get("media_saved") or 0)*3 + (m.get("media_shares") or 0)*3 + (m.get("media_comments_count") or 0)*2 + (m.get("media_like_count") or 0)) / m["media_reach"]
        groups.setdefault(p["pillar"], []).append((score, p["topic"])); n += 1
    if n < min_posts:
        text = f"Only {n} published posts have reach data; {min_posts} are needed before changing the plan. No conclusions drawn."
    else:
        rank = sorted(groups.items(), key=lambda kv: -sum(s for s,_ in kv[1])/len(kv[1]))
        lines = [f"- {k}: weighted engagement/reach {sum(s for s,_ in v)/len(v):.3f} over {len(v)} posts; best: {max(v)[1]}" for k,v in rank]
        text = "Pillars, strongest first (small samples are directional only):\n" + "\n".join(lines) + \
               f"\n\nSuggested: add more ideas in '{rank[0][0]}' and rework hooks for '{rank[-1][0]}'."
    db.put(c, "learning", text); db.log(c, "learn", "info", text); return text
