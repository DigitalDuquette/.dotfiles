#!/usr/bin/env python3
"""Change ticket status, requester, agent and/or group, with an optional private note first.

Writes to Freshservice. Dry run unless --post. For each ticket:
  1. checks it is in the IS workspace and still unresolved
  2. posts the note as a PRIVATE note, with no email notification (use for
     housekeeping, so a bulk cleanup doesn't flood the agent's inbox)
  3. sets the status via PUT /tickets/<id>
If Freshservice rejects the status change (e.g. a field required on resolve),
the error is printed and that ticket is left as-is; the others continue.

Usage:
  set_status.py --status resolved --note "Cleaning up backlog of tickets." 158445 158260 ...
  set_status.py --requester 23000197753 160713
  set_status.py --agent 23000123456 --group 23000071557 160499
  set_status.py ... --post
"""
import argparse
import datetime as dt
import html
import json
import pathlib
import sys
import urllib.error
import urllib.request

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import paths  # noqa: E402
from fs_api import Freshservice  # noqa: E402

CONFIG = paths.CONFIG
STATUS = {"open": 2, "pending": 3, "resolved": 4, "closed": 5}


def send(fs, method, path, payload):
    req = urllib.request.Request(f"{fs.base}/{path}", data=json.dumps(payload).encode(), method=method,
                                 headers={"Authorization": fs.auth, "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return json.load(r), None
    except urllib.error.HTTPError as e:
        return None, f"HTTP {e.code}: {e.read().decode()[:400]}"


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("ticket_ids", nargs="+", type=int)
    ap.add_argument("--status", choices=STATUS)
    ap.add_argument("--requester", type=int, help="new requester user id")
    ap.add_argument("--agent", type=int, help="new assigned agent (responder) id")
    ap.add_argument("--group", type=int, help="new agent group id (see references/freshservice-api.md)")
    ap.add_argument("--note", default="", help="private note to post before the status change (no email)")
    ap.add_argument("--post", action="store_true", help="actually write (default is dry run)")
    args = ap.parse_args()
    if not (args.status or args.requester or args.agent or args.group):
        ap.error("give --status, --requester, --agent and/or --group")
    fs = Freshservice(CONFIG["domain"])
    change = {}
    if args.status:
        change["status"] = STATUS[args.status]
    if args.requester:
        change["requester_id"] = args.requester
    if args.agent:
        change["responder_id"] = args.agent
    if args.group:
        change["group_id"] = args.group

    for tid in args.ticket_ids:
        t = fs.get(f"tickets/{tid}")["ticket"]
        label = f"SR-{tid} [{CONFIG['unresolved_statuses'].get(str(t['status']), t['status'])}] {t['subject'].strip()[:60]}"
        if t.get("workspace_id") != CONFIG["workspace_id"]:
            print(f"SKIP {label}: not in {CONFIG['workspace_name']}")
            continue
        if str(t["status"]) not in CONFIG["unresolved_statuses"]:
            print(f"SKIP {label}: already resolved/closed")
            continue
        if not args.post:
            print(f"DRY  {label} -> {change}" + (f"  (note: {args.note})" if args.note else ""))
            if len(args.ticket_ids) == 1:  # the deck's Post button runs exactly this (serve.py /post)
                (paths.TRIAGE / "pending").mkdir(exist_ok=True)
                (paths.TRIAGE / "pending" / f"{tid}.json").write_text(json.dumps(
                    {"script": "set_status.py", "argv": [a for a in sys.argv[1:] if a != "--post"],
                     "to": "Ticket change: " + ", ".join(filter(None, [
                         args.status and f"status {args.status}",
                         args.agent and f"assign to {fs.agents().get(args.agent, args.agent)}",
                         args.group and f"group {CONFIG['groups'].get(str(args.group), args.group)}",
                         args.requester and f"requester {args.requester}"])),
                     "text": args.note or "(no note)",
                     "date": dt.date.today().isoformat()}))
            continue
        if args.note:
            _, err = send(fs, "POST", f"tickets/{tid}/notes",
                          {"body": f"<div>{html.escape(args.note)}</div>", "private": True})
            if err:
                print(f"FAIL {label}: note not posted, status unchanged. {err}")
                continue
        r, err = send(fs, "PUT", f"tickets/{tid}", change)
        if err:
            print(f"FAIL {label}: note posted, change rejected. {err}")
        else:
            print(f"OK   {label} -> {change} (status {r['ticket']['status']}, requester {r['ticket']['requester_id']}, agent {r['ticket']['responder_id']}, group {r['ticket']['group_id']})")
            (paths.TRIAGE / "pending" / f"{tid}.json").unlink(missing_ok=True)
    if not args.post:
        print("\nDry run. Re-run with --post to write.")


if __name__ == "__main__":
    main()
