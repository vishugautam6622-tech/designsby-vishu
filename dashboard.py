"""Local management dashboard. Run: python dashboard.py  ->  http://127.0.0.1:8787"""
import html, json, mimetypes, sys
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse, parse_qs
from dbv import analytics, calendar, comments, config, content, db, publisher, research, validate

PORT = int(sys.argv[1]) if len(sys.argv) > 1 else 8787
NAV = [("", "Overview"), ("calendar", "Content Calendar"), ("post", "Post Generator"), ("carousel", "Carousel Generator"),
       ("reel", "Reel Generator"), ("queue", "Publishing Queue"), ("comments", "Comment Manager"),
       ("analytics", "Analytics"), ("logs", "Automation Logs"), ("settings", "Settings")]
e = lambda x: html.escape("" if x is None else str(x))
CSS = """*{box-sizing:border-box}body{margin:0;font:15px/1.5 system-ui;background:#F6F4EF;color:#141414;display:flex;min-height:100vh}
nav{width:230px;background:#141414;padding:28px 16px;flex-shrink:0}nav b{color:#F6F4EF;display:block;margin:0 12px 24px;font-size:16px}
nav a{display:block;color:#C7C2B7;text-decoration:none;padding:9px 12px;border-radius:8px}nav a.on{background:#4B3FE4;color:#fff}
main{flex:1;padding:36px 44px;max-width:1100px}h1{font-size:26px;margin:0 0 24px}
.card{background:#fff;border:1px solid #E6E2D8;border-radius:14px;padding:18px 20px;margin-bottom:14px}
.grid{display:grid;grid-template-columns:repeat(3,1fr);gap:14px}.big{font-size:28px;font-weight:700}.mut{color:#77736A;font-size:13px}
table{width:100%;border-collapse:collapse;background:#fff;border-radius:14px}td,th{text-align:left;padding:10px;border-bottom:1px solid #E6E2D8;vertical-align:top;font-size:14px}
button{background:#4B3FE4;color:#fff;border:0;border-radius:8px;padding:8px 14px;font:inherit;cursor:pointer}button.q{background:#ECE9E1;color:#141414}
input,textarea,select{width:100%;padding:10px;border:1px solid #D9D4C8;border-radius:8px;font:inherit;margin:6px 0 14px;background:#fff}
form.i{display:inline}.msg{background:#E9E6FF;border-radius:10px;padding:12px 16px;margin-bottom:18px;white-space:pre-wrap}
img,video{height:190px;border-radius:8px;border:1px solid #E6E2D8}.strip{display:flex;gap:8px;overflow-x:auto;margin:12px 0}"""

def btn(action, label, quiet=False, **hidden):
    h = "".join(f'<input type=hidden name="{e(k)}" value="{e(v)}">' for k, v in hidden.items())
    return f'<form class=i method=post action="/do/{action}">{h}<button class="{"q" if quiet else ""}">{e(label)}</button></form>'

def table(head, rows):
    if not rows: return '<div class="card mut">Nothing here yet.</div>'
    return "<table><tr>" + "".join(f"<th>{e(h)}" for h in head) + "</tr>" + "".join("<tr>" + "".join(f"<td>{x}" for x in r) + "</tr>" for r in rows) + "</table>"

def generator(c, kind):
    slots = c.execute("SELECT slot,pillar,topic FROM posts WHERE status IN ('planned','held','ready') ORDER BY slot").fetchall()
    opts = "".join(f'<option value="{e(s[0])}">{e(s[0])} · {e(s[1])} · {e(s[2])}</option>' for s in slots)
    hint = {"image": "One block: line 1 small label, line 2 headline, the rest is the message.",
            "carousel": "5 to 8 slides, separated by a line containing only ---. In each: line 1 small label, line 2 headline, the rest is body text.",
            "reel": "Scenes separated by ---. Line 1 label, line 2 headline, the rest on-screen text. Each scene runs 5s; keep the total between 15 and 45s."}[kind]
    return f"""<div class=card><form method=post action="/do/generate"><input type=hidden name=kind value="{kind}">
    Calendar date<select name=slot>{opts}</select>Content<div class=mut>{hint}</div>
    <textarea name=slides rows=14 required></textarea>Caption<textarea name=caption rows=3 required></textarea>
    Hashtags (up to 5)<input name=hashtags value="#uiux #uxdesign"><button>Render</button></form></div>"""

def post_card(r, buttons):
    media = ""
    for m in json.loads(r["media"] or "[]"):
        u = "/media/" + e(m)
        media += f'<video src="{u}" controls></video>' if m.endswith(".mp4") else f'<img src="{u}">'
    why = f'<div class=mut>Held: {e(r["hold_reason"])}</div>' if r["hold_reason"] else ""
    return f'<div class=card><b>{e(r["slot"])} · {e(r["topic"])}</b> <span class=mut>{e(r["kind"])} · {e(r["status"])}</span>{why}<div class=strip>{media}</div><div class=mut>{e(r["caption"])}</div><p>{buttons}</p></div>'

