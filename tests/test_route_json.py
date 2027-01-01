import json
import sys

from civicbridge_agentbench import cli


def test_route_json_for_ulak(monkeypatch, capsys, tmp_path):
    monkeypatch.setattr(sys, "argv", ["civicbridge", "route", "street light broken near my house", "--json", "--out", str(tmp_path)])
    assert cli.main() == 0
    recs = json.loads(capsys.readouterr().out.strip().splitlines()[-1])
    assert recs[0]["department"] == "street_lighting" and recs[0]["ref"].startswith("SR-")
