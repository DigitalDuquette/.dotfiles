#!/usr/bin/env python3
"""Standing order: re-ping the agent when Duq's private note got no answer.

Duq 2026-11-30: if his private note (or the last auto ping) is still the
newest thing on a ticket after `auto_nudge_working_days` (config.json ->
thresholds), post the standard status ping to the agent again. No limit and
no escalation: Duq doesn't need to be involved.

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
from precedents import working_days_since  # noqa: E402

AUTO = "Auto status ping: Duq's note unanswered."
DAYS = paths.CONFIG["thresholds"].get("auto_nudge_working_days", 3)


def due(t, today):
    """Text to post, or None. shortcut: names come from the Freshservice record's first name."""
    note = t.get("duq_note_unanswered")
    if not note or t["automated"] or t["agent"] == "Unassigned":
        return None
    day = dt.datetime.fromisoformat(note.replace("Z", "+00:00")).astimezone().date()
    if working_days_since(day.isoformat(), today) < DAYS:
        return None
    return f"{t['agent'].split()[0]}, can you give me a status update on this one?"


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--post", action="store_true")
    args = ap.parse_args()
    latest = json.loads((paths.TRIAGE / "latest.json").read_text())
    today = dt.date.today()
    for t in latest["tickets"]:
        text = due(t, today)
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
        mon = dt.date(2026, 11, 30)  # Wed note -> Thu, Fri, Mon = 3 working days
        assert due(base, mon) == "Ernie, can you give me a status update on this one?"
        assert due(base, dt.date(2026, 11, 27)) is None  # 2 working days
        assert due({**base, "agent": "Unassigned"}, mon) is None
        print("selftest ok")
    else:
        main()
