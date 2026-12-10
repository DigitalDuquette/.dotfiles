#!/usr/bin/env python3
"""Check markdown against measurable ASD-STE100 rules.

Two hook modes, picked from the hook input:
  - PostToolUse (Write|Edit): check a written .md file.
  - PreToolUse (Bash): check the body of `gh pr|issue create|edit|comment`
    before it goes to GitHub, and deny the command if it has issues.

Checks:
  - Instruction (list item) sentences: max 20 words (STE Rule 5.1).
  - Descriptive sentences: max 25 words (STE Rule 6.1).
  - Paragraphs: max 6 sentences (STE Rule 6.6).
  - Passive voice (STE Rule 3.6): heuristic, flagged for review.
  - Common non-approved words, with the approved alternative.

Exempt: fenced code, front matter, headings, tables, quotes.
Opt out: a file whose front matter has `ste: off` is not checked. Use it
for text people read to be persuaded (reviews, exec updates, proposals).
shortcut: no full STE dictionary, only a small word list; extend
NON_APPROVED when a word keeps showing up.
"""
import json
import re
import shlex
import sys

NON_APPROVED = {
    "utilize": "use",
    "utilise": "use",
    "ensure": "make sure",
    "prior to": "before",
    "in order to": "to",
    "approximately": "about",
    "commence": "start",
    "terminate": "stop",
    "subsequently": "then / after",
    "additional": "more",
    "facilitate": "help",
    "via": "through / with",
}

PASSIVE = re.compile(
    r"\b(is|are|was|were|be|been|being)\s+(\w+ly\s+)?(\w+ed|\w+en)\b", re.I
)
LIST_ITEM = re.compile(r"^\s*([-*+]|\d+[.)])\s+")


def blocks(text):
    """Yield (start_line, is_list_item, joined_text) for each prose block."""
    lines = text.split("\n")
    i, in_fence = 0, False
    if lines and lines[0].strip() == "---":
        i = next((j + 1 for j in range(1, len(lines))
                  if lines[j].strip() == "---"), 0)
    start, kind, buf = None, False, []

    def flush():
        if buf:
            yield start, kind, " ".join(buf)

    for n in range(i, len(lines)):
        line = lines[n]
        s = line.strip()
        if s.startswith("```") or s.startswith("~~~"):
            in_fence = not in_fence
            yield from flush(); buf = []
            continue
        if in_fence or not s or s.startswith(("#", "|", ">")):
            yield from flush(); buf = []
            continue
        m = LIST_ITEM.match(line)
        if m:
            yield from flush()
            start, kind, buf = n + 1, True, [line[m.end():].strip()]
        elif buf:
            buf.append(s)
        else:
            start, kind, buf = n + 1, False, [s]
    yield from flush()


def clean(t):
    t = re.sub(r"`[^`]*`", "CODE", t)
    t = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", t)
    t = re.sub(r"https?://\S+", "URL", t)
    return t


def sentences(t):
    # Split on . ! ? followed by space; keeps e.g. "v1.2" intact.
    return [s for s in re.split(r"(?<=[.!?])\s+", t) if s.strip()]


def check(text, paragraphs=True):
    out = []
    for line, is_item, raw in blocks(text):
        t = clean(raw)
        sents = sentences(t)
        limit = 20 if is_item else 25
        for s in sents:
            n = len(s.split())
            if n > limit:
                out.append(f"{line}: sentence has {n} words (max {limit}): "
                           f"\"{s[:60]}...\"")
        if paragraphs and not is_item and len(sents) > 6:
            out.append(f"{line}: paragraph has {len(sents)} sentences (max 6)")
        for m in PASSIVE.finditer(t):
            out.append(f"{line}: possible passive voice: \"{m.group(0)}\"")
        low = t.lower()
        for word, alt in NON_APPROVED.items():
            if re.search(rf"\b{re.escape(word)}\b", low):
                out.append(f"{line}: non-approved \"{word}\", use \"{alt}\"")
    return out


STE_OFF = re.compile(r"^ste:\s*off\s*$", re.M | re.I)


