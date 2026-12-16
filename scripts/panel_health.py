"""Read-only audit of canonical swarm documents; never asserts service liveness."""
import argparse
from datetime import date, datetime, time, timedelta, timezone
import json
from pathlib import Path
import re
from zoneinfo import ZoneInfo

SEATS = ("Phil (Muse)", "Hermes", "Chief (ChatGPT)")
PT = ZoneInfo("America/Los_Angeles")


def freshness(value, now):
    """Date-only reports have a range of possible ages. Never invent a heartbeat."""
    try:
        if re.fullmatch(r"\d{4}-\d{2}-\d{2}", value):
            day = date.fromisoformat(value)
            start = datetime.combine(day, time.min, PT).astimezone(timezone.utc)
            end = datetime.combine(day + timedelta(days=1), time.min, PT).astimezone(timezone.utc)
        else:
            start = end = datetime.fromisoformat(value.replace("Z", "+00:00"))
            if start.tzinfo is None:
                return "UNKNOWN"
        if start > now:
            return "UNKNOWN"
        if now - end > timedelta(hours=72):
            return "STALE"
        if now - start > timedelta(hours=72):
            return "AGE_UNCERTAIN"
        return "RECENT_REPORT"
    except (ValueError, OverflowError):
        return "UNKNOWN"


def audit(root, now):
    root = Path(root)
    panel = root / "swarm/PANEL_STATE.md"
    state = panel.read_text(encoding="utf-8")
    section = state.partition("## Agent status")[2].split("\n## ", 1)[0]
    rows = {}
    for line in section.splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if line.startswith("|") and len(cells) == 4 and cells[0] in SEATS:
            rows.setdefault(cells[0], []).append(cells)
    agents = []
    for seat in SEATS:
        matches = rows.get(seat, [])
        value = matches[0][2] if len(matches) == 1 else ""
        agents.append({"seat": seat, "last_report": value or None,
                       "report_freshness": freshness(value, now),
                       "live_runtime": "UNVERIFIED"})
    handoffs = []
    seen = set()
    # Only explicit task IDs and exact result paths; do not guess legacy paths.
    for task in sorted((root / "swarm/tasks").glob("*.md")):
        spec = task.read_text(encoding="utf-8")
        ids = re.findall(r"(?im)^Task ID `([a-z0-9][a-z0-9-]{0,99})`[. ]", spec)
        if len(ids) != 1:
            continue
        ident = ids[0]
        if ident in seen:
            raise ValueError("duplicate explicit task ID")
        seen.add(ident)
        rel = f"swarm/results/{ident}/RESULT.md"
        if not re.search(r"(?:^|[\s`(])" + re.escape(rel) + r"(?=$|[\s`),;]|\.(?:\s|$))", spec):
            status = "EXACT_RESULT_PATH_UNSPECIFIED"
        else:
            result = root / rel
            if not result.exists():
                status = "RESULT_MISSING"
            elif not result.is_file() or not result.resolve().is_relative_to(root.resolve()):
                status = "INVALID_RESULT_PATH"
            elif not re.search(r"(?<![a-zA-Z0-9-])" + re.escape(ident) + r"(?![a-zA-Z0-9-])",
                               result.read_text(encoding="utf-8")):
                status = "RESULT_ID_MISMATCH"
            else:
                status = "RESULT_PRESENT_REVIEW_REQUIRED"
        handoffs.append({"task_id": ident, "task": str(task.relative_to(root)),
                         "expected_result": rel, "status": status,
                         "downstream_acknowledgment": "UNVERIFIED"})
    return {"observed_at": now.isoformat(), "scope": "repository reporting only",
            "agents": agents, "handoffs": handoffs,
            "end_to_end": "UNVERIFIED", "paid_provider_calls": 0, "outbound_actions": 0}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--as-of", help="ISO timestamp with UTC offset; default now")
    args = parser.parse_args()
    try:
        now = datetime.fromisoformat(args.as_of.replace("Z", "+00:00")) if args.as_of else datetime.now(timezone.utc)
        if now.tzinfo is None:
            raise ValueError("timestamp must include timezone")
        print(json.dumps(audit(args.root, now), indent=2))
    except (OSError, ValueError) as error:
        parser.exit(2, f"Panel audit unavailable: {type(error).__name__}\n")


if __name__ == "__main__":
    main()
