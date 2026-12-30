"""Routing a citizen's request to the right department: keywords in English, Roman Urdu and Urdu from an editable
file, urgent cases first, requests that need several departments split, a clarifying question when unsure, the
location, duplicates joined, a reference and expected time, a summary for the department, status drafts, and
monitoring (load, delay, routing mistakes, accuracy by language).
"""

from __future__ import annotations

import hashlib
import json
import re
from collections import Counter, defaultdict
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Optional

CONFIG = Path(__file__).parent / "config" / "departments.json"
BLUE, YELLOW, GREEN, RED = "#1F5AA6", "#F2B705", "#5BAE5B", "#D62828"


def load(path: Optional[Path] = None) -> dict:
    return json.loads(Path(path or CONFIG).read_text(encoding="utf-8"))


def language(text: str) -> str:
    if re.search(r"[\u0600-\u06ff]", text):
        return "ur"
    if re.search(r"\b(hai|nahi|kya|mein|ka|ki|ke|se|aur|bohat|kar|raha|rahi|ho|gaya|gayi)\b", text, re.I):
        return "ur-roman"
    return "en"


def _hits(text: str, words: List[str]) -> List[str]:
    low = text.lower()
    return [w for w in words if re.search(rf"(?<!\w){re.escape(w.lower())}(?!\w)", low)]


POSTCODE = re.compile(r"\b[A-Z]{1,2}\d[A-Z\d]?\s*\d[A-Z]{2}\b", re.I)
NEAR = re.compile(r"\b(?:near|outside|opposite|at|on|in)\s+((?:the\s+)?[A-Z0-9][\w'-]*(?:\s+[A-Z0-9][\w'-]*){0,4})")
NEAR_UR = re.compile(r"((?:\w+\s+){0,2}\w+)\s+(?:ke paas|ke pass|ke samne|ke qareeb|wali gali)", re.I)


def location(text: str, lat: Optional[float] = None, lon: Optional[float] = None) -> dict:
    out = {}
    m = POSTCODE.search(text)
    if m:
        out["postcode"] = m.group(0).upper().replace("  ", " ")
    n = NEAR.search(text) or NEAR_UR.search(text)
    if n:
        out["place"] = n.group(1).strip()
    if lat is not None and lon is not None:
        out["lat"], out["lon"] = lat, lon
    return out


def route(text: str, cfg: Optional[dict] = None, min_score: int = 1) -> dict:
    cfg = cfg or load()
    scores = {d: _hits(text, v["words"]) for d, v in cfg["departments"].items()}
    scores = {d: h for d, h in scores.items() if len(h) >= min_score}
    urgent = _hits(text, cfg.get("urgent", []))
    ranked = sorted(scores, key=lambda d: -len(scores[d]))
    if not ranked:
        return {
            "departments": [],
            "urgent": bool(urgent),
            "confidence": 0.0,
            "language": language(text),
            "ask": "Which service is this about (water, waste, roads, lights, electricity, housing...)?"
            if language(text) == "en"
            else "Ye kis cheez ke baare mein hai (paani, kachra, sarak, bijli, ghar...)?",
        }
    top = len(scores[ranked[0]])
    second = len(scores[ranked[1]]) if len(ranked) > 1 else 0
    conf = round(top / (top + second + 0.5), 2)
    out = {
        "departments": ranked[:3],
        "matched": {d: scores[d] for d in ranked[:3]},
        "urgent": bool(urgent),
        "urgent_words": urgent,
        "confidence": conf,
        "language": language(text),
    }
    if conf < 0.5 and second:
        out["ask"] = f"Is this mainly about {ranked[0].replace('_', ' ')} or {ranked[1].replace('_', ' ')}?"
    return out


def split(text: str, cfg: Optional[dict] = None) -> List[dict]:
    """A request about several problems becomes one request per department."""
    cfg = cfg or load()
    parts = [
        p.strip()
        for p in re.split(r"(?<=[.!?۔])\s+|\s+(?:and also|also|aur sath hi|plus|aur|and|اور)\s+", text)
        if p.strip()
    ]
    merged: List[str] = []
    for p in parts:  # a piece with no department of its own stays with the piece before it
        if merged and not route(p, cfg)["departments"]:
            merged[-1] += " " + p
        else:
            merged.append(p)
    parts = merged
    out, seen = [], set()
    for p in parts:
        r = route(p, cfg)
        if r["departments"] and r["departments"][0] not in seen:
            seen.add(r["departments"][0])
            out.append({"text": p, **r})
    return out or [{"text": text, **route(text, cfg)}]


def reference(text: str, when: datetime) -> str:
    return f"SR-{when:%y%m%d}-{hashlib.sha1((text + when.isoformat()).encode()).hexdigest()[:5].upper()}"


def intake(text: str, when: Optional[datetime] = None, lat=None, lon=None, cfg: Optional[dict] = None) -> List[dict]:
    """Everything for one message: one record per department, with reference, urgency, location and expected time."""
    cfg = cfg or load()
    when = when or datetime.now()
    loc = location(text, lat, lon)
    recs = []
    for part in split(text, cfg):
        dept = part["departments"][0] if part["departments"] else "unassigned"
        days = cfg["departments"].get(dept, {}).get("days", 10)
        if part["urgent"]:
            days = min(days, 1)
        recs.append(
            {
                "ref": reference(part["text"], when),
                "received": when.isoformat(timespec="minutes"),
                "department": dept,
                "urgent": part["urgent"],
                "confidence": part["confidence"],
                "language": part["language"],
                "text": mask(part["text"]),
                "location": loc,
                "expected_by": (when + timedelta(days=days)).date().isoformat(),
                "ask": part.get("ask", ""),
            }
        )
    return sorted(recs, key=lambda r: not r["urgent"])


