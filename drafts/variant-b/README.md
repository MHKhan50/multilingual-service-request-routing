# CivicBridge-AgentBench v0.1.0

A reproducible multi-agent benchmark for evidence-grounded public-service eligibility assessment using entirely synthetic cases.

## Research question
Does a coordinated, safety-gated multi-agent workflow improve evidence completeness, decision consistency, and auditability compared with rule-based and single-agent baselines?

## Scope and safeguards
- Synthetic cases only; no real citizen or applicant data.
- Research benchmark, not legal advice, a government decision system, or a deployable eligibility service.
- The system produces a review recommendation, never an autonomous denial or award.
- Missing or conflicting evidence must trigger human review.
- No protected attributes are used for eligibility decisions.

## Agents
1. **IntakeAgent** validates required fields and evidence references.
2. **EvidenceAgent** checks evidence presence and consistency.
3. **EligibilityAgent** applies transparent synthetic rules.
4. **SafetyAgent** blocks unsupported or unsafe finalisation.
5. **CoordinatorAgent** assembles an auditable result.

## Quick start
```bash
python3.11 -m venv .venv
source .venv/bin/activate
python -m pip install -e ".[dev]"
pytest -q
civicbridge demo
civicbridge evaluate --scenarios 100 --seed 17
```

## Benchmark policies
- `rules_only`: transparent deterministic baseline.
- `single_agent`: one-pass assessment baseline.
- `coordinated_safety_gated`: multi-agent workflow with evidence checks and human-review gates.

## Metrics
- recommendation accuracy against synthetic reference labels
- evidence completeness
- unsafe-finalisation rate
- human-review rate
- decision coverage

Metrics are descriptive benchmark outcomes, not claims about real-world public-service performance.

## Reproducibility
All scenarios are generated locally from a fixed seed. The evaluation reports policy-level means over the same generated scenario set. No external API or model download is required.

## Suggested research extensions
- paired-seed significance analysis and confidence intervals
- adversarial evidence contradictions
- calibration and selective prediction
- subgroup audits using explicitly synthetic, non-decision attributes
- comparison with constrained optimisation and retrieval-augmented agents

## License
MIT. See `LICENSE`.
