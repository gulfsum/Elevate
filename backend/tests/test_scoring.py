import pytest

from app.modules.assessments.instruments import GAD7, INSTRUMENTS, PCL5, PHQ9, RSES
from app.modules.assessments.reflective import SELF_ESTEEM
from app.modules.assessments.scoring import score_instrument, score_reflective


def answers(inst, values):
    return {it.key: v for it, v in zip(inst.items, values)}


@pytest.mark.parametrize("values,total,band", [
    ([0] * 9, 0, "Minimal"), ([1, 1, 1, 1, 0, 0, 0, 0, 0], 4, "Minimal"), ([1] * 5 + [0] * 4, 5, "Mild"),
    ([1] * 9 + [], 9, "Mild"), ([2] * 5 + [0] * 4, 10, "Moderate"), ([2] * 7 + [1, 0], 15, "Moderately severe"),
    ([3] * 6 + [1, 1, 0], 20, "Severe"), ([3] * 9, 27, "Severe"),
])
def test_phq9_totals_and_bands(values, total, band):
    r = score_instrument(PHQ9, answers(PHQ9, values))
    assert r["total"] == total and r["band"] == band and r["max_score"] == 27


def test_phq9_item9_flag_and_professional_recommendation():
    r = score_instrument(PHQ9, answers(PHQ9, [0] * 8 + [1]))
    assert "safety_item_positive" in r["flags"]
    assert r["recommend_professional"] is True
    assert "not a diagnosis" in r["disclaimer"]


def test_gad7_bands():
    assert score_instrument(GAD7, answers(GAD7, [3] * 7))["band"] == "Severe"
    assert score_instrument(GAD7, answers(GAD7, [2, 2, 2, 2, 1, 1, 0]))["band"] == "Moderate"


def test_rses_reverse_scoring():
    # Most positive answers: agree strongly with positive items (3), strongly disagree with negative items (0 raw -> 3)
    best = {it.key: (3 if not it.reverse else 0) for it in RSES.items}
    worst = {it.key: (0 if not it.reverse else 3) for it in RSES.items}
    assert score_instrument(RSES, best)["total"] == 30
    assert score_instrument(RSES, worst)["total"] == 0
    assert score_instrument(RSES, best)["band"] is None  # no clinical cut-offs reported


def test_pcl5_subscales_and_threshold_language():
    r = score_instrument(PCL5, answers(PCL5, [2] * 20))
    assert r["total"] == 40
    assert r["subscales"]["Intrusions (B)"] == 10 and r["subscales"]["Avoidance (C)"] == 4
    assert r["subscales"]["Negative changes in thoughts and mood (D)"] == 14 and r["subscales"]["Arousal and reactivity (E)"] == 12
    assert "PTSD" not in (r["band"] or "")  # never labels "probable PTSD"
    assert r["recommend_professional"] is True


def test_incomplete_is_not_scored():
    a = answers(PHQ9, [1] * 9)
    a["phq9_3"] = None
    r = score_instrument(PHQ9, a)
    assert r["total"] is None and r["complete"] is False and r["missing_items"] == ["phq9_3"]


def test_invalid_answer_rejected():
    with pytest.raises(ValueError):
        score_instrument(PHQ9, answers(PHQ9, [4] * 9))


def test_instrument_item_counts_match_published():
    assert {k: len(v.items) for k, v in INSTRUMENTS.items()} == {"phq9": 9, "gad7": 7, "pcl5": 20, "rses": 10, "who5": 5}
    assert "dass21" not in INSTRUMENTS and "ace" not in INSTRUMENTS


def test_reflective_produces_themes_not_scores():
    a = {it.key: (4 if it.theme == "self_criticism" else 0) for it in SELF_ESTEEM.items}
    a["se_9"] = 4
    r = score_reflective(SELF_ESTEEM, a)
    assert r["validated"] is False and "total" not in r
    assert [p["theme"] for p in r["patterns_to_explore"]] == ["self_criticism"]
    assert [s["theme"] for s in r["strengths"]] == ["self_recognition"]
