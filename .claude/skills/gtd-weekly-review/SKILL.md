---
name: gtd-weekly-review
description: >-
  Performs GTD weekly review by consolidating daily notes, meeting logs,
  shipped PRs, and Teams messages into structured review with team
  update and private notes. Use when conducting weekly
  review, processing daily notes, or preparing team updates.
allowed-tools: >-
  Read, Glob, Write, Edit, Bash,
  mcp__claude_ai_Microsoft_365__chat_message_search,
  mcp__krisp__search_meetings, mcp__krisp__get_multiple_documents
---

# GTD Weekly Review

This skill automates the GTD weekly review. It combines the daily notes in
`0-inbox/daily-notes/`, the weekly meeting log, merged PRs, and the week's
Teams messages into one review.

---

## What This Skill Does

The weekly review creates a file in `2-areas/reviews/weekly/` that serves
two purposes:

1. **Team Update** - Public communication of accomplishments and status
2. **Private Notes** - Sensitive items not for team sharing

Do not write an action item list. Jared tracks work in Freshservice
tickets and projects. A list here is a third copy nobody reads
(removed 2026-12-10).

---

## Instructions for Claude

When invoked, follow this workflow:

### 1. Determine the Week

Calculate the current ISO week number using:

```bash
date +%Y-W%V
```

Create the review file as `2-areas/reviews/weekly/YYYY-WW.md` (e.g.,
`2026-W02.md`)

### 2. Review the Week's Meetings

Always do this step first. Read `meeting-review.md` in this skill's
directory and follow it to the end. It pulls the week's meetings from
Krisp, writes the meeting log, and routes 1:1s.

- If it finds no meetings in the window, skip to Step 3.
- Otherwise, after it completes, the file
  `2-areas/reviews/weekly/YYYY-WXX-meetings.md` will exist. Read it as one
  more input alongside daily notes in the steps that follow.

This handles meeting-heavy weeks. On IC-heavy weeks with no meetings, the
chain falls through and daily notes remain the sole synthesis source.

### 3. Gather Shipped PRs

Execute the `/shipped-this-week` workflow for GitHub user
`DigitalDuquette`. Read `~/.claude/commands/shipped-this-week.md` and
follow it end-to-end, unmodified — it creates the dev-activity note at
`2-areas/reviews/dev-activity/DigitalDuquette/YYYY-Www.md`, which is the
detailed archive the Team Update links to.

After it completes, use the PR summary as an input for Step 7. If Jared
merged no PRs this week, skip this input and omit shipped-work bullets from
the Team Update.

### 4. Gather Daily Notes

Find all daily notes for the target week from `0-inbox/daily-notes/`:

- Daily notes use format: `YYYY-MM-DD.md`
- Read all notes in the folder, regardless of date.
- If a weekday in the window has no daily note, `/daily-note` was not run
  that day. Steps 3 and 5 already cover its GitHub and Teams activity.
  Run `~/.claude/skills/daily-note/scripts/fs-tasks-day.sh YYYY-MM-DD` for
  that day to add its Freshservice project tasks (rows marked `mine`
  only). Treat the result as a daily note with no context: the what,
  not the why. In the Daily Note Review, mark that day
  `(no daily note; pulled from sources)`.

### 5. Mine Teams Messages

Requires the Microsoft 365 MCP tool
`mcp__claude_ai_Microsoft_365__chat_message_search`. If it is not
connected, say that you skip Teams mining and continue — the
review still works from the other sources.

Search recipe (checked again 2026-11-16). The 2026-07-27 no-date
`from:` recipe now misses messages. It returned 2 of Jared's 7 that
day and skipped a whole channel thread.

- Search `query: "*"`, `sender: "Jared Duquette"`, with
  `afterDateTime` and `beforeDateTime` set to the window. This covers
  channel posts and chats. If it rate-limits, run one day at a time.
- Paginate with `offset` (25 per page). Stop when a page returns only
  message ids already seen; past the end, the API repeats the last
  result. The review runs Friday before closing the week, so the
  window is **last Friday through now** (same convention as
  `/shipped-this-week`). This catches late-Friday and weekend messages
  the previous run couldn't have seen.
