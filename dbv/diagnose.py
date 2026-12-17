"""Temporary: says why the key is rejected. Logs only status codes and yes/no facts, never the key."""
import os, urllib.request, urllib.parse, urllib.error
from . import db
raw = os.getenv("WINDSOR_API_KEY", ""); k = raw.strip()
def status(req):
    try:
        with urllib.request.urlopen(req, timeout=30) as r: return str(r.status)
    except urllib.error.HTTPError as e: return str(e.code)
    except Exception as e: return type(e).__name__
q = urllib.parse.urlencode({"api_key": k, "fields": "followers_count", "date_preset": "last_7d"})
rest = status(urllib.request.Request("https://connectors.windsor.ai/instagram?" + q))
facts = {"looks like a URL": "http" in k.lower() or "api_key" in k.lower(), "starts with Bearer": k.lower().startswith("bearer"),
         "has quotes": any(x in k for x in "\"'"), "has spaces inside": len(k.split()) > 1, "masked with dots or stars": any(x in k for x in "*•…")}
bad = [n for n, v in facts.items() if v]
db.log(db.connect(), "diagnose", "info", f"REST api status {rest}; key problems spotted: {bad or 'none'}")
