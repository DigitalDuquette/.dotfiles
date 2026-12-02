---
name: today
description: >-
  End-of-day capture. Pulls what Jared did from Krisp meetings, Outlook
  mail and calendar, Teams, GitHub, vault commits, and Freshservice
  tickets and project tasks, asks him for the why, and writes one
  daily note per day to 0-inbox/daily-notes/. Catches up on every day
  since the last note, so a missed day is not lost. Use when Jared
  says /today, "log my day", "what did I do today", or "catch up my
  daily notes".
argument-hint: "[YYYY-MM-DD | auto]"
allowed-tools: >-
  Read, Write, Edit, Glob,
  Bash(~/.claude/skills/today/scripts/day-bounds.sh:*),
  Bash(~/.claude/skills/today/scripts/github-day.sh:*),
  Bash(~/.claude/skills/today/scripts/fs-tasks-day.sh:*),
  Bash(~/.claude/skills/today/scripts/fs-tickets-day.sh:*),
  Bash(git -C * log:*), Bash(git -C * show:*),
  mcp__claude_ai_Microsoft_365__chat_message_search,
  mcp__claude_ai_Microsoft_365__outlook_calendar_search,
  mcp__claude_ai_Microsoft_365__outlook_email_search,
  mcp__claude_ai_Microsoft_365__read_resource,
  mcp__claude_ai_Krisp__search_meetings,
  mcp__claude_ai_Krisp__get_multiple_documents
---

# Today

The sources hold the *what*. Only Jared holds the *why*: which sweep,
which 1:1, which follow-up a piece of work came from. This skill pulls
the what, then asks for the why, while he still remembers it.

Use every platform Jared communicates on that has an API: Krisp, Outlook
mail and calendar, Teams, and Freshservice. Missing one means asking
him for something a source already holds. Platforms with no API
(iMessage) are covered only by what he tells you.

`gtd-weekly-review` reads and archives every note in
`0-inbox/daily-notes/`, so this skill only writes there.

All paths are relative to the vault root:
`~/Library/Mobile Documents/iCloud~md~obsidian/Documents/padnos`.

---

## 1. Pick the days

- If an argument date is given, capture only that day.
- If a note has a `Questions for Jared` bullet (written by `auto`), ask
  those questions first. Fold the answers in and delete the bullet.
