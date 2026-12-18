"""Run: python -m pytest -q   (no network, never touches Instagram)"""
import json, os, sys, shutil
from datetime import date, datetime
from pathlib import Path
import pytest
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from dbv import analytics, calendar, comments, config, content, db, publisher, validate, windsor

@pytest.fixture
def c(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "DB_PATH", tmp_path / "t.db")
    monkeypatch.setattr(config, "MEDIA_DIR", tmp_path / "media")
    monkeypatch.setenv("MEDIA_BASE_URL", "https://example.test/media")
    def blocked(*a, **k): raise AssertionError("test tried to reach Windsor")
    monkeypatch.setattr(windsor, "call", blocked)
    con = db.connect(); calendar.roll(con, date(2026,12,21), 30); return con

def spec(name): return json.load(open(config.ROOT / "content" / f"{name}.json"))
def at(d, h=19, m=5): return datetime(2026,12,d,h,m,tzinfo=config.TZ)

def test_calendar_30_days_idempotent(c):
    assert c.execute("select count(*) from posts").fetchone()[0] == 30
    assert calendar.roll(c, date(2026,12,21), 30) == 0
def test_weekday_pillars(c):
    assert c.execute("select pillar from posts where slot='2026-12-26'").fetchone()[0] == "Reel"
def test_duplicate_topic(c):
    assert calendar.add_idea(c, "The squint test", "Reel")
    assert not calendar.add_idea(c, "Squint  TEST!", "Reel")
@pytest.mark.parametrize("name,n", [("2026-12-21",7),("2026-12-22",1),("2026-12-26",2)])
def test_render_and_validate(c, name, n):
    status, files = content.build(c, name, spec(name))
    assert status == "ready" and len(files) == n
    assert validate.check(c, c.execute("select * from posts where slot=?", (name,)).fetchone()) == []
def test_duplicate_content(c):
    content.build(c, "2026-12-22", spec("2026-12-22"))
    with pytest.raises(ValueError, match="duplicate"): content.build(c, "2026-12-29", spec("2026-12-22"))
def test_case_study_held(c):
    assert content.build(c, "2026-12-25", spec("2026-12-25"))[0] == "held"
@pytest.mark.parametrize("text", ["This raised conversion 40%", "#ad new tool", "Research shows users loved it"])
def test_risky_claims_held(text):
    assert validate.needs_approval(text, "UX mistakes")
def test_too_many_hashtags(c):
    s = spec("2026-12-22"); s["hashtags"] = ["#a","#b","#c","#d","#e","#f"]; content.build(c, "2026-12-22", s)
    assert "more than 5 hashtags" in validate.check(c, c.execute("select * from posts where slot='2026-12-22'").fetchone())

@pytest.fixture
def ready(c):
    content.build(c, "2026-12-22", spec("2026-12-22")); return c
def test_not_due_before_7pm(ready): assert publisher.run(ready, at(22,18,59), live=False) == "nothing_due"
def test_not_due_next_morning(ready): assert publisher.run(ready, at(23,9), live=False) == "nothing_due"
def test_dry_run_sends_nothing(ready): assert publisher.run(ready, at(22), live=False) == "dry_run"
def test_switch_off_blocks_live(ready): assert publisher.run(ready, at(22), live=True) == "disabled"
def live_ready(c, monkeypatch, act):
    db.put(c, "automation_enabled", "true")
    monkeypatch.setattr(publisher, "reachable", lambda u: True)
    monkeypatch.setattr(windsor, "read", lambda *a, **k: [])
    monkeypatch.setattr(windsor, "action", act)
def test_live_calls_once(ready, monkeypatch):
    calls = []; live_ready(ready, monkeypatch, lambda n, p: calls.append(n))
    assert publisher.run(ready, at(22), live=True) == "published"
    assert publisher.run(ready, at(22,19,20), live=True) == "nothing_due"
    assert calls == ["create_image_post"]
def test_unknown_outcome_never_retried(ready, monkeypatch):
    calls = []
    def boom(n, p): calls.append(n); raise TimeoutError("connection dropped")
    live_ready(ready, monkeypatch, boom)
    assert publisher.run(ready, at(22), live=True) == "needs_check"
    assert publisher.run(ready, at(22,19,20), live=True) == "needs_check"
    assert len(calls) == 1
def test_unreachable_media_retry_limit(ready, monkeypatch):
    live_ready(ready, monkeypatch, lambda n,p: pytest.fail("published"))
    monkeypatch.setattr(publisher, "reachable", lambda u: False)
    for _ in range(3): assert publisher.run(ready, at(22), live=True) == "media_unreachable"
    assert ready.execute("select status from posts where slot='2026-12-22'").fetchone()[0] == "failed"

@pytest.mark.parametrize("text,cat", [("Are you hiring interns?","recruitment"),("Want to collab?","collaboration"),
  ("this is copied","complaint"),("Can you review my portfolio","portfolio"),("check my page","spam"),
  ("how do I start UX research?","ux_question"),("so helpful","positive"),("where are you from?","general_question")])
def test_classify(text, cat): assert comments.classify(text) == cat
@pytest.mark.parametrize("text", ["Thank you!", "So helpful 🔥", "nice post"])
def test_allowlisted(text): assert comments.auto_reply("1", text)
@pytest.mark.parametrize("text", ["nice, are you hiring?", "thanks but this is wrong", "great, DM me to earn", "@bob nice", "how do I learn figma?"])
def test_not_allowlisted(text): assert comments.auto_reply("1", text) is None
def test_replies_once(c, monkeypatch):
    calls = []; monkeypatch.setattr(windsor, "action", lambda n,p: calls.append(p))
    db.put(c, "comments_enabled", "true"); rows = [{"comment_id":"9","comment_text":"Thank you","comment_username":"a"}]
    comments.process(c, rows, True); comments.process(c, rows, True); assert len(calls) == 1
def test_replies_off_by_default(c, monkeypatch):
    monkeypatch.setattr(windsor, "action", lambda n,p: pytest.fail("replied"))
    comments.process(c, [{"comment_id":"9","comment_text":"Thank you","comment_username":"a"}], True)

def test_report_never_invents(c): assert "not available" in analytics.report(c, 7, "Weekly").read_text()
def test_learning_waits_for_data(c): assert "No conclusions" in analytics.learn(c)

def test_video_url_uses_video_host(monkeypatch):
    monkeypatch.setenv("GITHUB_SHA", "abc")
    base = "https://raw.githubusercontent.com/me/repo/main/media"
    assert publisher.media_url(base, "d/reel.mp4") == "https://cdn.jsdelivr.net/gh/me/repo@abc/media/d/reel.mp4"
    assert publisher.media_url(base, "d/cover.jpg") == base + "/d/cover.jpg"

@pytest.mark.parametrize("value", ["abc123", " abc123 ", "https://connectors.windsor.ai/all?api_key=abc123&fields=date"])
def test_key_from_secret(monkeypatch, value):
    monkeypatch.setenv("WINDSOR_API_KEY", value)
    assert config.api_key() == "abc123"

def test_owner_can_force_a_slot_now(ready, monkeypatch):
    calls = []; live_ready(ready, monkeypatch, lambda n, p: calls.append(n))
    monkeypatch.setenv("DBV_PUBLISH_SLOT", "2026-12-22")
    assert publisher.run(ready, at(18, 10, 0), live=True) == "published"
    assert calls == ["create_image_post"]
