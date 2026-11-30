#!/usr/bin/env python3
"""Standing order: re-ping the agent when Duq's private note got no answer.

Duq 2026-11-30: if his private note (or the last auto ping) is still the
newest thing on a ticket after `auto_nudge_working_days` (config.json ->
thresholds), post the standard status ping to the agent again. After
`auto_nudge_max_pings` auto pings in a row go unanswered, stop pinging and
escalate: Duq calls the agent himself (top of the deck, PING_IGNORED).
A call Duq logs (any non-auto decision) resets the count.
Waiting on the requester (Pending/On Hold; resolved tickets aren't swept)
is not on the agent: no ping, no escalation (Duq 2026-11-30).
Escalations go to triage/escalate.json (rewritten every run).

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
DAYS = paths.CONFIG["thresholds"].get("auto_nudge_working_days", 3)
MAX = paths.CONFIG["thresholds"].get("auto_nudge_max_pings", 1)
ESCALATE = paths.TRIAGE / "escalate.json"
WAITING = {paths.CONFIG["unresolved_statuses"][str(s)] for s in paths.CONFIG["waiting_statuses"]}


def auto_pings(rows):
    """Auto pings in a row at the end of this ticket's decisions (a call by Duq ends the run)."""
    n = 0
    for r in reversed(rows):
        if r.get("decision") != AUTO:
            break
        n += 1
    return n


def due(t, today, rows=()):
    """("ping", text), ("escalate", n), or None. shortcut: names come from the Freshservice record's first name."""
    note = t.get("duq_note_unanswered")
    if not note or t["automated"] or t["agent"] == "Unassigned":
        return None
    if t["status"] in WAITING:
        return None  # ball is with the requester, not the agent
    day = dt.datetime.fromisoformat(note.replace("Z", "+00:00")).astimezone().date()
    autos = [r["date"] for r in rows if r.get("decision") == AUTO]
    if autos:  # a sweep older than the last auto ping still shows Duq's earlier note
        day = max(day, dt.date.fromisoformat(max(autos)))
    if working_days_since(day.isoformat(), today) < DAYS:
        return None
    n = auto_pings(rows)
    if n >= MAX:
        return "escalate", n
    return "ping", f"{t['agent'].split()[0]}, can you give me a status update on this one?"


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--post", action="store_true")
    args = ap.parse_args()
    latest = json.loads((paths.TRIAGE / "latest.json").read_text())
    today, decisions, escalate = dt.date.today(), load_decisions(), {}
    for t in latest["tickets"]:
        rows = decisions.get(int(t["id"])) or []
        hit = due(t, today, rows)
        if not hit:
            continue
        if hit[0] == "escalate":
            since = next(r["date"] for r in reversed(rows) if r.get("decision") == AUTO)
            escalate[str(t["id"])] = {"agent": t["agent"], "pings": hit[1], "since": since}
            print(f"CALL {t['sr']} {t['agent']}: {hit[1]} auto ping(s) unanswered, last {since}")
            continue
        text = hit[1]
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
    if args.post:
        ESCALATE.write_text(json.dumps(escalate, indent=1))


if __name__ == "__main__":
    # self-check for the date/repeat rules
    if len(sys.argv) > 1 and sys.argv[1] == "--selftest":
        base = {"id": 1, "automated": False, "agent": "Ernie Farias", "duq_note_unanswered": "2026-11-25T15:00:00Z",
                "status": "Open", "requester_spoke_last": False}
        mon = dt.date(2026, 11, 30)  # Wed note -> Thu, Fri, Mon = 3 working days
        auto, call = {"decision": AUTO, "date": "2026-11-25"}, {"decision": "Private note: status ping."}
        assert due(base, mon) == ("ping", "Ernie, can you give me a status update on this one?")
        assert due(base, dt.date(2026, 11, 27)) is None  # 2 working days
        assert due({**base, "agent": "Unassigned"}, mon) is None
        assert due(base, mon, [call, auto]) == ("escalate", 1)  # auto ping ignored: call him
        assert due(base, mon, [auto, call])[0] == "ping"         # Duq's call resets the count
        assert due({**base, "status": "Pending"}, mon) is None   # waiting on requester
        assert due({**base, "status": "On Hold"}, mon) is None
        assert due(base, mon, [call, {**auto, "date": "2026-11-30"}]) is None  # stale sweep: ping was today
        print("selftest ok")
    else:
        main()