def ste_off(text):
    """True if the front matter has `ste: off`."""
    if not text.startswith("---"):
        return False
    end = text.find("\n---", 3)
    return end > 0 and bool(STE_OFF.search(text[3:end]))


def selftest():
    doc = ("---\ntitle: x\n---\n# Heading is ignored\n\n"
           "The file was deleted by the script.\n\n"
           "- Utilize the tool.\n\n```\nthis was ignored\n```\n\n"
           + " ".join(["word"] * 26) + ".\n")
    r = check(doc)
    assert any("passive" in x and x.startswith("6:") for x in r), r
    assert any("utilize" in x and x.startswith("8:") for x in r), r
    assert any("26 words" in x for x in r), r
    assert not any("ignored" in x for x in r), r
    assert check("Do the test. Then stop.\n") == []
    heredoc = ("gh pr create --title t --body \"$(cat <<'EOF'\n"
               "## Summary\n\n- The bug was fixed.\nEOF\n)\"")
    body, _ = gh_body(heredoc)
    assert body and "was fixed" in body and "EOF" not in body, body
    assert gh_body("gh pr comment 5 --body 'Utilize it.'") == (
        "Utilize it.", True)
    assert gh_body("git status")[0] is None
    long_comment = " ".join(["Do it."] * 7)
    assert check(long_comment, paragraphs=False) == []
    assert check(long_comment) != []
    assert ste_off("---\nste: off\n---\nIt was done.\n")
    assert not ste_off("---\ntitle: x\n---\nste: off\n")
    assert not ste_off("ste: off\n")
    print("ok")


GH = re.compile(r"\bgh\s+(pr|issue)\s+(create|edit|comment)\b")
HEREDOC = re.compile(r"<<-?\s*['\"]?(\w+)['\"]?[^\n]*\n(.*?)\n\s*\1\b", re.S)


def gh_body(cmd):
    """Return (body, is_comment) for a gh body command, else (None, _)."""
    m = GH.search(cmd)
    if not m:
        return None, False
    is_comment = m.group(2) == "comment"
    h = HEREDOC.search(cmd)
    if h:
        return h.group(2), is_comment
    try:
        args = shlex.split(cmd)
    except ValueError:
        return None, is_comment
    for i, a in enumerate(args[:-1]):
        if a in ("--body", "-b"):
            return args[i + 1], is_comment
        if a in ("--body-file", "-F") and args[i + 1] != "-":
            try:
                return open(args[i + 1], encoding="utf-8").read(), is_comment
            except OSError:
                return None, is_comment
    for a in args:
        if a.startswith("--body="):
            return a[len("--body="):], is_comment
    return None, is_comment


def pre_bash(data):
    body, is_comment = gh_body(data.get("tool_input", {}).get("command", ""))
    if not body:
        return
    v = check(body, paragraphs=not is_comment)
    if v:
        reason = ("ASD-STE100 issues in the GitHub body (line numbers are "
                  "relative to the body; passive voice is a heuristic):\n"
                  + "\n".join(v) + "\nRewrite the body and run it again.")
        print(json.dumps({"hookSpecificOutput": {
            "hookEventName": "PreToolUse",
            "permissionDecision": "deny",
            "permissionDecisionReason": reason,
        }}))


def main():
    data = json.load(sys.stdin)
    if data.get("hook_event_name") == "PreToolUse":
        return pre_bash(data)
    path = (data.get("tool_input", {}).get("file_path")
            or data.get("tool_response", {}).get("filePath") or "")
    if not path.endswith(".md"):
        return
    try:
        text = open(path, encoding="utf-8").read()
    except OSError:
        return
    if ste_off(text):
        return
    v = check(text)
    if v:
        reason = ("ASD-STE100 issues in " + path + " (passive voice is a "
                  "heuristic; keep it if the agent is unknown):\n"
                  + "\n".join(v))
        print(json.dumps({
            "decision": "block",
            "reason": reason,
            "hookSpecificOutput": {"hookEventName": "PostToolUse",
                                   "additionalContext": reason},
        }))


if __name__ == "__main__":
    selftest() if "--selftest" in sys.argv else main()
