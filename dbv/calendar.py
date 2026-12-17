import json, re
from datetime import date, timedelta
from . import db

PILLARS = ["UX educational carousel", "Figma tips", "UX mistakes", "UI inspiration",
           "Case study", "Reel", "Personal design journey"]   # Monday..Sunday

def topic_key(topic):
    return " ".join(sorted(set(re.findall(r"[a-z0-9]+", topic.lower())) - {"a","an","the","in","of","to","for","your"}))

def add_idea(c, topic, pillar, source="manual"):
    if pillar not in PILLARS: raise ValueError(f"unknown pillar: {pillar}")
    cur = c.execute("INSERT OR IGNORE INTO ideas(topic,topic_key,pillar,source,created_at) VALUES(?,?,?,?,?)",
                    (topic, topic_key(topic), pillar, source, db.now().isoformat()))
    c.commit()
    return cur.rowcount == 1

def seed(c, path):
    n = 0
    for pillar, topics in json.load(open(path)).items():
        for t in topics: n += add_idea(c, t, pillar, "seed")
    return n

def roll(c, start=None, days=30):
    """Make sure every one of the next `days` days has a slot. Idempotent."""
    start = start or db.now().date()
    made = 0
    for i in range(days):
        d: date = start + timedelta(i)
        if c.execute("SELECT 1 FROM posts WHERE slot=?", (d.isoformat(),)).fetchone(): continue
        pillar = PILLARS[d.weekday()]
        idea = c.execute("SELECT * FROM ideas WHERE pillar=? AND used=0 ORDER BY id LIMIT 1", (pillar,)).fetchone()
        topic = idea["topic"] if idea else "(needs a topic)"
        c.execute("INSERT INTO posts(slot,pillar,topic,status) VALUES(?,?,?,'planned')", (d.isoformat(), pillar, topic))
        if idea: c.execute("UPDATE ideas SET used=1 WHERE id=?", (idea["id"],))
        made += 1
    c.commit()
    return made
