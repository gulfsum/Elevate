"""Simple, transparent pattern counts for My Inner Map. Rules only, no AI, no diagnosis.

Shown only when there is enough of the person's own data: at least MIN_ENTRIES entries, and a value must appear in at
least MIN_REPEATS of them. Every result is phrased as something the person might notice, never as a conclusion.
"""
from collections import Counter

MIN_ENTRIES = 5
MIN_REPEATS = 2


def patterns(entries: list[dict]) -> dict:
    n = len(entries)
    if n < MIN_ENTRIES:
        return {"ready": False, "entries": n, "needed": MIN_ENTRIES - n, "suggestions": []}
    emo = Counter(e for x in entries for e in set(x.get("emotions") or []))
    out = []
    for e, c in emo.most_common(2):
        if c < MIN_REPEATS:
            break
        with_e = [x for x in entries if e in (x.get("emotions") or [])]
        ctx = Counter(t for x in with_e for t in set(x.get("situation_tags") or []))
        top = [t for t, k in ctx.most_common(1) if k >= MIN_REPEATS]
        text = f"'{e}' came up in {c} of your {n} entries"
        text += f", most often around '{top[0]}'." if top else "."
        out.append({"kind": "suggestion", "text": text, "basis": {"emotion": e, "count": c, "of": n, "context": top[:1]}})
    helped = Counter(t for x in entries for t in set(x.get("helped_tags") or []))
    for t, c in helped.most_common(1):
        if c >= MIN_REPEATS:
            out.append({"kind": "suggestion", "text": f"'{t}' helped in {c} entries. It might be worth keeping close.",
                        "basis": {"helped": t, "count": c, "of": n}})
    return {"ready": True, "entries": n, "needed": 0, "suggestions": out,
            "note": "These are simple counts of what you wrote, offered as things you might notice. They are not a "
                    "diagnosis, and you're the expert on your own life."}
