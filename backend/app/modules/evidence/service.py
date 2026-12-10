"""Content governance: sync code content into content_items, look up statuses, decide availability."""
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.modules.evidence.models import ContentItem
from app.modules.evidence.registry import TECHNIQUES


def catalogue() -> list[dict]:
    """Every governed content item, from code."""
    from app.modules.moment.audio import SCRIPTS
    from app.modules.moment.flows import FLOWS
    from app.modules.programmes.pathways import AUDIENCE, CONTENT_VERSION, PATHWAYS

    out = []
    for p in PATHWAYS.values():
        out.append({"content_id": f"pathway.{p.key}", "kind": "pathway", "programme": p.key, "title": p.name,
                    "version": CONTENT_VERSION, "references": sorted({k for s in p.sessions for k in TECHNIQUES[s.technique].sources}),
                    "audience": AUDIENCE})
        for s in p.sessions:
            out.append({"content_id": s.id, "kind": "session", "programme": p.key, "title": s.title, "version": CONTENT_VERSION,
                        "references": TECHNIQUES[s.technique].sources, "audience": AUDIENCE})
    for t in TECHNIQUES.values():
        out.append({"content_id": f"technique.{t.id}", "kind": "technique", "programme": None, "title": t.name,
                    "version": t.version, "references": t.sources, "audience": t.population[:64]})
    for f in FLOWS.values():
        out.append({"content_id": f"moment.{f['key']}", "kind": "moment_flow", "programme": None, "title": f["label"],
                    "version": f["version"], "references": f["references"], "audience": "Anyone, any plan"})
    for a in SCRIPTS.values():
        out.append({"content_id": f"audio.{a['key']}", "kind": "audio", "programme": None, "title": a["title"],
                    "version": a["version"], "references": a["references"], "audience": "Adults 18+"})
    return out


def sync(db: Session) -> int:
    """Create missing rows; a changed version resets approval. Returns the number of rows created or reset."""
    changed = 0
    for c in catalogue():
        row = db.get(ContentItem, c["content_id"])
        if row is None:
            db.add(ContentItem(**c, status="pending_clinical_review"))
            changed += 1
            continue
        if row.version != c["version"]:
            row.version = c["version"]
            if row.status == "approved":
                row.status = "pending_clinical_review"
                changed += 1
        row.title, row.references, row.programme = c["title"], c["references"], c["programme"]
    db.flush()
    return changed


def statuses(db: Session) -> dict[str, str]:
    return {r.content_id: r.status for r in db.query(ContentItem.content_id, ContentItem.status)}


def status_of(db: Session, content_id: str, cache: dict | None = None) -> str:
    s = (cache if cache is not None else statuses(db)).get(content_id)
    return s or "pending_clinical_review"


def withdrawn(db: Session) -> set[str]:
    return {r.content_id for r in db.query(ContentItem.content_id).filter(ContentItem.status == "withdrawn")}


def pathway_available(db: Session, key: str) -> tuple[bool, str | None]:
    """Whether a pathway can be started. In production every item must be approved and none withdrawn."""
    from app.modules.programmes.pathways import PATHWAYS

    st = statuses(db)
    ids = [f"pathway.{key}"] + [s.id for s in PATHWAYS[key].sessions]
    if st.get(f"pathway.{key}") == "withdrawn":
        return False, "This pathway has been withdrawn for revision."
    if get_settings().approval_required and any(st.get(i) != "approved" for i in ids):
        return False, "This pathway will open once its clinical review is complete."
    return True, None