- Otherwise, list `0-inbox/daily-notes/YYYY-MM-DD.md`.
  - No notes: the weekly review emptied the inbox. Start on the most
    recent Friday before today (the review's window starts on Friday).
  - Newest note is today: capture today only, and merge (Step 4).
  - Otherwise: start the day after the newest note.
- End on today, unless it is before noon: then end on yesterday (the
  day has not started). Cap at 7 days. Tell Jared which days you will cover.
- Skip a Saturday or Sunday if all sources are empty for it.

## 2. Pull each day

Run the sources for all days in parallel.

**GitHub:** `~/.claude/skills/today/scripts/github-day.sh YYYY-MM-DD`

- PR, issue, and review events, plus commit subjects for every repo
  pushed to. Times are ET.

**Freshservice project tasks:**
`~/.claude/skills/today/scripts/fs-tasks-day.sh YYYY-MM-DD`

- Tasks created or updated that day. `mine` rows (assignee or
  reporter) include the description, which often holds the decision.
- The API does not record who made an update. Drop `other` rows unless
  another source links them to Jared. Do not ask about them.
- Runs under `op run`, so 1Password may ask for Touch ID.

**Freshservice tickets:**
`~/.claude/skills/today/scripts/fs-tickets-day.sh YYYY-MM-DD`

- Tickets Jared opened that day, and every reply and private note he
  wrote, with the text. One warehouse query (SQ2), all workspaces.
- Write the theme, not the tickets. Jared is the manager; most notes
  are follow-ups that keep his team's work moving. Summarize them in one
  bullet: what the notes were about as a group (a sweep of stale
  tickets, a push on one system, a pattern he is chasing). One line
  saying he did the follow-ups is enough. Cite ticket ids only where a
  ticket is its own thread of work (an incident he opened, a decision).
- The warehouse loads on a schedule and can lag a few hours. For today
  before the evening load, also trust Teams and `decisions.jsonl` for
  recent ticket work.

**Krisp meetings:** `search_meetings` with `after` and `before` set to
the day, fields `name`, `date`, `attendees`, `key_points`,
`action_items`.

- This is the main source. Most of Jared's day is meetings, and Krisp
  holds the decisions, owners, and the why. Never ask Jared what a
  meeting was about; read it.
- Krisp notes are weak, and some meetings have none. Read the transcript
  of every meeting Jared was in: `get_multiple_documents`, `include:
  ["transcript"]`, one meeting per call. A transcript can be 100k+
  characters; send each to a subagent that reads all of it and returns
  decisions, owners, and open questions. (2026-11-30: AI & OES had no
  notes but a full transcript; asked Jared what it was about.)
- Speaker labels are often wrong (Jared's lines tagged as Chad). Go by
  content, not the label.

**Outlook calendar:** `outlook_calendar_search`, `query: "*"`, the day,
`order: "oldest"`.

- Names every meeting and its attendees. Use it to name the meeting
  behind a Teams message or Krisp record. Skip personal, focus, and
  commute blocks.
- Krisp names a record after the calendar block it overlaps. A "Focus
  time" record can be a real call (2026-11-24: a GLG expert call). Go
  by the key points, not the name.

**Outlook mail:** `outlook_email_search`

- Jared's sent mail: `sender: "jared@padnos.com"`, `afterDateTime` and
  `beforeDateTime` set to the day. Each sent email marks a thread he
  worked. Page with `offset`.
- Group by `conversationId`. Read only Jared's newest message in each
  thread with `read_resource`; the quoted history holds the whole
  thread (2026-11-24: one read gave the full Visia consent thread).
- Asks of Jared: mail from people sent to him that day. Keep mail
  where he is on To, or where the body names him, and that asks him
  for something. These go in Open loops.
- Skip notifications and automated mail: Freshservice, ServiceBot,
  Teams "added you" mail, calendar responses, newsletters.

**Vault commits:** `git -C <vault root> log --since=<day> --until=<day+1>
--stat`

- Shows what Jared built or wrote in the vault. Read a new project
  note's decisions section for the why.

**Teams:** `chat_message_search`

- Jared's messages: `query: "*"`, `sender: "Jared Duquette"`,
  `afterDateTime` and `beforeDateTime` both set to the day.
- Page with `offset` (25 per page). Stop when a page returns only
  message ids you have already seen; past the end, the API repeats
  the last result.
- Thread replies: run the same date range with no sender. Page to the
  end. Keep only messages in a `chatId` where Jared posted that day.
  These hold the answers (a bot's findings, a pushback reply).
  (2026-11-30: stopped at page 1 and missed Paige's replies that named
  the COLT report.)
- Name the other person in every 1:1 chat with `teams_list_chats`
  (members). A 1:1 `chatId` holds both user ids. Never ask Jared who a
  chat was with.
- Asks of Jared: `query: "Jared"` with the same dates. Keep messages
  that ask him for something. This run also returns some of Jared's own
  posts that the `sender` run misses (2026-11-20: a channel post). Keep
  them.
- Do not use the no-date `from:` recipe. On 2026-11-16 it missed 5
  of Jared's 7 messages.
- `createdDateTime` can be wrong in group chats. When a time looks
  off, the message id is epoch milliseconds; date by the id.
- Summaries are about 250 characters. Read a full message with
  `read_resource` only when a thread is load-bearing and the summary
  does not show the outcome.

## 3. Draft, then ask for the why

Group each day's activity into threads of work, not one line per
event. Example: 4 merged PRs, a Teams session, and a task move to UAT
on the same bot are one thread.

Show the draft for all days at once. The sources above should answer
most of the why. Ask only about specific gaps they cannot fill, by
name: "PR #12 on X: what was it for?" Never ask about a meeting that
Krisp or Outlook covers, or for something a source already shows.

Before you ask about a gap, search for its topic keyword in Outlook
mail, Teams, and Krisp, with no sender filter. Ask only if all three
come up empty. (2026-11-24: asked about the Visia IXL talk; the answer
was in an email thread and a Teams post.)

If there are no real gaps, ask only:

> Anything I missed?

Fold his answer into the threads. Work he names with no trace in the
sources goes in as he said it. Do not invent a why he did not give.

If Jared is not at the keyboard or skips the question, write the
draft as-is and add `- (no context captured)` as the last bullet.

### Headless (`/today auto`)

The Chief of Staff app runs `/today auto` with no one at the keyboard.
Jared wants it to run and bother him only with what the sources cannot
answer.

- End on yesterday, unless it is 4 PM or later. Then end on today.
- Do steps 1, 2, and the gap search above. Do not ask anything.
- Write the notes (step 4). Put each gap you could not fill in a
  `Questions for Jared` bullet, just before `Open loops`. One nested
  bullet per question, by name. No gaps: no `Questions for Jared`
  bullet. Never ask "Anything I missed?" here.
- Make the last line of your reply exactly `N questions`, where N is
  the number of questions you wrote (`0 questions` if none).

## 4. Write the notes

One file per day: `0-inbox/daily-notes/YYYY-MM-DD.md`.

- If the file exists, keep every line in it. Add only threads not
  already there. Jared writes in these notes by hand too.
- Format: keep it simple. Write ASD-STE100 Simplified Technical
  English: short sentences, active voice, past tense for what Jared did.
  - A blank first line, then a flat bullet list. No headings, no
    frontmatter, no nested detail.
  - One bullet per thread: the action, then `Why:` and the reason.
    One or two lines. Example: `Sent Josh and Mike an eddy current
    wireframe. Why: the dashboard moves to Meridian on 12-4.`
  - The why must come from a source or from Jared. If none gives it,
    write the action only. Do not invent a why.
  - Cite ids (PR #, issue #, IS26-nnn, ticket #) instead of restating
    their content. Leave out meeting detail: Krisp keeps it.
  - Last bullet `Open loops`, nested: undecided items, asks waiting
    on Jared, open questions on closed tasks. One line each, owner
    first.
  - Wrap at 80 characters. A hook blocks longer lines.
  - No em dashes.
- Do not commit. Jared commits.

Report which files you wrote or changed, and anything you skipped.

---

## Reference example (2026-12-01)

```markdown

- Swept the service desk queue (11 calls). Why: tickets were silent or
  overdue. Closed SR-154837. Why: Covalent ended in 07/2025.
- Asked SLG for an early build. Why: the freight MRT blocks the RIMAS
  mobile and web rollout, and the December release can slip a week.
- Requested 2x 2-core CPU packs for SQ2 in Coupa. Why: the Claude + Data
  load.
- Made Jonathan Nielsen an observer on the inventory inbox tickets.
- Open loops
  - Josh and Mike: yes or no on the eddy wireframe before 12-4.
  - SR-160691 review on Thursday.
```
