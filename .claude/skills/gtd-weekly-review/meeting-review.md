# Meeting Review (Step 2 of the weekly review)

Pull the week's meetings from Krisp into a private weekly meeting log. Then
route each 1:1 to the person's 1:1 log. The weekly review runs this step.
It is not a separate command (folded in 2026-12-10).

Do not write an action item list. Jared tracks work in Freshservice.

---

## 1. Set the Week and the Query Window

```bash
date +%Y-W%V
```

Output file: `2-areas/reviews/weekly/YYYY-WXX-meetings.md` (for example
`2026-W09-meetings.md`).

The window starts on the most recent Friday before today (the same
convention as `/shipped-this-week`). Format it as `YYYY-MM-DD`.

## 2. Pull Meetings from Krisp

Call `mcp__krisp__search_meetings` with `after: <friday_date>`, `limit: 50`,
and:

```
fields: ["name", "date", "attendees", "detailed_summary", "key_points",
         "has_summary"]
```

If Krisp returns no meetings, stop. Report "No meetings found since
<friday_date>". Do not create a log file.

## 3. Classify Each Meeting

A meeting is a **1:1** if one of these is true:

- Its title starts with `1:1` (any case, with separators like `1:1 |`,
  `1:1:`, `1-on-1`).
- It has exactly two named attendees.

All other meetings are **general meetings**.

## 4. Summarize Each Meeting

**Speaker context:** The user is always `Jared Duquette`. Focus on what he
said, decided, and committed to. Krisp shows other attendees by name or as
`Speaker N`. Krisp speaker labels are often wrong. Go by content.

Use the `detailed_summary` and `key_points` from Krisp. If `has_summary` is
false, or the notes are too thin, read the full transcript of that meeting.
Use `mcp__krisp__get_multiple_documents` with `include: ["transcript"]`.

For each meeting, capture:

- What the meeting was about (not side conversations)
- Decisions made or confirmed
- Follow-ups Jared committed to
- Anything surprising or worth remembering

**Tone:** Honest, personal, informal. This is a private memory aid, not a
team document.

**Length:** 2 to 5 lines per meeting. If nothing worth noting happened, one
line is enough.

**Collapse:** Many short sessions with the same person on the same topic
become one entry.

## 5. Write the Meeting Log

Output: `2-areas/reviews/weekly/YYYY-WXX-meetings.md`

```md
# Week XX Meeting Log, YYYY-MM-DD to YYYY-MM-DD

---

### [Meeting Name] ([Day, Mon DD])
[2-5 lines of honest notes: what happened, decisions, anything worth remembering]

---

### [Next Meeting] ([Day, Mon DD])
...
```

Rules:

- Put `---` between meeting entries.
- Keep lines to 120 characters or less.
- 1:1s go in the weekly log like any other meeting. They need no special
  section.

## 6. Route 1:1s to Person Folders

For each 1:1:

1. Find the other participant in `attendees`. Leave out Jared Duquette. If
   the attendees are not clear (bot names, generic labels), find a real
   name in the summary or transcript.
2. Find their folder: `ls 2-areas/management/1on1/`. Folder names use
   `firstname-lastinitial` (for example `Connor Jabin` is `connor-j`).
3. Append to `2-areas/management/1on1/[folder]/1on1-log.md`. If the file
   does not exist, create it with this header:

```md
# 1:1 Log, [Full Name]

---
```

Append this entry:

```md
### YYYY-MM-DD

- [topic or theme discussed]
- [topic or theme discussed]
- Follow-up: [anything Jared committed to]
```

Use 3 to 5 bullets. Topics only, no narrative.

If no folder matches, keep the 1:1 in the weekly meeting log. Add this line
to the report: "Could not route [Name]: no matching folder."

## 7. Report Back

- The meeting log file path
- The number of general meetings and 1:1s
- Any 1:1s you could not route
