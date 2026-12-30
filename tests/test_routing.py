import json
from datetime import datetime

from civicbridge_agentbench import routing as R

T0 = datetime(2027, 1, 10, 9)


def test_route_split_urgent_location():
    recs = R.intake("There is a pothole on Victoria Road G42 8AA and also the street light is out.", T0)
    assert [r["department"] for r in recs] == ["roads", "street_lighting"]
    assert recs[0]["location"]["postcode"] == "G42 8AA" and recs[0]["expected_by"] == "2027-01-20"
    ur = R.intake("Gali mein gutar ubal raha hai aur pani ki pipe phat gayi hai", T0)
    assert ur[0]["department"] == "sewerage" and ur[0]["urgent"] and ur[0]["expected_by"] == "2027-01-11"
    assert ur[1]["department"] == "water" and ur[0]["language"] == "ur-roman"
    assert R.intake("پانی نہیں آ رہا", T0)[0]["department"] == "water"
    gas = R.intake("I smell gas near the Central Mosque, danger!", T0)[0]
    assert gas["urgent"] and gas["location"]["place"] == "the Central Mosque"
    assert R.location("School ke paas kachra")["place"] == "School"


def test_unclear_and_masking():
    r = R.route("Something is wrong")
    assert r["departments"] == [] and "Which service" in r["ask"]
    rec = R.intake("Call me on 07700 900123 about the bin", T0)[0]
    assert "[phone]" in rec["text"] and rec["department"] == "waste"


def test_duplicates_summary_status_monitor_feedback():
    a = R.intake("Pothole at G42 8AA", T0)
    b = R.intake("Big pothole outside G42 8AA", datetime(2027, 1, 11, 9))
    assert R.duplicates(a + b) == [[a[0]["ref"], b[0]["ref"]]]
    assert "Roads: 2 request(s)" in R.department_summary(a + b, "roads")
    ur = R.intake("Gali mein kachra hai", T0)[0]
    assert "darkhwast" in R.status_message(ur)
    m = R.monitor(a + b, datetime(2027, 2, 1))
    assert m["by_department"] == {"roads": 2} and len(m["overdue"]) == 2
    fb = R.feedback(
        [
            {"text": "bin full", "predicted": "waste", "correct": "waste"},
            {"text": "kachra hai yahan", "predicted": "water", "correct": "waste"},
        ]
    )
    assert fb["by_language"] == {"en": 1.0, "ur-roman": 0.0} and fb["mistakes"][0]["should_be"] == "waste"
    assert R.chart(m).startswith("<svg")


def test_cli(tmp_path, monkeypatch):
    import sys

    from civicbridge_agentbench.cli import main

    f = tmp_path / "r.txt"
    f.write_text("Pothole at G42 8AA\nBin not collected\n")
    monkeypatch.setattr(sys, "argv", ["civicbridge", "route", f"@{f}", "--out", str(tmp_path / "o")])
    assert main() == 0
    assert json.loads((tmp_path / "o" / "requests.json").read_text())[0]["ref"].startswith("SR-")
