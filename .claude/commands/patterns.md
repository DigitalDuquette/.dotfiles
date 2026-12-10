---
description: >-
  Mine a month or quarter of Jared's digital trail for trends, repeat
  topics, and the why. Writes a patterns report to the vault.
argument-hint: "[month | quarter] [YYYY-MM | YYYY-Qn]"
---

# Patterns

`/today` looks at one day. `/gtd-weekly-review` looks at one week. This
command looks across a month or a quarter. It finds what the other two
cannot see: repeat topics, stalled work, key people, and where Jared's
time goes.

Jared does not want to write a journal. The trail is the source. Find
the trends and the why in it. Do not ask him to explain unless the
trail is silent on something that matters.

All paths are relative to the vault root:
`~/Library/Mobile Documents/iCloud~md~obsidian/Documents/padnos`.

---

## 1. Pick the period

- `month`: default is the last full calendar month.
- `quarter`: default is the last full calendar quarter.
- A `YYYY-MM` or `YYYY-Qn` argument picks that period.
- No argument: `month`.

## 2. Read the trail

Read everything in the period. Send large sets to subagents that return
facts with dates and file paths.

- Daily notes: `0-inbox/daily-notes/` and `4-archive/daily-notes/`
- Weekly reviews and meeting logs: `2-areas/reviews/weekly/`
- Topic files: `2-areas/topics/` and `4-archive/topics/`
- Ticket decisions: `2-areas/chief-of-staff/decisions.jsonl`
- 1:1 logs: `2-areas/management/1on1/`
- For `quarter`: also read the monthly reports in
  `2-areas/reviews/patterns/` for the period. Build on them, do not
  repeat them.

## 3. Find the patterns

Every finding needs evidence: dates and file paths. Do not speculate
past what the trail shows.

- **Repeat topics with no end.** A topic that shows up in 3 or more
  weeks with no recorded outcome. Name the first and last date and
  what is still open.
- **Topics with no home.** A topic that shows up often but has no topic
  file. Name it and the count.
- **People that work depends on.** A person who owns or blocks many
  threads at once. List the threads.
- **Where the time went.** Split Jared's touches into management, IC
  work, AI program work, and vendor work. Give rough counts, not hours.
- **Decisions and their why.** The decisions that matter most in the
  period, with the reason from the trail.
- **Gaps in the trail.** Weekdays with no daily note. Threads where the
  why is missing.
- **Change since the last period.** Compare with the previous report in
  `2-areas/reviews/patterns/`, if one exists.

## 4. Write the report

Write `2-areas/reviews/patterns/YYYY-MM.md` or
`2-areas/reviews/patterns/YYYY-Qn.md`.

- Top 5 to 8 findings first, most useful first. Then one section per
  heading in step 3.
- Short bullets. Link files with wiki-links.
- Private by default. Personnel and HR items go only in a section named
  `Private`, by path, not quoted.
- Line length 120. No em dashes. ASD-STE100 Simplified Technical
  English.
- Do not commit. Jared commits.

Report the file path and the top 3 findings.
