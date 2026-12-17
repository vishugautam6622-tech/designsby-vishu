"""Daily research: reads public design feeds and stores topic leads (title + link only, never article text)."""
import urllib.request, xml.etree.ElementTree as ET
from . import db

FEEDS = {"NN/g": "https://www.nngroup.com/feed/rss/", "UX Collective": "https://uxdesign.cc/feed",
         "Smashing": "https://www.smashingmagazine.com/feed/"}
SCHEMA = "CREATE TABLE IF NOT EXISTS leads(url TEXT PRIMARY KEY, title TEXT, source TEXT, found_at TEXT)"

def run(c):
    c.execute(SCHEMA); new = 0
    for name, url in FEEDS.items():
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "designsby-vishu-research/1.0"})
            root = ET.fromstring(urllib.request.urlopen(req, timeout=20).read())
            for it in root.iter("item"):
                t, l = it.findtext("title"), it.findtext("link")
                if t and l:
                    new += c.execute("INSERT OR IGNORE INTO leads VALUES(?,?,?,?)", (l.strip(), t.strip(), name, db.now().isoformat())).rowcount
        except Exception as e:
            db.log(c, "research", "warn", f"{name} feed failed", error=str(e)[:300])
    c.commit(); db.log(c, "research", "info", f"{new} new topic leads"); return new
