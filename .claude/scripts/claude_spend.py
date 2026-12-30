#!/usr/bin/env python3
"""Turn a pasted claude.ai Usage page into the weekly overage image and sheet update.

Input: the text Jared copies (Cmd+A, Cmd+C) from claude.ai/admin-settings/usage
after sorting "Spend limits by user" by MTD spend, highest first.
Output:
  - ~/Downloads/claude-overage-YYYY-MM-DD.png: table image for the email body
  - ai-tooling.xlsx, sheet claude-overage: this month's rows updated or added
    through desktop Excel, opened from SharePoint (no local sync needed)
    (openpyxl would drop the charts, comments and add-in)
Exits 1, before touching anything, if the user sum is more than $1 off the page
header, the list is not sorted, users with spend may be on page 2, or the
sheet layout is not what the update expects.

Usage: claude_spend.py <page.txt> [--no-excel] | --selftest
"""
import datetime
import html
import pathlib
import re
import subprocess
import sys
import tempfile
import time

CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
# Opened from SharePoint, not a local sync, so no OneDrive sync is needed on this Mac
BOOK_URL = ("https://padnos365.sharepoint.com/teams/informationsolutions-ArtificialIntelligence"
            "/Shared%20Documents/ai-tooling.xlsx")
BOOK = "ai-tooling.xlsx"
SHEET = "claude-overage"
ROW = re.compile(r"([^\n\t]*)\n[ \t]*([^\s@]+@\S+)[ \t]*\n[ \t]*\S+[ \t]+\$([\d,]+\.\d\d)")


def money(s):
    return float(s.replace(",", "").lstrip("$"))


def parse(text):
    """Return (header_total, [(email, name, mtd)]) for users with mtd > 0."""
    head = re.search(r"^\$([\d,]+\.\d\d) spent\s*$", text, re.M)
    found = [(e, n.strip() or e.split("@")[0], money(m)) for n, e, m in ROW.findall(text)]
    amts = [r[2] for r in found]
    if not found or amts != sorted(amts, reverse=True):
        sys.exit("error: users not sorted by MTD spend, highest first; sort and paste again")
    shown = re.search(r"Showing \d+[–-](\d+) of (\d+)", text)
    if shown and shown[1] != shown[2] and amts[-1] > 0:
        sys.exit("error: last user on page 1 has spend, so page 2 may too")
    # claude.ai no longer lets the header be copied; a sorted list ending at $0 has every spender
    if not head and amts[-1] > 0:
        sys.exit("error: no '$X spent' header and the last user has spend; paste down to a $0.00 user")
    return (money(head[1]) if head else None), [r for r in found if r[2] > 0]


def check(header, rows):
    total = round(sum(r[2] for r in rows), 2)
    if header is not None and abs(total - header) > 1.00:
        sys.exit(f"error: users sum to ${total:,.2f} but header says ${header:,.2f}. Stop and look.")
    return total


def plan(sheet, rows, month, year):
    """sheet: [(row_no, email, name, amount, month, year, c_formula)].
    Return (updates [(row, amt)], adds [(email, name, amt)], total_row, first_month_row)."""
    total = [r for r in sheet if not r[1] and r[6].startswith("=SUM(")]
    cur = {r[1].lower(): r for r in sheet if r[4] == month and r[5] == year}
    if not total or total[-1][0] != sheet[-1][0]:
        sys.exit("error: no SUM total row at the bottom of the sheet; update it by hand")
    if not cur:
        sys.exit(f"error: no {month} {year} rows yet. New month: set up the block and total by hand")
    t, first = total[-1][0], min(r[0] for r in cur.values())
    if total[-1][6] != f"=SUM(C{first}:C{t - 1})" or max(r[0] for r in cur.values()) != t - 1:
        sys.exit(f"error: total row formula {total[-1][6]} does not cover the {month} block")
    names = {r[1].lower(): r[2] for r in sheet if r[1]}  # last full name used for that email
    updates = [(cur[e.lower()][0], m) for e, _, m in rows
               if e.lower() in cur and abs(cur[e.lower()][3] - m) > 0.005]
    adds = [(e, names.get(e.lower(), n), m) for e, n, m in rows if e.lower() not in cur]
    return updates, adds, t, first


def osa(script):
    return subprocess.run(["osascript", "-e", script], check=True, capture_output=True,
                          text=True, timeout=180).stdout.strip()


def q(s):
    return '"' + str(s).replace("\\", "\\\\").replace('"', '\\"') + '"'


def open_book():
    """Open the cloud workbook in desktop Excel and wait until AppleScript can see it."""
    subprocess.run(["open", f"ms-excel:ofe|u|{BOOK_URL}"], check=True)
    for _ in range(36):
        if BOOK in osa('tell application "Microsoft Excel" to get (name of every workbook) as text'):
            return
        time.sleep(5)
    sys.exit(f"error: Excel did not open {BOOK} from SharePoint in 3 minutes")


def read_sheet():
    open_book()
    out = osa(f'''set T to tab
tell application "Microsoft Excel"
	set ws to worksheet {q(SHEET)} of workbook {q(BOOK)}
	set n to first row index of (get end (range "C1048576" of ws) direction toward the top)
	set v to value of range ("A3:E" & n) of ws
	set f to formula of range ("C3:C" & n) of ws
	set o to {{}}
	repeat with i from 1 to count of v
		set r to item i of v
		set end of o to ((item 1 of r) as text) & T & ((item 2 of r) as text) & T & ((item 3 of r) as text) & T & ((item 4 of r) as text) & T & ((item 5 of r) as text) & T & ((item 1 of item i of f) as text)
	end repeat
	set AppleScript's text item delimiters to linefeed
	return o as text
end tell''')
    sheet = []
    for i, line in enumerate(out.splitlines()):
        e, n, a, m, y, f = (line.split("\t") + [""] * 6)[:6]
        sheet.append((i + 3, e, n, float(a or 0), m, int(float(y)) if y else 0, f))
    return sheet


