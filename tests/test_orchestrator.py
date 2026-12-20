from civicbridge_agentbench.orchestrator import CivicBridgeOrchestrator


def test_housing_case_returns_traceable_evidence():
    result = CivicBridgeOrchestrator().run(
        "I may lose my home soon and need advice.",
        {"housing_risk": "at_risk"},
    )
    assert result["topic"] == "housing"
    assert result["evidence"][0]["id"] == "SYN-001"
    assert result["audit"]["passed"] is True


def test_missing_income_fact_is_flagged():
    result = CivicBridgeOrchestrator().run(
        "I need help understanding income support.",
        {},
    )
    assert result["assessment"]["status"] == "needs_more_information"
    assert "income_band" in result["assessment"]["missing_facts"]
    assert result["audit"]["passed"] is True
    assert any("eligibility decision" in issue for issue in result["audit"]["issues"])


def test_unknown_request_abstains():
    result = CivicBridgeOrchestrator().run("Please help me with something unusual.", {})
    assert result["topic"] == "unknown"
    assert result["audit"]["passed"] is False
