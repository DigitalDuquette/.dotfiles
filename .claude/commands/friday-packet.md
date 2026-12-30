---
name: friday-packet
description: >-
  Prepares the weekly Friday AI & OES send. Builds the AISC meeting notes PDF,
  turns Jared's pasted claude.ai Usage page into the overage image and the
  claude-overage sheet update, drops the files in Downloads, and makes the
  reply-all draft.
allowed-tools: >-
  Read, Glob, Write, Bash, Edit,
  mcp__krisp__search_meetings,
  mcp__krisp__get_multiple_documents,
  mcp__claude_ai_Microsoft_365__outlook_email_search,
  mcp__claude_ai_Microsoft_365__read_resource,
  mcp__claude_ai_Microsoft_365__outlook_create_reply_all_draft,
  mcp__claude_ai_Microsoft_365__outlook_update_draft
---

# Friday Packet

Prepares the weekly Friday send to the AI & OES group (Kevin, JP, Ben, Chad,
Heather). The email is a reply-all on the "AI & OES" thread with three things:

- Claude overage image in the body
- `AI @ PADNOS <date>.pdf` (Jared exports this by hand)
- `AISC Notes <Monday>.pdf`

Claude builds everything except the AI @ PADNOS PDF. Jared drops the files into
the draft and sends. The Outlook connector cannot add images or attachments, so
the files go to `~/Downloads`.

---

## Instructions for Claude

### 1. Find the Meeting Note

If invoked with an argument (e.g., `/friday-packet 2026-04-20`), use that date.
Otherwise use the most recent file **on or before today** in
`2-areas/AI@PADNOS/aisc/meeting/`. Jared makes next week's agenda file before
the meeting, so a future-dated file is often there. Ignore it.

```bash
today=$(date +%Y-%m-%d)
ls 2-areas/AI@PADNOS/aisc/meeting/*.md | sort -r | while read f; do
  d=$(basename "$f" .md)
  if [[ "$d" < "$today" || "$d" == "$today" ]]; then echo "$f"; break; fi
done
```

If no file qualifies, tell Jared and stop.

### 2. Fill Next Actions if Empty

If the note's `## Next Actions` section is empty, offer to fill it from the
meeting transcript:

1. `search_meetings` for that date, find "AI & OES". The transcript is about
   2 hours (over 120k characters), so it saves to a file. Extract it with `jq`
   and read it in chunks.
2. List only clear action items: a task, with an owner or deadline when one
   was said out loud. One short line each. Leave out discussion, priority
   orders, vision talk, and norms.
3. Krisp speaker labels are unreliable. Name an owner only when the name was
   said out loud.
4. Show the list. Add it to the note only after Jared says yes. Wrap at 80.

### 3. Build the AISC Notes PDF

```bash
python3 -I ~/.claude/scripts/aisc_packet.py YYYY-MM-DD
```

The script expands `[[wiki-links]]` one level deep, drops the linked file's H1,
keeps link text and drops URLs (Freshservice codes stay as `IS26-xxx`), removes
Zoom join lines, renders with `md2pdf`, and writes the PDF to `~/Downloads`.
It stops if a link does not resolve or a URL survives. Fix the note, not the
script output.

Then upload the PDF with `sharepoint_upload_file`. Jared does not sync the
SharePoint library to his Mac, so there is no local copy of the folder.

- driveId: `b!TfLI0BU3j0WK3VW1YP18dJGo7YD56TFHp2RIwm4QYD2JcNMtC_N3Q6fiO83glP1p`
- parentItemId: `01UZI37WKMXFO5YCDVW5FI4BKRINOXL5LZ`
  (Artificial Intelligence/Meeting Notes on the
  informationsolutions-ArtificialIntelligence site)
- contentBase64: a file reference, `sha256:<hash>:<absolute path>`, from
  `shasum -a 256`. Set expectedBytes from `stat -f %z`.
- conflictBehavior: `fail`. If Jared edits the note and you rerun, use
  `replace` for that same file only.

Rerun it whenever Jared edits the note.

### 4. Claude Overage

Claude in Chrome cannot open claude.ai admin settings pages (a hard block), so
Jared copies the page:

1. Ask Jared to open `claude.ai/admin-settings/usage`, sort "Spend limits by
   user" by **MTD spend, highest first**, then copy the user list and paste it
   in chat. The site no longer lets Jared select the "$X spent" header. Do not
   ask for it again. The paste must reach a $0.00 user.
2. Write the paste, unchanged, to the scratchpad as `usage-page.txt`.
3. Run:

   ```bash
   python3 -I ~/.claude/scripts/claude_spend.py <scratchpad>/usage-page.txt
   ```

   It checks the sort, checks that no user with spend can be on page 2, and
   checks the user sum against the "$X spent" header when the paste has one.
   Without the header, the last user must be $0.00. Then it
   writes `~/Downloads/claude-overage-YYYY-MM-DD.png` and updates sheet
   `claude-overage` in `ai-tooling.xlsx` through Excel: it updates this month's
   rows, adds new users above the month total row, extends the total, and
   saves. Excel opens the workbook from its SharePoint URL (`ms-excel:ofe|u|`),
   so no local OneDrive sync is needed. The save goes to the cloud copy. If a
   check fails, stop and tell Jared. Do not fix numbers by hand.
4. **New month:** the script stops when the sheet has no rows for this month
   yet. Ask Jared how he wants the new month block and total row set up. Do not
   guess. `--no-excel` makes only the image.
5. Read the PNG and check it looks right.

Do not edit `ai-tooling.xlsx` with openpyxl. It drops the charts, threaded
comments, and the Claude in Excel add-in. Edit through Excel (AppleScript)
only.

### 5. Draft

Search `query: "AI & OES"` with no sender. Sort the dates yourself, newest
first. The subject can change (for example "AI & OES (Zoom - start at
10:30)"). Then search the Drafts folder for a draft on that subject.

- **Draft exists:** leave it alone. Jared often makes it himself with the
  AI @ PADNOS PDF attached.
- **No draft:** `outlook_create_reply_all_draft` with no body on Kevin's
  invite. Kevin's invite is often not in the mailbox (calendar only). Then
  reply-all on the newest thread message instead. If that message is Jared's
  own, the draft puts Jared in To: `outlook_update_draft` To to the original
  message's To list and Cc to `[]`.

Never send.

### 6. Report Back

- PDF path and filename, wiki-links expanded, links not resolved
- Overage: user count, total, header total, image path, sheet rows updated and
  added
- Draft: found or created, its subject, and what is already attached
- Jared's remaining steps:
  1. Export the AI @ PADNOS workbook PDF, if it is not already in the draft.
  2. Put the overage image in the draft body, attach both PDFs, send.

---

## Notes

- AI @ PADNOS PDF stays manual. Excel's export uses the saved print setup on
  `rpa_ai` (5 portrait pages with the legend). Jared's export is a different
  2-page landscape view of the table.
- Scripts: `~/.claude/scripts/aisc_packet.py` and
  `~/.claude/scripts/claude_spend.py`. Run `--selftest` after you change
  either.
- `md2pdf` hangs when stdin is an open pipe (background shells). The script
  closes stdin. If you call `md2pdf` directly, add `< /dev/null`.
- No URLs in the final output. Jonathan Padnos does not have Freshservice
  access. Project codes (IS26-xxx, etc.) are the identifiers that matter.
