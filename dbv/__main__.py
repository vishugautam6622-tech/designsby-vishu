import json, sys
from . import analytics, calendar, comments, config, content, db, publisher, research

def main(job):
    c = db.connect()
    try:
        if job == "init":
            calendar.seed(c, config.ROOT / "content" / "ideas.json"); calendar.roll(c)
            for f in sorted((config.ROOT / "content").glob("20*.json")):
                content.build(c, f.stem, json.load(open(f)))
        elif job == "publish":
            r = publisher.run(c)
            if r in ("needs_check", "media_unreachable"): sys.exit(1)
        elif job == "comments": comments.run(c)
        elif job == "daily":
            calendar.roll(c); research.run(c); analytics.pull(c); analytics.report(c, 1, "Daily")
            t = db.now()
            if t.weekday() == 0: analytics.report(c, 7, "Weekly"); analytics.learn(c)
            if t.day == 1: analytics.report(c, 30, "Monthly")
        else: sys.exit("usage: python -m dbv [init|publish|comments|daily]")
    except SystemExit: raise
    except Exception as e:
        db.log(c, job, "error", f"{type(e).__name__}: {e}"); raise

main(sys.argv[1] if len(sys.argv) > 1 else "")
