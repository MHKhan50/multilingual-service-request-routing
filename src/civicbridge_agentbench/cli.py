import argparse
import json
from pathlib import Path

from .benchmark import run_benchmark
from .orchestrator import CivicBridgeOrchestrator
from .scenarios import SCENARIOS


def main():
    parser = argparse.ArgumentParser(prog="civicbridge")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("demo")
    bench = sub.add_parser("benchmark")
    bench.add_argument("--output", default="")
    rt = sub.add_parser("route", help="route requests (one per line in a file, or one given) to departments")
    rt.add_argument("request", help="the request text, @requests.txt with one per line, or serve")
    rt.add_argument("--port", type=int, default=8795)
    rt.add_argument("--lan", action="store_true", help="serve: also reachable from phones on the same Wi-Fi")
    rt.add_argument("--config", help="your own departments JSON (default: the example)")
    rt.add_argument("--out", default="out")
    rt.add_argument("--json", action="store_true", help="print the routed requests as one JSON line (for ULAK)")
    fr = sub.add_parser("fairness", help="are reports from deprived areas handled as well? (requests CSV + areas CSV)")
    fr.add_argument("requests")
    fr.add_argument("--areas", required=True, help="CSV: area, decile (1 = most deprived), population")
    fr.add_argument("--promise-days", type=int, default=7)
    fr.add_argument("--out", default="out")
    fb = sub.add_parser("feedback", help="routing accuracy by language from a CSV: text,predicted,correct")
    fb.add_argument("csv")
    args = parser.parse_args()
    if args.command == "fairness":
        from . import fairness as FA

        rows = FA.table(Path(args.requests), Path(args.areas), args.promise_days)
        out = Path(args.out)
        out.mkdir(parents=True, exist_ok=True)
        (out / "fairness.md").write_text(FA.markdown(rows), encoding="utf-8")
        (out / "fairness.svg").write_text(FA.chart(rows), encoding="utf-8")
        print("\n".join(FA.gaps(rows)) or "no gap of 25% or more", f"\nwritten to {out}/fairness.md")
        return 0
    if args.command in ("route", "feedback"):
        return _routing(args)

    if args.command == "demo":
        case = SCENARIOS[0]
        result = CivicBridgeOrchestrator().run(case["request"], case["facts"])
    else:
        result = run_benchmark()
        if args.output:
            path = Path(args.output)
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, indent=2))


def _routing(args):
    import csv

    from . import routing as R

    if args.command == "feedback":
        with open(args.csv, encoding="utf-8") as fh:
            print(json.dumps(R.feedback(list(csv.DictReader(fh))), indent=2, ensure_ascii=False))
        return 0
    cfg = R.load(args.config) if args.config else R.load()
    if args.request == "serve":
        from . import web

        web.serve(Path(args.out), args.port, args.lan, cfg)
        return 0
    texts = (
        [x for x in Path(args.request[1:]).read_text(encoding="utf-8").splitlines() if x.strip()]
        if args.request.startswith("@")
        else [args.request]
    )
    recs = [r for t in texts for r in R.intake(t, cfg=cfg)]
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    (out / "requests.json").write_text(json.dumps(recs, indent=2, ensure_ascii=False), encoding="utf-8")
    for d in sorted({r["department"] for r in recs}):
        (out / f"{d}.md").write_text(R.department_summary(recs, d), encoding="utf-8")
    stats = R.monitor(recs)
    stats["possible_duplicates"] = R.duplicates(recs)
    (out / "stats.json").write_text(json.dumps(stats, indent=2), encoding="utf-8")
    (out / "by_department.svg").write_text(R.chart(stats), encoding="utf-8")
    if args.json:
        print(json.dumps(recs, ensure_ascii=False, default=str))
        return 0
    for r in recs:
        print(f"{r['ref']} {'URGENT ' if r['urgent'] else ''}{r['department']}: {R.status_message(r)}")
        if r["ask"]:
            print("   ask:", r["ask"])
    return 0


if __name__ == "__main__":
    main()