def page(c, name):
    if name == "":
        n = {r[0]: r[1] for r in c.execute("SELECT status,count(*) FROM posts GROUP BY status")}
        cards = [("Ready to post", n.get("ready", 0)), ("Held for you", n.get("held", 0)), ("Published", n.get("published", 0)),
                 ("Planned, no content yet", n.get("planned", 0)), ("Mode", "LIVE" if config.live() else "Dry run"),
                 ("Automation", "On" if db.get(c, "automation_enabled") == "true" else "Off")]
        return '<div class=grid>' + "".join(f'<div class=card><div class=mut>{e(k)}</div><div class=big>{e(v)}</div></div>' for k, v in cards) + "</div>"
    if name == "calendar":
        rows = c.execute("SELECT * FROM posts WHERE slot>=? ORDER BY slot", (db.now().date().isoformat(),)).fetchall()
        add = f"""<div class=card><form method=post action="/do/idea">New idea<input name=topic required>Pillar
          <select name=pillar>{"".join(f"<option>{e(p)}</option>" for p in calendar.PILLARS)}</select><button>Add idea</button></form></div>"""
        return "<p>" + btn("roll", "Fill next 30 days") + "</p>" + table(["Date", "Pillar", "Topic", "Status"], [[e(r["slot"]), e(r["pillar"]), e(r["topic"]), e(r["status"])] for r in rows]) + "<br>" + add
    if name in ("post", "carousel", "reel"): return generator(c, "image" if name == "post" else name)
    if name == "queue":
        out = ""
        for r in c.execute("SELECT * FROM posts WHERE status NOT IN ('planned') ORDER BY slot").fetchall():
            b = btn("check", "Run pre-publish checks", True, id=r["id"])
            if r["status"] == "held": b += " " + btn("approve", "Approve", id=r["id"])
            if r["status"] == "ready": b += " " + btn("hold", "Hold", True, id=r["id"])
            out += post_card(r, b)
        return out or '<div class="card mut">No rendered posts yet.</div>'
    if name == "comments":
        rows = c.execute("SELECT * FROM comments ORDER BY seen_at DESC").fetchall()
        return "<p>" + btn("comments", "Fetch comments now") + "</p>" + table(["From", "Comment", "Category", "Status", "Reply", ""],
          [[e(r["username"]), e(r["text"]), e(r["category"]), e(r["status"]), e(r["reply"]), btn("handled", "Mark handled", True, id=r["comment_id"])] for r in rows])
    if name == "analytics":
        rows = c.execute("SELECT day,metric,value FROM account_metrics ORDER BY day DESC LIMIT 120").fetchall()
        learn = c.execute("SELECT value FROM settings WHERE key='learning'").fetchone()
        b = btn("pull", "Pull from Windsor") + " " + btn("report", "Daily report", True, days=1) + " " + btn("report", "Weekly report", True, days=7) + " " + btn("report", "Monthly report", True, days=30) + " " + btn("learn", "Run learning loop", True)
        return f'<p>{b}</p><div class=card><b>Learning loop</b><pre>{e(learn[0] if learn else "Has not run yet.")}</pre></div>' + table(["Day", "Metric", "Value"], [[e(x) for x in r] for r in rows])
    if name == "logs":
        return "<p>" + btn("research", "Run research agent now") + "</p>" + table(["Time", "Job", "Level", "Message"], [[e(r["ts"]), e(r["job"]), e(r["level"]), e(r["message"])] for r in c.execute("SELECT * FROM logs ORDER BY id DESC LIMIT 200")])
    if name == "settings":
        chk = lambda k: "selected" if db.get(c, k) == "true" else ""
        sel = lambda k: f'<select name={k}><option value=false>Off</option><option value=true {chk(k)}>On</option></select>'
        return f"""<div class=card><form method=post action="/do/settings">Automatic publishing{sel("automation_enabled")}
        Automatic replies (allowlist only){sel("comments_enabled")}Posting time, IST<input name=post_time type=time value="{e(db.get(c,'post_time'))}">
        <button>Save</button></form></div><div class="card mut">Windsor API key: {"set" if config.api_key() else "not set"} · Media URL: {e(config.media_base_url() or "not set")} · Live mode: {"on" if config.live() else "off"}<br>These three are environment variables, so secrets never touch the database.</div>"""
    return None

