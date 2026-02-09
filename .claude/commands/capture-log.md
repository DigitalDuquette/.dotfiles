---
description: Add entry to team member capture log
---

Add a factual entry to a team member's capture log file.

**Format:** Each entry follows the 3-line structure (Event, Impact, Evidence)
with today's date as the heading.

**Steps:**

1. **Check conversation context first:**
   - If recent conversation discussed a PR review, incident, or performance issue, summarize it
   - Ask: "I see we discussed [X]. Should I capture this, or provide different details?"
   - If no relevant context, prompt for Event/Impact/Evidence

2. **Determine entry type** (affects Impact framing):
   - PIP-related: Connect to patterns, timelines, prior incidents
   - General performance: Business impact, recovery actions
   - Positive: Value delivered, milestone reached

3. **Read context files:**
   - Read the capture log: `~/obsidian-vault/padnos/2-areas/management/team/{name}/capture-log.md`
   - Read folder CLAUDE.md if exists: `~/obsidian-vault/padnos/2-areas/management/team/{name}/CLAUDE.md`
   - Match existing tone/style exactly

4. **Generate draft entry** following scope rules below

5. **Show draft and ask:** "Does this capture the key insight?"
   - Allow iteration before writing
   - User can reply 'yes' to save or request changes

6. **Write final entry** under ## Entries section with today's date (YYYY-MM-DD)

**CRITICAL RULES:**

- Use ONLY the information provided by the user or discussed in conversation
- Keep descriptions factual and neutral (no "failed to", "struggled with")
- Event = concise (1 line), Impact = strategic insight (pattern/consequence)
- Evidence must be specific links (PR numbers, ticket numbers, Teams URLs)
- One entry per date (if multiple events same day, use separate date headings)

**Event vs Impact Scope:**

**Event (1 line, factual, concise):**
- ✅ "PR-12 review identified multiple issues in small refactor"
- ❌ "PR-12 review identified redundant assignment in a component (line 40), new magic number..." (too technical)

**Impact (strategic insight, not tactical details):**

*For PIP entries:*
- ✅ "One week after PR-10 success, independent work reverted to same pattern. Process taught did not transfer to new work."
- ❌ "Small refactor introduced regression" (too tactical, misses the pattern)

*For general performance:*
- ✅ "Delivery timeline at risk; manager intervention required to complete"
- ❌ "Code had bugs" (too vague)

*For positive entries:*
- ✅ "Feature delivery milestone reached; 70% success rate achieved"
- ❌ "PR merged" (too minimal)

**HR/Legal Ready Language:**

❌ "Sam failed to apply feedback"
✅ "Feedback from PR-8 not applied to PR-9"

❌ "Sam struggled with the refactor"
✅ "Refactor required manager intervention and rework"

❌ "Same mistakes again"
✅ "Same architectural issues as the last three PRs"

**Entry format:**

```markdown
### YYYY-MM-DD

- Event: [Concise, factual - what happened in 1 line]
- Impact: [Strategic insight - pattern/timeline/consequence, not technical details]
- Evidence: [Specific links]
```

**Examples:**

```markdown
### 2026-03-10

- Event: PR-12 review found several issues in a small refactor: an error handling regression and new hard-coded values.
- Impact: One week after PR-10 success (planned with the manager), independent work reverted to the earlier pattern: no planning step, old and new behavior not compared before submission. The process taught in PR-10 did not transfer to new work.
- Evidence: [[PR-12]], [GitHub PR-12](https://github.com/example-org/example-repo/pull/12)
```

```markdown
### 2026-03-03

- Event: PR-10 completed and merged, adding two matching rules to an import.
- Impact: Match rate improved to the agreed target; feature delivery milestone reached.
- Evidence: [PR-10 merged](https://github.com/example-org/example-repo/pull/10), [[PR-10]]
```
