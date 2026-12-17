import os, re
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parent.parent
DB_PATH = Path(os.getenv("DBV_DB", ROOT / "data" / "manager.db"))
MEDIA_DIR = Path(os.getenv("DBV_MEDIA", ROOT / "media"))
TZ = ZoneInfo("Asia/Kolkata")
ACCOUNT_ID = "17841454613368191"
USERNAME = "designsby.vishu"

# Secrets and switches come from the environment only, never the database.
def api_key():
    # Accepts the bare key, or a Windsor URL that carries it as ?api_key=...
    v = os.getenv("WINDSOR_API_KEY", "").strip()
    m = re.search(r"api_key=([^&\s\"']+)", v)
    return m.group(1) if m else v
def media_base_url(): return os.getenv("MEDIA_BASE_URL", "").rstrip("/")
def live():           return os.getenv("DBV_LIVE", "false").lower() == "true"

MAX_RETRIES = 3
MAX_POSTS_PER_DAY = 1
MAX_REPLIES_PER_RUN = 5
LATE_WINDOW_HOURS = 6   # a slot missed by more than this is not posted