def act(c, a, f):
    if a == "roll": return "calendar", f"{calendar.roll(c)} new slots added"
    if a == "idea": return "calendar", "Idea added" if calendar.add_idea(c, f["topic"], f["pillar"]) else "That topic already exists"
    if a == "generate":
        slides = []
        for block in f["slides"].replace("\r", "").split("\n---\n"):
            lines = block.strip().split("\n")
            if len(lines) < 2: raise ValueError("each slide needs a label line and a headline line")
            slides.append({"kicker": lines[0], "title": lines[1], "body": "\n".join(lines[2:]).strip(), "seconds": 5})
        status, _ = content.build(c, f["slot"], {"kind": f["kind"], "slides": slides, "caption": f["caption"], "hashtags": f.get("hashtags", "").split()})
        return "queue", f"Rendered {f['slot']}: {status}"
    if a in ("check", "approve", "hold"):
        r = c.execute("SELECT * FROM posts WHERE id=?", (f["id"],)).fetchone()
        if a == "check":
            p = validate.check(c, r); return "queue", r["slot"] + ": " + ("\n".join(p) if p else "all checks passed")
        old, new, why = ("held", "ready", None) if a == "approve" else ("ready", "held", "held by you")
        n = c.execute("UPDATE posts SET status=?, hold_reason=? WHERE id=? AND status=?", (new, why, r["id"], old)).rowcount; c.commit()
        return "queue", f"{r['slot']} is now {new}" if n else "Status had already changed"
    if a == "comments": comments.run(c); return "comments", "Comments fetched"
    if a == "handled":
        c.execute("UPDATE comments SET status='handled' WHERE comment_id=?", (f["id"],)); c.commit(); return "comments", "Marked handled"
    if a == "pull": analytics.pull(c); return "analytics", "Metrics pulled"
    if a == "report":
        d = int(f["days"]); return "analytics", analytics.report(c, d, {1: "Daily", 7: "Weekly", 30: "Monthly"}[d]).read_text()
    if a == "learn": analytics.learn(c); return "analytics", "Learning loop finished"
    if a == "research": return "logs", f"{research.run(c)} new topic leads"
    if a == "settings":
        for k in ("automation_enabled", "comments_enabled"):
            if f.get(k) in ("true", "false"): db.put(c, k, f[k])
        h, m = f["post_time"].split(":"); assert 0 <= int(h) < 24 and 0 <= int(m) < 60
        db.put(c, "post_time", f["post_time"]); return "settings", "Settings saved"
    raise ValueError("unknown action")

class H(BaseHTTPRequestHandler):
    msg = ""
    def log_message(self, *a): pass
    def ok_host(self): return self.headers.get("Host") in (f"127.0.0.1:{PORT}", f"localhost:{PORT}")
    def send(self, code, body, ctype="text/html; charset=utf-8"):
        self.send_response(code); self.send_header("Content-Type", ctype); self.send_header("Content-Length", str(len(body))); self.end_headers(); self.wfile.write(body)
    def do_GET(self):
        if not self.ok_host(): return self.send(403, b"forbidden")
        path = urlparse(self.path).path
        if path.startswith("/media/"):
            p = (config.MEDIA_DIR / path[7:]).resolve()
            if p.is_file() and p.is_relative_to(config.MEDIA_DIR.resolve()):
                return self.send(200, p.read_bytes(), mimetypes.guess_type(p)[0] or "application/octet-stream")
            return self.send(404, b"not found")
        name = path.strip("/"); c = db.connect(); body = page(c, name)
        if body is None: return self.send(404, b"not found")
        nav = "".join(f'<a class="{"on" if k == name else ""}" href="/{k}">{e(v)}</a>' for k, v in NAV)
        msg = f"<div class=msg>{e(H.msg)}</div>" if H.msg else ""; H.msg = ""
        self.send(200, f"<!doctype html><meta charset=utf-8><title>Designs by Vishu</title><style>{CSS}</style><nav><b>Designs by Vishu</b>{nav}</nav><main><h1>{e(dict(NAV)[name])}</h1>{msg}{body}</main>".encode())
    def do_POST(self):
        origin = self.headers.get("Origin")
        if not self.ok_host() or (origin and urlparse(origin).netloc != self.headers.get("Host")): return self.send(403, b"forbidden")
        f = {k: v[0] for k, v in parse_qs(self.rfile.read(int(self.headers["Content-Length"] or 0)).decode()).items()}
        c = db.connect(); a = self.path.removeprefix("/do/")
        try: dest, H.msg = act(c, a, f)
        except Exception as ex:
            dest, H.msg = "logs", f"That didn't work: {ex}"; db.log(c, "dashboard", "error", f"{a}: {ex}")
        self.send_response(303); self.send_header("Location", "/" + dest); self.end_headers()

if __name__ == "__main__":
    print(f"Dashboard: http://127.0.0.1:{PORT}"); ThreadingHTTPServer(("127.0.0.1", PORT), H).serve_forever()
