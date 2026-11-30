#!/usr/bin/env python3
"""Standing order: re-ping the agent when Duq's private note got no answer.

Duq 2026-11-30: if his private note is still the newest thing on a ticket
after `auto_nudge_working_days` (config.json -> thresholds), post the standard
status ping to the agent without asking him. One auto ping per Duq note: if
the auto ping also gets nothing, precedents.py surfaces it as FOLLOW-UP.

Reads latest.json (run sweep.py first). Posts via post_note.py, logs via
log_decision.py (so the deck shows it as Decided). Dry run unless --post.
Prints one line per ticket; nothing when there's nothing to do.

Usage: nudge.py [--post]
"""
import argparse
import datetime as dt
import json
import pathlib
import subprocess
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import paths  # noqa: E402
from precedents import load_decisions, working_days_since  # noqa: E402

AUTO = "Auto status ping: Duq's note unanswered."
DAYS = paths.CONFIG["thresholds"].get("auto_nudge_working_days", 2)


def due(t, decisions, today):
    """Text to post, or None. shortcut: names come from the Freshservice record's first name."""
    note = t.get("duq_note_unanswered")
    if not note or t["automated"] or t["agent"] == "Unassigned":
        return None
    day = dt.datetime.fromisoformat(note.replace("Z", "+00:00")).astimezone().date()
    if working_days_since(day.isoformat(), today) < DAYS:
        return None
    rows = decisions.get(int(t["id"])) or []
    if rows and rows[-1]["decision"] == AUTO and rows[-1]["date"] >= day.isoformat():
        return None  # already auto-pinged this note: Duq's turn
    return f"{t['agent'].split()[0]}, can you give me a status update on this one?"


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--post", action="store_true")
    args = ap.parse_args()
    latest = json.loads((paths.TRIAGE / "latest.json").read_text())
    decisions, today = load_decisions(), dt.date.today()
    for t in latest["tickets"]:
        text = due(t, decisions, today)
        if not text:
            continue
        label = f"{t['sr']} {t['agent']}: {text}"
        if not args.post:
            print(f"DRY  {label}")
            continue
        r = subprocess.run([sys.executable, str(HERE / "post_note.py"), str(t["id"]), text, "--post"],
                           capture_output=True, text=True)
        posted = next((ln for ln in r.stdout.splitlines() if ln.startswith("Posted")), "")
        if r.returncode or not posted:
            print(f"FAIL {label} {r.stderr.strip()[-200:]}")
            continue
        subprocess.run([sys.executable, str(HERE / "log_decision.py"), "--ticket", str(t["id"]),
                        "--agent", t["agent"], "--flags", ",".join(t["flags"]),
                        "--facts", f"Duq's private note {t['duq_note_unanswered'][:10]} unanswered.",
                        "--reason", "Standing order (2026-11-30), not escalated.",
                        "--decision", AUTO, "--action", posted, "--why", "Duq's standing order.",
                        "--decided", "auto status ping"], check=True, stdout=subprocess.DEVNULL)
        print(f"OK   {label}")


if __name__ == "__main__":
    # self-check for the date/repeat rules
    if len(sys.argv) > 1 and sys.argv[1] == "--selftest":
        base = {"id": 1, "automated": False, "agent": "Ernie Farias", "duq_note_unanswered": "2026-11-25T15:00:00Z"}
        mon = dt.date(2026, 11, 30)
        assert due(base, {}, mon) == "Ernie, can you give me a status update on this one?"
        assert due(base, {}, dt.date(2026, 11, 26)) is None  # 1 working day
        assert due(base, {1: [{"decision": AUTO, "date": "2026-11-27"}]}, mon) is None
        assert due(base, {1: [{"decision": "other", "date": "2026-11-27"}]}, mon)
        assert due({**base, "agent": "Unassigned"}, {}, mon) is None
        print("selftest ok")
    else:
        main()
