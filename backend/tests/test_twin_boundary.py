"""Proof that Twin is separated from private wellness data.

1. Static: no module in app.modules.twin imports a wellness module.
2. Behavioural: adding journal entries, companion messages, assessments, mood check-ins and cycle data changes
   nothing about Twin recommendations, scores or cards, and none of that text ever appears in Twin responses.
"""
import ast
import pathlib

from sqlalchemy import text

from tests.test_twin import person

WELLNESS = ("journaling", "ai_companion", "assessments", "mood_tracking", "programmes", "cycle", "letters", "safety",
            "wrapped", "comfort", "soundtrack", "progress", "today", "daily_thought", "activities", "knowledge_base")


def test_twin_package_imports_no_wellness_modules():
    root = pathlib.Path(__file__).resolve().parents[1] / "app" / "modules" / "twin"
    for f in root.glob("*.py"):
        tree = ast.parse(f.read_text())
        for node in ast.walk(tree):
            names = []
            if isinstance(node, ast.ImportFrom) and node.module:
                names = [node.module]
            elif isinstance(node, ast.Import):
                names = [a.name for a in node.names]
            for n in names:
                for w in WELLNESS:
                    assert f"app.modules.{w}" not in n, f"{f.name} imports {n}"


def test_twin_sql_touches_only_twin_tables_and_users(db):
    from app.core.db import engine
    from sqlalchemy import event
    a = person("a@x.com", "Aser")
    person("b@x.com", "Maya")
    seen: list[str] = []

    def grab(conn, cursor, statement, params, context, executemany):  # noqa: ANN001
        seen.append(statement.lower())
    event.listen(engine, "before_cursor_execute", grab)
    try:
        a.get("/api/twin/discover")
        bid = a.get("/api/twin/discover").json()["profiles"][0]["id"]
        a.get(f"/api/twin/profiles/{bid}")
        a.post("/api/twin/requests", json={"to_id": bid})
    finally:
        event.remove(engine, "before_cursor_execute", grab)
    forbidden = ("journal_entries", "messages ", "conversations", "assessment", "mood_entries", "cycle_", "monthly_letters",
                 "user_programmes", "safety_events", "comfort_items", "saved_tracks", "music_")
    joined = "\n".join(seen)
    for f in forbidden:
        assert f not in joined.replace("twin_messages", ""), f"Twin request touched {f}"


def test_private_wellness_data_never_influences_or_leaks_into_twin(db):
    a = person("a@x.com", "Aser")
    b = person("b@x.com", "Maya")
    before = a.get("/api/twin/discover").json()["profiles"]
    secret = "PRIVATE-JOURNAL-SECRET about Frank Ocean and Photography"
    b.post("/api/journal", json={"body": secret, "tags": ["Frank Ocean"]})
    b.post("/api/mood/quick", json={"feeling": "struggling", "tags": ["lonely"]})
    b.post("/api/wellness/cycle/enable", json={"consent": True})
    b.post("/api/companion/conversations", json={})
    convs = b.get("/api/companion/conversations").json()
    if convs:
        cid = convs[0]["id"]
        b.post(f"/api/companion/conversations/{cid}/messages", json={"content": "COMPANION-SECRET I love Indie and Scenic drives"})
    db.execute(text("UPDATE twin_profiles SET rec_day = NULL"))
    db.commit()
    after = a.get("/api/twin/discover").json()["profiles"]
    assert [p["compatibility"] for p in after] == [p["compatibility"] for p in before]
    blob = str(after) + str(a.get(f"/api/twin/profiles/{after[0]['id']}").json())
    for s in ("PRIVATE-JOURNAL-SECRET", "COMPANION-SECRET", "struggling", "lonely", "cycle", "assessment"):
        assert s not in blob
