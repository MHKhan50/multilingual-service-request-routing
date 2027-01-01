"""Are reports from poorer areas being left behind?

Give the handled requests (CSV: ref, area, department, received, closed — closed empty if still open) and an areas
table (CSV: area, decile, population), where decile 1 is the most deprived (as in SIMD or the English IMD). For each
decile: reports per 1,000 people, share still open, median days to close, and share closed after the promised time.
Low reporting in deprived areas can mean less need, or people who do not report; the table shows the gap, people
decide what it means. Chart in the four colours (blue, yellow, green, red).
"""

from __future__ import annotations

import csv
import statistics
from datetime import datetime
from pathlib import Path
from typing import Dict, List

PROMISE_DAYS = 7


def _d(s: str):
    return datetime.fromisoformat(s.strip()[:16]) if s and s.strip() else None


def table(requests: Path, areas: Path, promise_days: int = PROMISE_DAYS) -> List[Dict]:
    with open(areas, encoding="utf-8") as f:
        info = {r["area"].strip().lower(): (int(r["decile"]), int(float(r.get("population") or 0)))
                for r in csv.DictReader(f)}
    by: Dict[int, Dict] = {}
    pop: Dict[int, int] = {}
    for _, (dec, p) in info.items():
        pop[dec] = pop.get(dec, 0) + p
    unmatched = 0
    with open(requests, encoding="utf-8") as f:
        for r in csv.DictReader(f):
            a = info.get((r.get("area") or "").strip().lower())
            if not a:
                unmatched += 1
                continue
            g = by.setdefault(a[0], {"n": 0, "open": 0, "days": [], "late": 0})
            g["n"] += 1
            rec, clo = _d(r.get("received", "")), _d(r.get("closed", ""))
            if not clo:
                g["open"] += 1
            elif rec:
                days = (clo - rec).total_seconds() / 86400
                g["days"].append(days)
                g["late"] += days > promise_days
    rows = []
    for dec in sorted(set(pop) | set(by)):
        g = by.get(dec, {"n": 0, "open": 0, "days": [], "late": 0})
        closed = len(g["days"])
        rows.append({"decile": dec, "reports": g["n"],
                     "per_1000": round(1000 * g["n"] / pop[dec], 1) if pop.get(dec) else None,
                     "open_share": round(g["open"] / g["n"], 2) if g["n"] else None,
                     "median_days": round(statistics.median(g["days"]), 1) if g["days"] else None,
                     "late_share": round(g["late"] / closed, 2) if closed else None})
    if unmatched:
        rows.append({"decile": "unmatched", "reports": unmatched, "per_1000": None, "open_share": None,
                     "median_days": None, "late_share": None})
    return rows


def gaps(rows: List[Dict]) -> List[str]:
    r = [x for x in rows if isinstance(x["decile"], int) and x["reports"]]
    if len(r) < 2:
        return []
    low = [x for x in r if x["decile"] <= 3]
    high = [x for x in r if x["decile"] >= 8]
    out = []

    def avg(xs, k):
        v = [x[k] for x in xs if x[k] is not None]
        return sum(v) / len(v) if v else None

    for k, label in (("median_days", "median days to close"), ("late_share", "share closed late"),
                     ("per_1000", "reports per 1,000 people")):
        a, b = avg(low, k), avg(high, k)
        if a is not None and b is not None and b and abs(a - b) / b >= 0.25:
            out.append(f"{label}: most deprived deciles {a:.2f} vs least deprived {b:.2f}")
    return out


def markdown(rows: List[Dict]) -> str:
    lines = ["# Reports by area deprivation", "", "Decile 1 is the most deprived.", "",
             "| Decile | Reports | Per 1,000 people | Still open | Median days to close | Closed late |",
             "|---|---|---|---|---|---|"]
    f = lambda v: "" if v is None else v  # noqa: E731
    for r in rows:
        lines.append(f"| {r['decile']} | {r['reports']} | {f(r['per_1000'])} | {f(r['open_share'])} | "
                     f"{f(r['median_days'])} | {f(r['late_share'])} |")
    g = gaps(rows)
    lines += ["", "## Gaps for a person to look at", ""] + ([f"- {x}" for x in g] or ["- no gap of 25% or more"])
    return "\n".join(lines) + "\n"


def chart(rows: List[Dict], w: int = 620, h: int = 300) -> str:
    r = [x for x in rows if isinstance(x["decile"], int)]
    top = max([x["median_days"] or 0 for x in r] + [1])
    bw = (w - 60) / max(len(r), 1)
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" font-family="sans-serif" font-size="11">',
           f'<text x="10" y="16">Median days to close, by deprivation decile (1 = most deprived)</text>']
    for i, x in enumerate(r):
        v = x["median_days"] or 0
        bh = (h - 70) * v / top
        col = "#D62828" if x["decile"] <= 3 else ("#5BAE5B" if x["decile"] >= 8 else "#1F5AA6")
        X = 40 + i * bw
        out.append(f'<rect x="{X:.1f}" y="{h - 40 - bh:.1f}" width="{bw * 0.7:.1f}" height="{bh:.1f}" fill="{col}"/>'
                   f'<text x="{X:.1f}" y="{h - 25}">{x["decile"]}</text>'
                   f'<text x="{X:.1f}" y="{h - 44 - bh:.1f}">{v}</text>')
    out.append(f'<line x1="35" x2="{w - 10}" y1="{h - 40}" y2="{h - 40}" stroke="#F2B705" stroke-width="2"/></svg>')
    return "\n".join(out)
