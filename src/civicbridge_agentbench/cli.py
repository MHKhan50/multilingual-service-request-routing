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
    args = parser.parse_args()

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


if __name__ == "__main__":
    main()
