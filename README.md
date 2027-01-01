# Multilingual service request routing, with the CivicBridge navigation prototype

[![CI](https://github.com/MHKhan50/multilingual-service-request-routing/actions/workflows/ci.yml/badge.svg)](https://github.com/MHKhan50/multilingual-service-request-routing/actions/workflows/ci.yml)

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.25135040.svg)](https://doi.org/10.5281/zenodo.25135040)

Version `0.1.0`

A lightweight, reproducible **Agentic AI benchmark** for public-service navigation. CivicBridge decomposes a synthetic citizen request into intake, evidence retrieval, eligibility analysis, and safety/audit stages.

**Main finding (real data):** Shipping an English-trained router costs non-English speakers a lot.

## Real-data study: does a router trained on English requests work for Urdu, Arabic and Hindi speakers?

`massive_study/massive_study.py` uses MASSIVE (FitzGerald et al., 2022; CC BY 4.0; the MTEB copy
`mteb/amazon_massive_intent`): spoken requests to an assistant in 60 intents, with the same utterances localised
into each language (2,974 test requests per language). Routers: a multilingual sentence encoder
(paraphrase-multilingual-MiniLM-L12-v2, on CPU) with logistic regression, trained on English only or on the
language itself, and a character n-gram TF-IDF classifier trained on the language itself.

| Language | Encoder, trained on English | Encoder, trained in the language | TF-IDF, trained in the language |
|---|---|---|---|
| English | 85.3% | 85.3% | 83.9% |
| Urdu | 65.7% | 78.1% | 81.8% |
| Arabic | 54.8% | 70.6% | 78.8% |
| Hindi | 72.5% | 80.5% | 82.3% |
| French | 75.4% | 81.6% | 83.0% |
| German | 62.6% | 76.7% | 82.9% |

![MASSIVE routing](massive_study/results/massive_routing.png)

Findings:

1. **Shipping an English-trained router costs non-English speakers a lot.** Accuracy falls from 85% in English to
   66% in Urdu and 55% in Arabic: about one Arabic request in two goes to the wrong service.
2. **Training in the language closes most of the gap**: +12 points for Urdu, +16 for Arabic, +8 for Hindi.
3. **With in-language data, a plain TF-IDF classifier beats the multilingual encoder** in every non-English language
   (Urdu 82% against 78%, Arabic 79% against 71%). For a public service, collecting a few thousand real
   requests in each language matters more than the choice of model.

Limits: one small encoder; assistant requests rather than public-service requests; MASSIVE utterances are
translations of the same English set. Kaggle CPU notebook: `notebooks/massive_routing_cpu.ipynb`.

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

Clone the repository, open the `multilingual-service-request-routing` folder in VS Code, then run:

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

## Limitations

- **Real-data study:** One small encoder; assistant requests rather than public-service requests; MASSIVE utterances are translations of the same English set.
- **Prototype:** In the prototype, scenarios are synthetic; its results are a smoke benchmark, not evidence about real services.

## Roadmap

Open questions:

Can a structured multi-agent workflow produce more complete, evidence-grounded public-service guidance than a single-pass baseline, while reliably abstaining when required information is missing?

- Replace toy fixtures with carefully licensed, versioned public policy sources.
- Create an expert-reviewed annotation guide and independently labelled test set.
- Add retrieval ablations, calibrated abstention, adversarial missing-information tests, and paired statistical evaluation.
- Conduct a privacy, accessibility, and domain-expert review before any real-world deployment.

## Development

```bash
make install   # dependencies
make test      # unit tests
make lint      # ruff lint and format check
make run       # civicbridge --help
make docker    # build the image and run the CLI
```

Every push runs lint and tests on Python 3.10 and 3.12 (GitHub Actions).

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

## License

MIT. See `LICENSE`.

## Routing real requests to departments

`civicbridge route` sends each request to a department using an editable keyword file; the benchmark and the MASSIVE
study are unchanged.

```bash
civicbridge route "Gali mein gutar ubal raha hai aur pani ki pipe phat gayi hai"
civicbridge route @requests.txt --config my_council.json --out out
civicbridge feedback corrections.csv          # text,predicted,correct: accuracy overall and by language
```

| Part | What it does |
|---|---|
| Departments | keywords in English, Roman Urdu and Urdu in `config/departments.json` (water, sewerage, waste, roads, street lighting, electricity, gas, housing repairs, noise, council tax, parking), with your own response times |
| Urgent first | gas smells, live wires, sewage overflows, flooding, fire and danger words make a request urgent and due within a day |
| Several problems | a message about two problems becomes two requests, one per department |
| Unsure | no match or a near tie brings a clarifying question in the person's language |
| Location | UK postcodes, "near the school", "school ke paas" |
| Records | a reference, expected date, masked phone and email, a summary per department, status message drafts in English, Roman Urdu and Urdu |
| Monitoring | load per department, overdue requests, requests by area, likely duplicates (same place and department within 72 hours), a chart, and accuracy by language from corrections |

## Citizen form and call-centre desk

```bash
python -m civicbridge_agentbench.cli route serve          # http://127.0.0.1:8795 (add --lan for phones on Wi-Fi)
```

- **Citizen form:** write the problem in English, Roman Urdu or Urdu, add a photo (a pothole, rubbish, a leak) and,
  if you like, your location. The page shows the reference number, the department and the expected date. Phone
  numbers, emails and CNIC numbers are masked before anything is stored.
- **Desk:** `/desk?key=…`, with the key printed in the terminal. It shows today's requests for call-centre staff,
  urgent first and by department, with search, photos and possible duplicates.

Requests are kept in `out/requests.jsonl` and photos in `out/photos/`.


## Use it as an MCP server

MCP (Model Context Protocol) is the open standard agents and AI apps use to find and call each other's tools.
`civicbridge-mcp` (or `python -m civicbridge_agentbench.mcp_server`) starts civicbridge-agentbench as an MCP server over stdio, with no extra packages:
its commands become tools that MUAVİN, other agents, or any MCP client can call. Commands that serve, send, publish
or delete are not offered, so a person still takes those steps. A client configuration looks like:

```json
{"mcpServers": {"civicbridge": {"command": "civicbridge-mcp"}}}
```

## Authors

**Muzammal Hussain**

Software engineer, data scientist and AI researcher based in Glasgow, United Kingdom (ORCID: [0009-0001-2570-5686](https://orcid.org/0009-0001-2570-5686)).

## Are deprived areas left behind?

`civicbridge fairness requests.csv --areas areas.csv` compares reports by area deprivation decile (1 = most
deprived, as in SIMD or the English IMD): reports per 1,000 people, share still open, median days to close and
share closed late, with a chart. Gaps of 25% or more are listed for a person to look at; low reporting can mean
less need or people who do not report. `examples/fairness/` holds a synthetic example with a built-in gap.

## JSON for other programs

`civicbridge route "text" --json` prints the routed requests as one JSON line; ULAK and CivicBridge's `ask` use it.