- Results are ~250-char summaries. Adjacent messages usually quote the
  thread context. When a load-bearing thread needs more, run 1-3
  targeted keyword searches (project name, person, incident term).

Extract for Step 7:

- Decisions made in chat — these often resolve or supersede items the
  meeting log left open; prefer the latest state
- Public commitments: dates and deadlines announced in channels
- Wins posted by the team in channels (e.g. weekly-update posts) that
  transcripts and PRs miss
- Coaching or feedback delivered in writing (routes to Private Notes)

Cross-check the mined signal against the meeting log and PR list before
writing: chat often holds the latest state of a decision.

### 6. Process Daily Notes and Meeting Log

For each daily note, extract relevant content:

- Meeting notes and decisions
- Code review notes
- Project planning notes
- Links to other Obsidian notes
- Important context
- Reference materials

If `2-areas/reviews/weekly/YYYY-WXX-meetings.md` exists for this week
(written in Step 2), also read it and extract:

- Meeting decisions and themes
- 1:1 highlights worth folding into Private Notes

### 7. Populate the Weekly Review

Create a file with the sections below. Read `example.md` in this skill's
directory for the expected structure and tone — adapt content and length
to the actual week.

**Team Update**

Length constraints — feedback from leadership (July 2026): past updates
read as prose reports ("a Tolstoy Novel"). The fix is scannability and
summarization, not a hard bullet cap. The audience skims this every
week.

- At most a one-line preamble naming the week's theme
- Bullets are short fragments, not sentences. One line each where
  possible. Never multi-clause prose with sub-details packed in.
- Bullet count is flexible: up to ~20 when the week earns it. Cut the
  detail inside each bullet, not the list of things that happened.
- Summarize at theme level: each bullet names the outcome, not the
  implementation story behind it
- No separate Decisions / Blockers / Upcoming subsections. A key
  decision, a real blocker, or next week's focus is one bullet each.
- Everything cut from the Team Update still has a home:
  - shipped detail: the dev-activity note
  - meeting detail: the meeting log
  - daily detail: the Daily Note Review section below

Content:

- Format as a post ready to share with the team
- Voice (changed 2026-12-18): the reader is a busy leader, in a shared
  channel. Do not write a list of tasks done. Each bullet says what the
  thing was before, what it is now, and what that lets people do.
  Example: "The report is a shared tool now. The first version took
  minutes per question. Its logic now runs as a nightly table: answers
  in seconds, for everyone."
  - Big items get 2 or 3 lines. Small items get 1 line.
  - About 5 to 8 bullets. 5 bare outcomes was too short (2026-12-18):
    it lost why the work mattered.
  - The preamble names the week's story in one or two sentences.
  - The last bullet is time out or a schedule change, if any.
- Do not write a PR count bullet. The dev-activity note holds the PRs.
  Do not add a link. Jared pastes the Team Update into Teams, and a
  wiki-link does not work there (changed 2026-12-18).
- If a meeting log exists, pull only the most shareable decision or
  theme from it
- Fold in Teams-mined wins and public commitments from Step 5. A team
  milestone in a channel is Team Update material.
- Remove sensitive or non-essential details
- List only Jared's own work, or work he was part of making happen (a
  decision, a design, a push). Leave out work his team did without him.
  Example: a team member rebuilt an integration alone, so leave it out.
  Daily notes and meeting notes mix both. Check who did the work before
  you write the bullet (changed 2026-12-18).
- Do not write "I". It reads as selfish. State the outcome with no
  subject ("22 PRs merged", "Campaigns built") (changed 2026-12-11).
- When a team member helped on Jared's work, a short thanks is fine
  ("thanks Sam for finding it"). Only for real wins.
- Keep items in bullet list

**DO NOT include in Team Update:**

- Recruiting issues or candidate information which should be for managers
  only, sharing that recruiting is happening is acceptable.
- Performance management discussions
- Personnel matters or interventions
- Salary, compensation, or HR topics
- Individual performance issues
- Confidential business decisions

These items belong exclusively in Private Notes.

**Private Notes**

- Personnel matters
- Sensitive technical decisions
- Items requiring discretion
- Context the user needs but team doesn't
- If a meeting log exists, fold in sensitive 1:1 themes,
  performance-management threads, and vendor frictions surfaced there
