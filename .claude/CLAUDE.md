# CLAUDE.md

## Anti-Patterns — Do NOT Do These

- Do NOT generate speculative or made-up content to fill out documents. Only
  use information the user has provided.
- Do NOT create git commits unless I use the word "commit" in my message. Do
  not infer commit intent from context. I review changes in logical blocks in
  my JetBrains IDE and write the messages myself.

---

## Development Environment

- IDE: JetBrains (use JetBrains-specific terminology and tooling references
  where relevant — e.g., inspections, changelists, run configurations)
- OS: macOS

---

## Markdown Formatting Rules

When writing markdown files, wrap line at 80 character wide to follow markdown
standards. Exception: GitHub contexts (pull requests, issues, comments) are
exempt from the 80 character rule.

- Do not rely on soft line breaks for structure.
- All multi-line fields should be represented as nested lists.
- Prefer block-level markdown elements (headings, lists) over inline formatting

---

## Public Dotfiles

My dotfiles repo is public, and new developers copy it. It is a bare
repo with my home folder as its work tree. It tracks most of my files in
`~/.claude/`. To see if it tracks a file, run
`git --git-dir=$HOME/.dotfiles ls-files`. These rules apply to each file
it tracks.

- Do NOT write names of coworkers, customers, or vendors in these files.
- Do NOT write business facts, numbers, or problems in these files.
- When feedback becomes a rule, write the rule. Do not write the story
  behind it. Use made-up examples.
- Before you commit to this repo, read the full staged diff as a
  stranger would. If a line tells them about a person or the business,
  stop and show me the line.

---

## Prose Style

Write plainly. 

Use ASD-STE100 Simplified Technical English for text that AI reads:
skills, commands, prompts, AGENTS.md and CLAUDE.md, vault notes, PR
bodies. For text that persuades or gives feedback to people
(performance reviews, exec updates, proposals), write plainly. STE
limits are optional there. Put `ste: off` in the front matter of those
files, so the STE hook skips them.

