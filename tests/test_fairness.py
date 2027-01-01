from pathlib import Path

from civicbridge_agentbench import fairness as FA

EX = Path(__file__).resolve().parents[1] / "examples" / "fairness"


def test_deprived_areas_gap_is_found_in_the_synthetic_example():
    rows = FA.table(EX / "requests.csv", EX / "areas.csv")
    assert [r["decile"] for r in rows] == list(range(1, 11))
    assert rows[0]["median_days"] > rows[9]["median_days"]
    g = FA.gaps(rows)
    assert any("median days" in x for x in g)
    svg = FA.chart(rows)
    assert "#D62828" in svg and "#5BAE5B" in svg and "#1F5AA6" in svg