- Coaching or feedback that Jared gave in Teams chat goes here. Keep
  the balance: pair a correction with the same week's praise.

**Meeting Log**

- If a meeting log exists for this week, add a section with a wiki-link
  to it
- Do not duplicate the meeting log content here, the link is enough
- Format: `See [[YYYY-WXX-meetings]] for the detailed meeting log.`

**Teams Review**

- Only include this section when Step 5 ran and produced signal
- Place it between Meeting Log and Daily Note Review
- Organize by day like the Daily Note Review; short bullets
- This is the searchable archive of chat signal. Curated wins and
  decisions already live in the sections above. Do not repeat them here.

**Daily Note Review**

- Organize content by day (Monday through Sunday)
- Preserve important context and Obsidian links
- Keep this section detailed—it becomes searchable archive
- If no daily note exists for a day, omit that day's section

### 8. Update Now in INDEX

Read `INDEX.md` at the vault root and note the current `## Now` section.

Read the Team Update and Private Notes you just wrote, the meeting log if
any, and the last 2-3 weekly review files in `2-areas/reviews/weekly/`.
From them, pick 3-5 items for the `## Now` section of `INDEX.md`.

Criteria for a good Now item:

- Currently hot or about to be hot
- Worth surfacing to future-Jared in a fresh conversation as "this is on
  the front burner"
- Not routine, not a one-off, has narrative weight
- Could be a project name, decision point, person dynamic, or emerging
  trend

Replace the list in `## Now` and its "Updated" line. Keep the line above
it. One item per bullet, two lines at most. Link the topic file in
`2-areas/topics/` when one exists. Jared reviews the change in the git
diff. Do not ask first (changed 2026-12-10: manual curation never
happened).

### 9. Archive Processed Daily Notes

After successfully creating the weekly review, move the processed daily
notes to the archive:

1. Make sure the archive directory exists: `4-archive/daily-notes/`
2. Move all daily notes from `0-inbox/daily-notes/` that this review
   used to `4-archive/daily-notes/`
    - If the file name already exists in the archive folder, append
      the current datetime stamp to the file name.
3. Use `mv` command to preserve file metadata
4. Confirm the moves completed successfully

Example:

```bash
mkdir -p 4-archive/daily-notes
mv 0-inbox/daily-notes/2026-01-06.md 4-archive/daily-notes/
mv 0-inbox/daily-notes/2026-01-07.md 4-archive/daily-notes/
```

This clears the inbox after processing, following GTD principles.

### 10. File AI Captures

`/write-that-down` writes capture notes to `0-inbox/captures/` from Claude
Desktop, the phone, and ChatGPT. For each capture file (skip `.gitkeep`):

1. Read its `project` and `types` frontmatter.
2. Propose a destination, one line per file:
    - Has a project: that project folder in `1-projects/`. If the project
      moved to `4-archive/`, its folder there.
    - Learning only, no project: `3-resources/`
    - Nothing worth keeping: delete
3. Wait for the user to approve or change the list. Then `mv` the files.
4. In each destination project's main file, add a wiki-link to the moved
   capture under its decisions or notes section.

### 11. Archive Quiet Topic Files

`/daily-note` writes topic files to `2-areas/topics/`. Move a topic file to
`4-archive/topics/` when the last date in its Log is more than 60 days
ago. Use `mv`. List the moved files in the report. Do not ask first.

### 12. Update Team Dev Activity

Run `/dev-activity`. It writes every missing week through the last full
week, then publishes the page. If the publish fails, say so in the
report. Do not report the page as current.

### 13. Guide the User

After creating the review and archiving notes:

1. Show the user the file location
2. Report which daily notes you archived
3. Suggest they review the "Team Update" section before sharing

---

## GTD Principles

This skill implements the GTD weekly review:

- **Collect** - Gather from daily notes
- **Process** - Categorize into team/private
- **Organize** - Structure for communication
- **Review** - Create searchable archive
- **Do** - Work lives in Freshservice and git, the trusted systems

"Your brain is for having ideas, not holding them."

---

## Notes

- Line length: 120 characters maximum
- Preserve line breaks as-is from daily notes
- Maintain all Obsidian wiki-links: `[[note-name]]`
- Use horizontal rules `---` between major sections
- Focus on clean git diffs
