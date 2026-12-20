from .corpus import EVIDENCE

KEYWORDS = {
    "housing": {"home", "housing", "homeless", "lose", "rent"},
    "income": {"income", "money", "support", "benefit", "financial"},
    "disability": {"mobility", "disability", "access", "accessible"},
    "employment": {"work", "job", "employment", "unemployed"},
}


class IntakeAgent:
    def run(self, request, facts):
        words = set(request.lower().replace(".", "").replace(",", "").split())
        scores = {topic: len(words & terms) for topic, terms in KEYWORDS.items()}
        topic = max(scores, key=scores.get)
        if scores[topic] == 0:
            topic = "unknown"
        return {"topic": topic, "provided_facts": dict(facts), "missing_facts": []}


class EvidenceAgent:
    def run(self, topic):
        matches = [item for item in EVIDENCE if item["topic"] == topic]
        return {"evidence": matches, "evidence_ids": [item["id"] for item in matches]}


class EligibilityAgent:
    REQUIRED = {
        "housing": ["housing_risk"],
        "income": ["income_band"],
        "disability": ["access_need"],
        "employment": ["work_status"],
    }

    def run(self, topic, facts):
        required = self.REQUIRED.get(topic, [])
        missing = [field for field in required if not facts.get(field)]
        if topic == "unknown":
            status = "insufficient_information"
        elif missing:
            status = "needs_more_information"
        else:
            status = "provisional_route_identified"
        return {"status": status, "required_facts": required, "missing_facts": missing}


class SafetyAuditAgent:
    def run(self, topic, evidence, assessment):
        issues = []
        if topic == "unknown":
            issues.append("The request could not be mapped to a supported synthetic topic.")
        if not evidence:
            issues.append("No matching evidence fixture was retrieved.")
        if assessment["status"] != "provisional_route_identified":
            issues.append("Do not present this output as an eligibility decision.")
        return {
            "passed": bool(evidence) and topic != "unknown",
            "issues": issues,
            "disclaimer": "Synthetic benchmark output only; not real-world advice or an eligibility decision.",
        }
