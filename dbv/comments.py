"""Classifies comments. Only exact allowlisted cases get an automatic reply; everything else waits for the owner."""
import hashlib, re
from . import config, db, windsor

RULES = [  # first match wins; risky categories are checked before friendly ones
 ("sensitive", r"suicide|kill|die\b|harass|abuse|religio|politic|caste|password|otp\b|bank"),
 ("complaint", r"scam|fake|copied|stole|stolen|worst|terrible|report(ed)? you|refund|not working|wrong"),
 ("recruitment", r"hiring|recruit|job|vacancy|internship|role\b|opening|resume|\bcv\b|interview"),
 ("collaboration", r"collab|partner|work together|sponsor|promot|paid\b|brand"),
 ("portfolio", r"portfolio|case study|behance|dribbble|review my"),
 ("spam", r"https?://|www\.|check my (page|bio|profile)|dm (me|us) (to|for)|earn|crypto|followers? (for|cheap)|giveaway"),
 ("ux_question", r"(ux|ui|wireframe|prototype|research|persona|design|figma|auto ?layout).*\?"),
 ("general_question", r"\?"),
 ("positive", r"great|nice|love|helpful|useful|thank|awesome|amazing|well explained|👏|🔥|❤|🙌"),
]
ESCALATE = {"sensitive", "complaint", "recruitment", "collaboration", "portfolio"}

# The allowlist: the WHOLE comment must match, so "nice, are you hiring?" never qualifies.
ALLOW = [
 (r"(very |so )?(helpful|useful)( post)?", ["Glad it was useful!", "Happy this helped.", "Good to hear it was useful."]),
 (r"(thanks|thank you)( so much)?( for (this|sharing))?", ["You're welcome!", "Anytime, thanks for reading.", "Glad you liked it."]),
 (r"(great|nice|awesome|amazing|love (this|it))( post| one| content)?", ["Thank you!", "Really appreciate that.", "Thanks for stopping by!"]),
 (r"well explained", ["Thank you, that was the goal.", "Appreciate it!"]),
 (r"which (tool|app) (do you use|is this)", ["I design in Figma.", "Figma for almost all of it."]),
]

def classify(text):
    t = (text or "").lower()
    for cat, pat in RULES:
        if re.search(pat, t): return cat
    return "other"

def auto_reply(comment_id, text):
    t = re.sub(r"[^a-z ]", "", (text or "").lower())
    t = " ".join(t.split())
    if re.search(r"[@\d]|https?:", text or ""): return None
    for pat, replies in ALLOW:
        if re.fullmatch(pat, t):
            return replies[int(hashlib.sha256(comment_id.encode()).hexdigest(), 16) % len(replies)]
    return None

def process(c, rows, live):
    sent = 0
    for r in rows:
        cid = r.get("comment_id")
        if not cid or r.get("comment_parent_id") or r.get("comment_username") == config.USERNAME: continue
        if c.execute("SELECT 1 FROM comments WHERE comment_id=?", (cid,)).fetchone(): continue
        text = r.get("comment_text") or ""
        cat = classify(text); reply = auto_reply(cid, text) if cat not in ESCALATE | {"spam"} else None
        status = "escalated" if cat in ESCALATE else "spam_review" if cat == "spam" else "needs_reply"
        can_send = reply and live and db.get(c, "comments_enabled") == "true" and sent < config.MAX_REPLIES_PER_RUN
        if reply: status = "suggested"
        c.execute("INSERT INTO comments VALUES(?,?,?,?,?,?,?)",
                  (cid, r.get("comment_username"), text, cat, "sending" if can_send else status, reply, db.now().isoformat())); c.commit()
        if can_send:
            try:
                windsor.action("reply_to_comment", {"comment_id": cid, "message": reply}); status = "auto_replied"; sent += 1
            except Exception as e:
                status = "reply_unknown"; db.log(c, "comments", "error", "reply failed; not retrying", error=str(e)[:400])
            c.execute("UPDATE comments SET status=? WHERE comment_id=?", (status, cid)); c.commit()
    return sent

def run(c):
    rows = windsor.read(["comment_id","comment_text","comment_timestamp","comment_username","comment_parent_id"], "last_28dT")
    sent = process(c, rows, config.live())
    db.log(c, "comments", "info", f"{len(rows)} comments read, {sent} auto-replies sent")
