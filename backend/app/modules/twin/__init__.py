"""EUNOIA Twin — optional, adults-only, same-city, interest-based social discovery.

SERVICE BOUNDARY (enforced by tests/test_twin_boundary.py):
This package may only read its own tables (twin_*) plus the minimal account fields it needs
(user id, created_at). It must never import or query wellness modules: journaling, ai_companion,
assessments, mood_tracking, programmes, cycle, letters, safety records, wrapped, comfort, soundtrack data.
Interests are typed in (or explicitly copied) by the person into their Twin profile; nothing is pulled in
automatically from anywhere else.
"""
