# CivicBridge: Public-Service Navigation AgentBench

Version `0.1.0`

A lightweight, reproducible **Agentic AI benchmark** for public-service navigation. CivicBridge decomposes a synthetic citizen request into intake, evidence retrieval, eligibility analysis, and safety/audit stages.

## Research question

Can a structured multi-agent workflow produce more complete, evidence-grounded public-service guidance than a single-pass baseline, while reliably abstaining when required information is missing?

## Scope and safety

- Uses only synthetic scenarios and fictional service rules.
- Not legal advice, benefits advice, a government service, or an eligibility decision system.
- Does not connect to government systems or process real personal data.
- Eligibility outputs are provisional benchmark labels, not real-world determinations.
- The included evidence snippets are illustrative fixtures, not authoritative policy sources.

## Architecture

1. **Intake agent** extracts needs and required facts from a scenario.
2. **Evidence agent** retrieves matching evidence records from the local fixture corpus.
3. **Eligibility agent** applies transparent, rule-based synthetic criteria and identifies missing facts.
4. **Safety/audit agent** checks evidence coverage, uncertainty, and unsafe overclaiming.
5. **Orchestrator** combines outputs into a traceable plan.

## Quick start (macOS / VS Code)

Clone the repository, open the `public-service-navigation-agentbench` folder in VS Code, then run:

```bash
python3 --version
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -e ".[dev]"
pytest -q
civicbridge demo
civicbridge benchmark --output reports/baseline.json
```

If your machine uses Homebrew Python 3.11, you can substitute `/opt/homebrew/bin/python3.11` for `python3`.

## Reproducibility

The benchmark is deterministic. `benchmark` evaluates the multi-agent workflow against a simple keyword baseline over the included synthetic cases. Results are descriptive of this toy fixture set only; do not generalise them to real populations or public services.

## Project structure

```text
src/civicbridge_agentbench/
  agents.py       # four specialist agents
  corpus.py       # synthetic evidence fixtures
  scenarios.py    # synthetic evaluation cases
  orchestrator.py # multi-agent workflow
  benchmark.py    # baseline comparison
  cli.py          # command-line interface
tests/
docs/
reports/
```

## Next research milestones

- Replace toy fixtures with carefully licensed, versioned public policy sources.
- Create an expert-reviewed annotation guide and independently labelled test set.
- Add retrieval ablations, calibrated abstention, adversarial missing-information tests, and paired statistical evaluation.
- Conduct a privacy, accessibility, and domain-expert review before any real-world deployment.

## Status

Version 0.1.0, research prototype. 4 tests pass. Scenarios are synthetic; results are a smoke benchmark, not evidence about real services.

## License

MIT. See `LICENSE`.
