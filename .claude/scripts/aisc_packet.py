#!/usr/bin/env python3
"""Build the AISC Notes PDF for one Monday meeting and deliver it.

Expands [[wiki-links]] one level deep, keeps link text and drops URLs,
removes Zoom join lines, renders with md2pdf, moves the PDF to the shared
Meeting Notes folder, and copies it to ~/Downloads.
Exits 1 if a link can't be resolved or any URL survives.

Usage: aisc_packet.py YYYY-MM-DD | --selftest
"""
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile

VAULT = pathlib.Path.home() / "Library/Mobile Documents/iCloud~md~obsidian/Documents/padnos"
NOTES = (pathlib.Path.home() / "Library/CloudStorage/OneDrive-PADNOS-InformationSolutions-aisc"
         / "Artificial Intelligence/Meeting Notes")
ZOOM = re.compile(r"zoom\.us|Join Zoom|Meeting ID|Passcode|One tap mobile|Find your local number", re.I)


def find_note(name):
    hits = [p for p in VAULT.rglob(f"{name}.md") if "4-archive" not in p.parts]
    if len(hits) != 1:
        sys.exit(f"error: [[{name}]] matched {len(hits)} files")
    return hits[0].read_text()


def build(date, text, resolve):
    def expand(m):
        body = resolve(m.group(1))
        return re.sub(rf"\A# {re.escape(m.group(1))}\s*\n", "", body).rstrip()
    text = re.sub(r"\[\[([^\]|#]+)\]\]", expand, text)
    text = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", text)
    text = "\n".join(l for l in text.splitlines() if not ZOOM.search(l))
    text = text.rstrip().rstrip("-").rstrip() + "\n"
    if "http" in text or "[[" in text:
        sys.exit("error: a URL or wiki-link survived; fix the note and rerun")
    return f"# AISC Notes {date}\n\n{text}"


def selftest():
    note = ("## IDS\n\n[[IDS Backlog]]\n\n- [IS26-1](https://x.freshservice.com/a)\n"
            "- [Sheet](https://sharepoint.com/b)\nJoin Zoom Meeting\nhttps://us02web.zoom.us/j/1\n\n--- \n")
    out = build("2026-01-05", note, lambda n: "# IDS Backlog\nItem one\n")
    assert out == "# AISC Notes 2026-01-05\n\n## IDS\n\nItem one\n\n- IS26-1\n- Sheet\n", repr(out)
    print("selftest ok")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    if sys.argv[1] == "--selftest":
        selftest()
        sys.exit()
    date = sys.argv[1]
    md = build(date, (VAULT / f"2-areas/AI@PADNOS/aisc/meeting/{date}.md").read_text(), find_note)
    name = f"AISC Notes {date}.pdf"
    with tempfile.TemporaryDirectory() as tmp:
        src = pathlib.Path(tmp, "aisc-packet.md")
        src.write_text(md)
        # stdin closed: md-to-pdf reads stdin when it is a pipe and hangs
        subprocess.run([str(pathlib.Path.home() / ".local/bin/md2pdf"), str(src)],
                       stdin=subprocess.DEVNULL, check=True, timeout=180)
        shutil.move(src.with_suffix(".pdf"), NOTES / name)
    shutil.copy(NOTES / name, pathlib.Path.home() / "Downloads" / name)
    print(f"{NOTES / name}\n~/Downloads/{name}")