def write_sheet(updates, adds, t, first):
    cmds = [f'set value of range "C{r}" of ws to {m}' for r, m in updates]
    if adds:
        k = len(adds)
        cmds.append(f'insert into range (entire row of range "A{t}:A{t + k - 1}" of ws) shift shift down')
        for i, (e, n, m) in enumerate(adds):
            cmds.append(f'set value of range "A{t + i}:E{t + i}" of ws to '
                        f'{{{{{q(e)}, {q(n)}, {m}, {q(MONTH)}, {YEAR}}}}}')
        cmds.append(f'set number format of range "C{t}:C{t + k - 1}" of ws to '
                    f'(number format of range "C{t - 1}" of ws)')
        t += k
        cmds.append(f'set formula of range "C{t}" of ws to "=SUM(C{first}:C{t - 1})"')
    body = "\n\t".join(cmds)
    return float(osa(f'''tell application "Microsoft Excel"
	set ws to worksheet {q(SHEET)} of workbook {q(BOOK)}
	{body}
	calculate
	save workbook {q(BOOK)}
	return (value of range "C{t}" of ws) as text
end tell'''))


def render(rows, total, today, out):
    trs = "".join(
        f"<tr><td>{html.escape(e)}</td><td>{html.escape(n)}</td><td class=n>${m:,.2f}</td></tr>"
        for e, n, m in rows)
    page = f"""<!doctype html><meta charset=utf-8><style>
body{{margin:0;padding:16px;font:14px Calibri,Arial,sans-serif;background:#fff}}
h1{{font-size:16px;margin:0 0 8px}}table{{border-collapse:collapse;width:100%}}
th{{background:#4472c4;color:#fff;text-align:left;padding:4px 8px}}
td{{padding:3px 8px}}tr:nth-child(even) td{{background:#d9d9d9}}.n{{text-align:right}}
tfoot td{{font-weight:bold;border-top:2px solid #000}}</style>
<h1>Claude usage overage, {today:%B %Y} MTD as of {today:%b %-d}</h1>
<table><thead><tr><th>Email</th><th>Name</th><th class=n>MTD Spend</th></tr></thead>
<tbody>{trs}</tbody><tfoot><tr><td></td><td>Total ({len(rows)} users)</td>
<td class=n>${total:,.2f}</td></tr></tfoot></table>"""
    with tempfile.TemporaryDirectory() as tmp:
        src = pathlib.Path(tmp, "t.html")
        src.write_text(page)
        height = 70 + 22 * (len(rows) + 2)
        subprocess.run([CHROME, "--headless=new", f"--user-data-dir={tmp}/p", "--hide-scrollbars",
                        "--force-device-scale-factor=2", f"--window-size=620,{height}",
                        f"--screenshot={out}", src.as_uri()],
                       check=True, capture_output=True, timeout=60)


def selftest():
    page = ("$12.50 spent\nResets\nSpend limit\nActions\n    \nPaul\npaul@x.com\nUnlimited    $10.00    \n"
            "    \n\njen@x.com\n$100\t$2.50    \n    \nSam\nsam@x.com\nUnlimited    $0.00    \n"
            "Showing 1–3 of 3\n")
    header, rows = parse(page)
    assert header == 12.50 and rows == [("paul@x.com", "Paul", 10.0), ("jen@x.com", "jen", 2.5)], rows
    assert check(header, rows) == 12.50
    sheet = [(3, "jen@x.com", "Jen Lewis", 1.0, "May", 2026, "1"),
             (4, "paul@x.com", "Paul", 4.0, "June", 2026, "4"),
             (5, "", "", 4.0, "", 0, "=SUM(C4:C4)")]
    assert plan(sheet, rows, "June", 2026) == (
        [(4, 10.0)], [("jen@x.com", "Jen Lewis", 2.5)], 5, 4)
    assert parse(page.split("Resets\n", 1)[1])[0] is None
    try:
        parse("Paul\npaul@x.com\nUnlimited    $10.00    \n")
        raise AssertionError("headerless paste ending in spend passed")
    except SystemExit:
        pass
    print("selftest ok")


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if a != "--no-excel"]
    if len(args) != 1:
        sys.exit(__doc__)
    if args[0] == "--selftest":
        selftest()
        sys.exit()
    today = datetime.date.today()
    MONTH, YEAR = f"{today:%B}", today.year
    header, rows = parse(pathlib.Path(args[0]).read_text())
    total = check(header, rows)
    out = pathlib.Path.home() / "Downloads" / f"claude-overage-{today:%Y-%m-%d}.png"
    render(rows, total, today, out)
    print(f"{len(rows)} users, ${total:,.2f} (header {f"${header:,.2f}" if header is not None else "not in paste"})\nimage: {out}")
    if "--no-excel" in sys.argv:
        sys.exit()
    updates, adds, t, first = plan(read_sheet(), rows, MONTH, YEAR)
    sheet_total = write_sheet(updates, adds, t, first) if updates or adds else None
    print(f"sheet: {len(updates)} updated, {len(adds)} added"
          + (f", {MONTH} total ${sheet_total:,.2f}" if sheet_total is not None else ", no changes"))
    if sheet_total is not None and abs(sheet_total - total) > 0.01:
        sys.exit(f"error: sheet total ${sheet_total:,.2f} != export ${total:,.2f}. Check the sheet.")
