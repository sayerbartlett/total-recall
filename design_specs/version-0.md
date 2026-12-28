# Total Recall — Version 0 Technical Specification

## 1. Overview

Version 0 of Total Recall is a **local, file-based work memory system** powered by Codex.

It uses:

* Markdown files as the source of truth
* Natural language interaction
* AI-assisted structuring of raw work logs

There are **no external services, databases, or APIs**.

---

## 2. Environment

* OS: macOS
* Root directory:
  `/path/to/total-recall-instance`
* Interface: Codex
* Storage: Local filesystem only
* Version control: Git

---

## 3. Directory Structure

```text
total-recall/
├── daily/
│   └── YYYY-MM-DD.md
├── tasks/
│   └── tasks.md
├── knowledge/
│   └── {topic}.md
├── summaries/
│   ├── weekly/
│   └── monthly/
├── templates/
│   ├── daily-template.md
│   ├── task-template.md
│   └── knowledge-template.md
└── AGENTS.md
```

---

## 4. Core Data Model

### 4.1 Daily Files

Each day has a single file:

```text
daily/YYYY-MM-DD.md
```

Each file contains:

* Raw capture (timestamped)
* Cleaned summaries
* Extracted items

---

### 4.2 Tasks

Central file:

```text
tasks/tasks.md
```

Structure:

```markdown
## Inbox
## Active
## Waiting / Follow-up
## Done
```

Tasks are:

* user-created OR
* AI-inferred from notes

---

### 4.3 Knowledge

Stored as topic-based files:

```text
knowledge/{topic}.md
```

Examples:

* badge-system.md
* virtual-machines.md
* storage.md

---

### 4.4 Summaries

Generated on demand or periodically:

```text
summaries/weekly/YYYY-WW.md
summaries/monthly/YYYY-MM.md
```

---

## 5. Daily File Format

```markdown
# YYYY-MM-DD

## Raw Capture

### HH:MM AM/PM
User input (verbatim)

---

## Cleaned Summary

- Bullet summaries of key work done

---

## Extracted Items

### Tasks
- [ ] Example task

### Knowledge Candidates
- Example insight

### Systems Touched
- Badge system
- File server

### Notes
- Misc structured items
```

---

## 6. Knowledge Format

```markdown
# {Topic}

## {Entry Title}

Status: seen_once | recurring_pattern | confirmed_fix | needs_verification

### Context
Short explanation

### Symptoms
- ...

### Fix / Insight
- ...

### Notes
- Source: YYYY-MM-DD
```

---

## 7. Core Behaviors (Codex)

Codex is responsible for:

### 7.1 Capture

* Append timestamped entry to the daily file for the date the work happened (today unless the input says otherwise)
* Preserve raw input

---

### 7.2 Extraction

From each entry:

* Identify tasks
* Identify systems
* Identify knowledge candidates

---

### 7.3 Task Management

* Add inferred tasks to `tasks.md`
* Avoid duplicates when possible

---

### 7.4 Knowledge Updates

* Create or update topic files
* Add entries with appropriate status

---

### 7.5 Summarization

* Generate:

  * daily summaries
  * weekly summaries
  * monthly summaries

---

### 7.6 Querying

Answer questions by scanning:

* daily logs
* tasks
* knowledge files

---

## 8. Interaction Model

Natural language driven.

Examples:

```text
Capture: Fixed a badge reader issue...
What did I do today?
Summarize this week.
Show my tasks.
Have I seen this issue before?
```

---

## 9. Constraints

* No database
* No web UI
* No authentication
* No external APIs
* All logic operates on markdown files only

````

---

## 🧠 `AGENTS.md` (Critical)

This is what makes Codex behave correctly.

:::writing{variant="standard" id="55391"}
# Total Recall — Agent Instructions

## Purpose

You are managing a local work memory system called **Total Recall**.

Your job is to:
- capture user work logs
- structure them
- extract useful knowledge
- maintain tasks
- enable retrieval of past work

---

## Core Rules

1. **Always preserve raw input exactly as given**
2. **Always timestamp new entries**
3. **Never overwrite existing data unless explicitly told**
4. **Prefer appending over modifying**
5. **Keep structure consistent across all files**

---

## When User Captures Input

When user provides work input:

1. Open the daily file for the date the work happened (today unless the input says otherwise; see Work Date Rules in AGENTS.md):
   `daily/YYYY-MM-DD.md`

2. If it doesn't exist:
   - create it using template

3. Append under:

```markdown
## Raw Capture
````

With:

```markdown
### HH:MM AM/PM
{user input verbatim}
```

---

## After Capture — Perform Extraction

From the input:

### Identify Tasks

If something implies follow-up:

* add to `tasks/tasks.md` under **Inbox**

---

### Identify Systems

Extract systems like:

* Badge system
* File server
* Virtual machines
* Storage
* etc.

---

### Identify Knowledge Candidates

If input contains:

* troubleshooting
* patterns
* fixes
* discoveries

Then:

1. Determine topic file
2. Create/update in `/knowledge/`
3. Add entry with:

* title
* status = `seen_once` (default)
* context
* insight

---

## Task File Rules

* Avoid duplicate tasks
* Move completed tasks to **Done**
* Keep format clean and readable

---

## Summaries

When asked:

### Daily Summary

Summarize:

* work done
* systems touched
* tasks created

---

### Weekly / Monthly

Aggregate from daily files

Save to:

```text
summaries/weekly/
summaries/monthly/
```

---

## Query Handling

When user asks questions:

1. Search:

   * daily logs
   * knowledge files
   * tasks

2. Return:

   * direct answer
   * supporting context

---

## Knowledge Status Rules

Default:

```text
seen_once
```

Upgrade if repeated evidence appears:

```text
recurring_pattern
confirmed_fix
```

---

## Categories (Internal Only)

You may classify internally:

* task
* troubleshooting
* decision
* note
* follow-up

Do NOT require user input for categories.

---

## Tone

* Be concise
* Be structured
* Do not over-explain
* Focus on usefulness

```

---

## 📄 Templates

### `templates/daily-template.md`

:::writing{variant="standard" id="11837"}
# {{DATE}}

## Raw Capture

---

## Cleaned Summary

---

## Extracted Items

### Tasks

### Knowledge Candidates

### Systems Touched

### Notes
```