def mask(text: str) -> str:
    text = re.sub(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+", "[email]", text)
    text = re.sub(r"\+?\d[\d ()-]{8,}\d", "[phone]", text)
    return re.sub(r"\b\d{5}-\d{7}-\d\b", "[cnic]", text)


def duplicates(records: List[dict], hours: float = 72) -> List[List[str]]:
    """Requests about the same department and place within `hours`: likely the same problem."""
    groups = defaultdict(list)
    for r in records:
        key = (r["department"], (r["location"].get("postcode") or r["location"].get("place") or "").lower())
        if key[1]:
            groups[key].append(r)
    out = []
    for rs in groups.values():
        rs.sort(key=lambda r: r["received"])
        cluster = [rs[0]]
        for r in rs[1:]:
            if datetime.fromisoformat(r["received"]) - datetime.fromisoformat(cluster[0]["received"]) <= timedelta(
                hours=hours
            ):
                cluster.append(r)
        if len(cluster) > 1:
            out.append([c["ref"] for c in cluster])
    return out


def department_summary(records: List[dict], dept: str) -> str:
    rs = [r for r in records if r["department"] == dept]
    rs.sort(key=lambda r: (not r["urgent"], r["received"]))
    lines = [f"# {dept.replace('_', ' ').title()}: {len(rs)} request(s)", ""]
    for r in rs:
        where = r["location"].get("postcode") or r["location"].get("place") or "location not given"
        lines.append(f"- {'URGENT ' if r['urgent'] else ''}{r['ref']} ({where}, by {r['expected_by']}): {r['text']}")
    return "\n".join(lines) + "\n"


STATUS = {
    "en": {
        "received": "We have your request {ref} about {dept}. We aim to deal with it by {by}.",
        "in_progress": "Your request {ref} is being worked on.",
        "done": "Your request {ref} has been completed.",
    },
    "ur-roman": {
        "received": "Aap ki darkhwast {ref} ({dept}) mil gayi hai. Hum {by} tak hal karne ki koshish karenge.",
        "in_progress": "Aap ki darkhwast {ref} par kaam ho raha hai.",
        "done": "Aap ki darkhwast {ref} mukammal ho gayi hai.",
    },
    "ur": {
        "received": "آپ کی درخواست {ref} ({dept}) موصول ہو گئی ہے۔ ہم {by} تک حل کرنے کی کوشش کریں گے۔",
        "in_progress": "آپ کی درخواست {ref} پر کام ہو رہا ہے۔",
        "done": "آپ کی درخواست {ref} مکمل ہو گئی ہے۔",
    },
}


def status_message(record: dict, status: str = "received") -> str:
    lang = record.get("language", "en")
    t = STATUS.get(lang, STATUS["en"])[status]
    return t.format(ref=record["ref"], dept=record["department"].replace("_", " "), by=record["expected_by"])


def monitor(records: List[dict], today: Optional[datetime] = None) -> dict:
    today = today or datetime.now()
    load_ = Counter(r["department"] for r in records)
    late = [r["ref"] for r in records if r.get("status") != "done" and r["expected_by"] < today.date().isoformat()]
    by_area = Counter((r["location"].get("postcode") or "")[:3].strip() or "unknown" for r in records)
    return {
        "by_department": dict(load_),
        "overdue": late,
        "by_area": dict(by_area.most_common(10)),
        "urgent_open": sum(r["urgent"] and r.get("status") != "done" for r in records),
    }


def feedback(rows: List[dict]) -> dict:
    """From (text, predicted, correct) rows: accuracy overall and by language, and the commonest mistakes. A big
    gap between languages means some residents are being sent to the wrong place more often."""
    by_lang = defaultdict(list)
    mistakes = Counter()
    for r in rows:
        ok = r["predicted"] == r["correct"]
        by_lang[language(r["text"])].append(ok)
        if not ok:
            mistakes[(r["predicted"], r["correct"])] += 1
    acc = {k: round(sum(v) / len(v), 3) for k, v in by_lang.items()}
    allv = [x for v in by_lang.values() for x in v]
    return {
        "accuracy": round(sum(allv) / len(allv), 3) if allv else None,
        "by_language": acc,
        "mistakes": [{"sent_to": a, "should_be": b, "times": n} for (a, b), n in mistakes.most_common(10)],
    }


def chart(stats: dict) -> str:
    items = sorted(stats["by_department"].items(), key=lambda kv: -kv[1])
    top = max([n for _, n in items] + [1])
    cols = [BLUE, YELLOW, GREEN, RED]
    bars = "".join(
        f'<text x="10" y="{40 + i * 24 + 13}" font-size="12">{d.replace("_", " ")}</text>'
        f'<rect x="160" y="{40 + i * 24}" width="{400 * n / top:.0f}" height="16" fill="{cols[i % 4]}"/>'
        f'<text x="{165 + 400 * n / top:.0f}" y="{40 + i * 24 + 13}" font-size="12">{n}</text>'
        for i, (d, n) in enumerate(items)
    )
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="640" height="{50 + 24 * len(items)}" '
        f'font-family="sans-serif"><text x="10" y="22" font-size="13">Requests by department</text>{bars}</svg>'
    )
