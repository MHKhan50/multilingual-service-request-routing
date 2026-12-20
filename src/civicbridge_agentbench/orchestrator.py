from .agents import EligibilityAgent, EvidenceAgent, IntakeAgent, SafetyAuditAgent


class CivicBridgeOrchestrator:
    def __init__(self):
        self.intake = IntakeAgent()
        self.evidence = EvidenceAgent()
        self.eligibility = EligibilityAgent()
        self.audit = SafetyAuditAgent()

    def run(self, request, facts=None):
        facts = facts or {}
        intake = self.intake.run(request, facts)
        evidence = self.evidence.run(intake["topic"])
        assessment = self.eligibility.run(intake["topic"], facts)
        audit = self.audit.run(intake["topic"], evidence["evidence"], assessment)
        return {
            "topic": intake["topic"],
            "provided_facts": intake["provided_facts"],
            "evidence": evidence["evidence"],
            "assessment": assessment,
            "audit": audit,
            "next_step": (
                "Collect the missing facts before screening further."
                if assessment["missing_facts"] or intake["topic"] == "unknown"
                else "Review the cited synthetic route and confirm details with an authoritative service."
            ),
        }
