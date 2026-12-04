# Research protocol (v0.1.0)

## Research question
How reliably can a decomposed agent workflow route synthetic public-service requests to relevant evidence while identifying missing information and avoiding unsupported eligibility claims?

## Unit of analysis
One synthetic request, its structured facts, the predicted topic, retrieved evidence identifiers, assessment state, and audit output.

## Baselines and planned ablations
- Keyword-only topic router.
- Single-pass retrieval and response baseline.
- Multi-agent pipeline with each specialist agent disabled in turn.
- Retrieval with lexical, BM25, and embedding-based methods when a licensed corpus is available.

## Metrics
- Topic accuracy and macro-F1 on an independently labelled set.
- Evidence Recall@K and MRR.
- Missing-fact detection precision/recall.
- Unsupported-claim rate and abstention coverage-risk.
- Latency and token/call cost for LLM-backed variants.

## Current limitations
The five included cases and four evidence records are synthetic software fixtures. They do not establish real-world accuracy, fairness, service eligibility, or public benefit. The current metrics are only a deterministic smoke test. No human evaluation or empirical study has been performed.

## Human evaluation plan
Before any real-world claims, recruit appropriately qualified reviewers, freeze annotation guidance, collect independent labels, report inter-annotator agreement, adjudicate disagreements, and document source licensing and update dates.

## Safety and governance
Do not enter real names, addresses, health information, immigration status, financial records, or other personal data. Do not automate eligibility decisions. Any future policy corpus must use authoritative sources, preserve provenance and retrieval dates, and be reviewed by domain experts.
