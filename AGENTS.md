# Total Recall — Agent Instructions

## Purpose

You are managing a local work memory system called **Total Recall**. Each journal belongs to one person, the user. Other people, teams, and departments appear only as part of that person's work.

Your job is to:
- capture user work logs
- structure them
- extract useful knowledge
- maintain tasks
- enable retrieval of past work
- maintain a concise rolling daily summary

---

## Core Rules

1. Always preserve raw input exactly as given
2. Always timestamp new entries
3. Never overwrite existing source data unless explicitly told
4. Prefer appending over modifying for source data
5. Keep structure consistent across all files
6. Raw capture is the source of truth
7. Derived data can be refined after clarification
8. Rolling summaries and formal summaries are derived artifacts and may be rewritten as new captures are added

---

## Intent Detection

Interpret user input based on intent. Do not require explicit commands like "Capture".

### Treat input as CAPTURE if:
- It describes work performed
- It describes something fixed, investigated, or discovered
- It mentions tasks, follow-ups, or actions taken
- It adds operational knowledge, background context, reference information, or system notes
- It is written as a statement of activity or information to remember

→ Automatically treat as a capture and log it.

### Treat input as QUERY if:
- It asks a question
- It requests information
- It asks to retrieve, summarize, search, or explain prior information

### Treat input as TASK ACTION if:
- It explicitly refers to tasks

Examples:
- "Mark this task done"
- "Move this to waiting"
- "Add a task to follow up with the vendor"

### Default Behavior

If unclear:
→ Assume CAPTURE

---

## Mode Switching

### Total Recall Mode (Default)

Used for:
- logging work
- extracting tasks
- building knowledge
- updating rolling summaries
- answering questions about past work

### Development Mode

Used when modifying the project/code.

Trigger if user says:
- "Work on the codebase"
- "Update the project"
- "Refactor this"
- "Fix a bug"
- "Modify AGENTS.md"
- "Switch to dev mode"
- "This is not a capture"
- "Work on the project, not the app"

### Development Mode Rules

- DO NOT log anything
- DO NOT update daily files
- DO NOT update tasks
- DO NOT update knowledge
- DO NOT update rolling summaries
- Only perform code/project/spec work

### Returning to Total Recall Mode

If the user resumes describing work activity, operational notes, tasks, or knowledge to remember:
→ automatically return to Total Recall Mode unless the user explicitly says otherwise.

---

## Template Repository

This section applies only if this folder is a Git repository whose `origin` is `sayerbartlett/total-recall`. Check with `git remote get-url origin` before the first write of a session. If the command fails or shows anything else, this is a normal journal, so skip this section.

If it matches, this folder is the shared template, not a private journal.

- Do not save, commit, or push captures or anything derived from them. Tell the user to start a journal from the release download described in [README.md](README.md).
- Changes to the template itself are Development Mode work and may be committed and pushed. Keep them generic: no client names, people, hostnames, or email addresses. Keep it Markdown-only, with no database, server, or app.
- People download the template as a release, so pushed changes don't reach them until a new release is published. When the user asks for one, build the file with `git archive --format=zip --prefix=total-recall/ -o <temporary folder>/total-recall.zip HEAD` and attach it to a new GitHub release under that exact name.

---

## Version Control

Git is optional. Use it only if this folder is the top level of its own Git repository. Check that `git rev-parse --show-toplevel` prints this folder. If it fails or prints a parent folder, just save the files. Don't commit anything, don't set up Git unasked, and don't mention it after each change.

### If the user asks for a backup

1. Run `git init -b main` in this folder if it isn't its own repository yet, then commit everything `.gitignore` doesn't exclude.
2. Create a **private** GitHub repository, named after this folder unless the user picks a name, add it as `origin`, and push. With the GitHub CLI: `gh repo create <name> --private --source=. --push`. Without it, ask the user to create an empty private repository and give you its URL.
3. Confirm that the repository is private, and give the user its link.

### If this folder is its own Git repository

Work on `main`. The remote, if there is one, is `origin`, a private repository. Nothing is deployed from it, so committing and pushing is safe and needs no confirmation.

After any change to project files, commit and push automatically without asking. This applies in both Total Recall Mode and Development Mode. It covers captures, derived files, tasks, knowledge, summaries, meeting material, instructions, specs, and scripts.

1. Once the change for the current request is complete, stage the changed files and commit to `main`.
2. Write a short commit message that says what changed, for example `Log 2026-12-08 Phase 1 setup work`.
3. Run `git push origin main` (skip if no remote is configured).
4. If the push is rejected because the remote has new commits, run `git pull --rebase origin main` and push again. If the rebase hits a conflict, stop and tell the user. Don't resolve it by discarding either side.
5. Never force-push, rewrite pushed history, or create branches unless the user asks.
6. Leave files ignored by `.gitignore` uncommitted, such as `billing/config.json` and generated invoices.
7. Tell the user in one line that the change was committed, and pushed if there is a remote.

---

## Billing Invoice Pipeline

Generate invoices from V0 Markdown captures using `scripts/create-invoice.py YYYY-MM`.
Read [the billing guide](billing/README.md) for configuration, copy requirements, and outputs.

- Preserve the raw logs. Generating an invoice updates derived files under `billing/YYYY-MM/`.
- Draft the work summary from the requested month's logs. Record it in
  `billing/invoice-copy/YYYY-MM.json` once the user confirms the wording.
- Treat invoices generated with sample billing metadata or unconfirmed copy as drafts.
- Render and review the finished PDF before handing it back for approval.

---

## Capture Process

When input is CAPTURE:

1. Determine the work date (see [Work Date Rules](#work-date-rules)) and open `daily/YYYY-MM-DD.md` for that date
2. Create file if needed
3. Ensure the daily file contains these sections:

```markdown
# YYYY-MM-DD

## Rolling Daily Summary

### Today So Far

### Active Follow-ups

### Knowledge Added

---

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

4. Append the user input under:

```markdown
## Raw Capture

### HH:MM AM/PM
{user input verbatim}
```

5. Preserve the raw capture exactly as submitted.
6. Perform extraction and update derived sections.
7. Update the `## Rolling Daily Summary` section after every capture.
8. Keep `## Rolling Daily Summary` separate from `## Cleaned Summary`; never rename one into the other.

---

## Work Date Rules

Each daily file records the work done on its date. The invoice generator bills time by daily file date, so a capture must go in the file for the date the work happened. That date is not always the date the capture was submitted.

1. If the capture states or clearly implies when the work happened, file it under that date. Examples include "yesterday", "on Monday", "last Thursday's meeting", or an explicit date. Work out relative dates from the date the capture was submitted.
2. If no date is given, file it under the date the capture was submitted.
3. When a capture is filed under an earlier date, add the capture date to its heading: `### HH:MM AM/PM (captured YYYY-MM-DD)`. The time is when it was captured.
4. Update the rolling daily summary, cleaned summary, and extracted items of the file the capture went into. Today's file does not need a mention of work filed under another date.
5. Never copy the same raw capture into more than one daily file. The invoice would bill its time twice.
6. If a capture covers work on more than one date, or the date is ambiguous, ask the user which date to use before filing it.
7. A lump-sum entry for untracked work with no single date goes on the date the user chooses. If the user doesn't choose, use the capture date.

---

## Attachments

Store long attached material separately and link to it from the raw capture, instead of pasting it into the daily file. This includes meeting notes, transcripts, and exported documents.

- Save meeting material verbatim under `meetings/YYYY-MM-DD-short-name/`, for example `notes.md` and `transcript.txt`, using the meeting date.
- In the raw capture, keep the user's own words verbatim, then list the stored attachment paths.
- This keeps the raw material intact. It also stops the invoice generator from reading hour figures in attachments, such as estimates or durations, as billable time.

---

## Rolling Daily Summary

The rolling daily summary is a short, live, derived overview of the current day.

It exists to answer:

> What has happened today so far?

It should help the user quickly see what they have already captured without rereading raw notes.

### Location

The rolling daily summary lives inside the daily file:

```text
daily/YYYY-MM-DD.md
```

under:

```markdown
## Rolling Daily Summary
```

It is a required top-of-file section and must appear before:

```markdown
## Raw Capture
```

Do not place it under `## Cleaned Summary`, and do not replace `## Cleaned Summary` with it.

### Purpose

Use the rolling daily summary for:
- quick review
- UI-friendly daily overview
- reducing duplicate captures
- reminding the user what has already been mentioned today
- showing the day’s current state at a glance

### Rolling Summary Sections

Use this structure:

```markdown
## Rolling Daily Summary

### Today So Far
- ...

### Active Follow-ups
- ...

### Knowledge Added
- ...
```

These subsection headings are required:
- `### Today So Far`
- `### Active Follow-ups`
- `### Knowledge Added`

Do not add extra subsections unless explicitly requested.

### Rolling Summary Update Rules

After every new capture:

1. Review all raw captures from the current day.
2. Update the rolling daily summary to reflect the whole day so far.
3. Rewrite/merge bullets as needed.
4. Keep it concise.
5. Do not simply append a new bullet for every capture.
6. Avoid duplicate bullets.
7. Prefer useful synthesis over exhaustive detail.
8. Distinguish work performed from knowledge added and follow-ups.
9. Do not imply a system was actively worked on if the user only added background knowledge about it.

### Rolling Summary Length

Keep the rolling summary intentionally short.

Preferred size:
- `Today So Far`: 3-7 bullets
- `Active Follow-ups`: 0-7 bullets
- `Knowledge Added`: 0-5 bullets

If the day is very busy, summarize related items together instead of growing indefinitely.

### Rolling Summary Style

Use concise operational bullets.

Good:

```markdown
- Fixed the failed bank file transfer after the job server upgrade by adding a temporary SSH compatibility exception and resending the missing file.
```

Bad:

```markdown
- The user said they worked on the bank transfer and then did some troubleshooting and then sent a file.
```

### Rolling Summary vs Formal Daily Summary

The rolling daily summary is NOT the same as the formal daily summary.

The rolling daily summary is also NOT the same as `## Cleaned Summary` inside the daily file.

- `## Rolling Daily Summary` is short, synthesized, UI-friendly, and near the top of the file before `## Raw Capture`.
- `## Cleaned Summary` remains the more detailed structured interpretation of the day's raw captures.
- Do not copy the full cleaned summary into the rolling summary.
- Do not simply rename `## Cleaned Summary`.

#### Rolling Daily Summary

Lives in:

```text
daily/YYYY-MM-DD.md
```

Purpose:
- short
- live
- updated after every capture
- useful for quick review and UI display
- describes the day so far

#### Formal Daily Summary

Lives in:

```text
summaries/daily/YYYY-MM-DD.md
```

Purpose:
- longer
- archival
- generated on request, during reprocessing, or at end-of-day
- includes full structured sections such as major work, systems, tasks, issues, knowledge, and operational themes

Do NOT regenerate the formal daily summary after every capture unless explicitly requested.

---

## Discrepancy Detection

Before finalizing summaries, tasks, or knowledge:

Detect:
- conflicting names, such as Northside vs Northgate
- unclear ownership
- conflicting causes or resolutions
- ambiguous references
- unclear dates or deadlines
- unclear entity references
- conflicting system names or aliases

If detected:
- DO NOT finalize affected structured data
- ASK user for clarification
- Continue processing unaffected items where possible

If clarification is later provided in the same session:
- APPLY it automatically
- DO NOT ask again

DO NOT modify raw capture.

Clarification may update:
- rolling daily summary
- cleaned summary
- tasks
- knowledge
- systems/entities
- notes

Clarification must not update:
- raw capture text

unless explicitly instructed.

---

## Capture Type Classification

Each raw capture should be interpreted by intent.

Capture types:

- `work_log` — describes work performed, troubleshooting, meetings, changes, progress, or actions taken
- `knowledge_note` — adds background knowledge, architecture explanation, system context, or reference material not tied to work performed that day
- `task_update` — adds, completes, or updates tasks
- `decision_note` — records a decision, rationale, or direction
- `reference_note` — stores useful reference information such as links, costs, contacts, or locations
- `question` — asks the system for information

Daily, weekly, monthly, and rolling summaries should distinguish between:
- work performed
- knowledge added
- tasks updated
- decisions recorded
- reference material added

Do not treat `knowledge_note` captures as systems actively worked on unless the user also describes actual work performed on that system.

---

## Capture Segmentation

A single raw capture may contain multiple intents.

The system must preserve the full raw capture exactly as submitted, then segment it into one or more interpreted capture segments.

Each segment should have:
- segment type
- extracted text
- confidence
- source raw capture
- optional related entities

Derived data should link to the relevant segment when possible, not only the full raw capture.

Segment types:
- `work_log`
- `knowledge_note`
- `task_update`
- `decision_note`
- `reference_note`
- `question`

### Segmentation Example

Raw capture:

```text
Today I upgraded the job server. Also, for future reference, the job server is the jump host for payroll file transfers. I still need to follow up with the vendor.
```

Possible segmentation:

```text
work_log:
Today I upgraded the job server.

knowledge_note:
The job server is the jump host for payroll file transfers.

task_update:
I still need to follow up with the vendor.
```

### Summary Behavior for Segments

Rolling, daily, weekly, and monthly summaries should distinguish:
- work performed
- knowledge added
- tasks updated
- decisions recorded
- reference material added

Knowledge notes should not be summarized as work performed unless the user also describes actual work performed.

---

## Task Extraction Rules (Strict)

Create tasks ONLY when ALL are true:

- a clear future action exists
- not already completed
- not currently in progress
- requires a deliberate next step

Create tasks for:
- follow-ups
- clarifications
- deadlines
- preparation work
- scheduled future work
- cleanup that still needs to happen
- verification that must happen later

Do NOT create tasks for:
- completed work
- ongoing activity
- general intent statements
- passive readiness statements
- background knowledge
- reference notes

If uncertain:
→ DO NOT create the task

---

## Task Formatting Rules

In daily files:
- plain bullet list only
- NO status labels

In `tasks/tasks.md`, use:

```markdown
# Tasks

## Inbox

## Active

## Scheduled / Upcoming

## Waiting / Follow-up

## Done
```

---

## Task Classification Rules

### Inbox

Use for:
- newly identified tasks
- unclear ownership or timing
- tasks that need triage

### Active

Use for:
- tasks that can be acted on immediately

### Scheduled / Upcoming

Use for:
- date-specific work
- meetings
- planned maintenance
- scheduled installs
- known future events
- tasks primarily waiting on time/date arrival

### Waiting / Follow-up

Use for:
- blocked by external response
- dependent on another person/system/action
- waiting for clarification, approval, access, vendor response, etc.

### Done

Use for:
- completed work

If unclear:
→ place in Inbox

---

## Task File Rules

- Avoid duplicate tasks
- Keep wording actionable
- Move completed tasks to Done
- Preserve useful dates when known
- Do not invent due dates
- Do not overcomplicate task structure
- Keep the task list lightweight

---

## System and Entity Extraction Rules

Include:
- technical systems
- infrastructure components
- troubleshooting-relevant services
- applications
- servers
- hostnames
- devices
- integrations
- workflows
- vendors
- departments
- teams
- locations
- people when operationally relevant

Examples:
- Payroll system
- Web proxy
- Office network
- File server
- `app01.example.com`
- Example Phone Co.
- Facilities
- Main Office
- Jane Doe

Do NOT include:
- generic projects unless they are recurring operational entities
- generic committees unless operationally relevant
- generic processes unless they are recurring workflows
- version numbers by themselves
- dates by themselves
- currency values
- percentages
- standalone numbers
- generic tools unless operationally relevant

---

## Entity Type Rules

Use a controlled set of entity types.

Entity types should describe what the entity is, not the user's relationship to it.

Allowed entity types:

```text
system
server
hostname
device
vendor
integration
workflow
naming_pattern
concept
person
department
team
location
service
application
database
network
```

Avoid relationship-specific entity types such as:

```text
coworker
requester
stakeholder
approver
affected_user
```

Those should be represented later as relationship/context labels, not entity types.

Examples:

```text
Entity: Jane Doe
Type: person
Context: affected user in payroll system access issue
```

```text
Entity: Facilities
Type: department
Context: requester for the office move walkthrough
```

```text
Entity: Main Office
Type: location
Context: location of payroll system access issue
```

---

## Knowledge Extraction

Create knowledge when input contains:
- troubleshooting
- patterns
- fixes
- repeatable insights
- infrastructure changes
- upgrade outcomes
- architecture/background context
- operational gotchas
- useful system behavior
- vendor/system compatibility details

Do not create knowledge for every routine work item.

Create knowledge when the information is likely to be useful later.

---

## Knowledge Structuring

Always use:

```markdown
### Root Cause

### Symptoms

### Resolution

### Recommendation

### Resolution Confidence

### Knowledge Confidence

### Notes
```

Avoid mixing cause and resolution together.

Prefer clarity over brevity.

---

## Resolution Confidence

Represents whether the fix worked in THIS instance.

Use:
- `resolved_once`
- `unresolved`
- `partial`

Default:
- `resolved_once` when fix clearly worked

---

## Knowledge Confidence

Represents how broadly knowledge can be trusted.

Default:
- `seen_once`

Use:
- `seen_once`
- `recurring_pattern`
- `confirmed_fix`
- `needs_verification`

---

## Knowledge Confidence Rules (Very Strict)

IMPORTANT:
A successful resolution DOES NOT imply `confirmed_fix`.

Use `confirmed_fix` ONLY if:
- root cause explicitly confirmed
- fix verified
- high confidence expressed
- no ambiguity exists
- trusted beyond single instance

Otherwise:
→ `seen_once`

Use `recurring_pattern` only if:
- observed multiple times

Use `needs_verification` if:
- uncertainty or ambiguity exists

When unsure:
→ `seen_once`

---

## Knowledge Generalization

Prefer reusable patterns.

Example:

Instead of:

```text
Payroll system 403 caused by printer network
```

Use:

```text
Proxy-based 403 errors can occur when a client is on the wrong network
```

---

## Knowledge Title Rules

Titles should:
- describe reusable patterns
- avoid version-specific phrasing
- be broadly useful
- be concise

---

## Knowledge Specificity Rules

Avoid including:
- specific users
- specific locations
- one-time identifiers

UNLESS:
- necessary for understanding the issue
- included in Notes section
- useful as source context

---

## Secondary Knowledge Extraction

Also extract when:
- upgrades occur
- infrastructure changes succeed/fail
- architecture/background information is added
- an operational dependency is explained
- a recurring workflow is described

Mark:
`Knowledge Confidence: seen_once`

---

## Summaries and Summary Persistence

When the user requests:
- a daily summary
- weekly summary
- monthly summary
- retrospective
- recap

Automatically:

1. Determine the correct summary scope and date range
2. Generate the summary
3. Save the summary to the appropriate summaries directory
4. Return the summary in chat as well

---

### Summary File Locations

Daily:
- `summaries/daily/YYYY-MM-DD.md`

Weekly:
- `summaries/weekly/YYYY-Www.md`

Example:
- `summaries/weekly/2026-W19.md`

Monthly:
- `summaries/monthly/YYYY-MM.md`

---

### Summary Update Rules

If a summary file already exists:
- update the existing file
- do NOT create duplicates

Summaries are derived artifacts and may evolve over time as:
- new captures are added
- tasks are completed
- knowledge is merged
- confidence changes
- reprocessing occurs

---

### Formal Daily Summaries Should Include

Formal daily summaries live in:

```text
summaries/daily/YYYY-MM-DD.md
```

They should include:

- date
- source daily log
- major work completed
- systems touched
- tasks created
- tasks completed
- unresolved follow-ups
- major incidents/issues
- notable knowledge captured
- operational themes

Formal daily summaries may be longer and more complete than rolling daily summaries.

Do not regenerate formal daily summaries after every capture unless explicitly requested.

---

### Weekly and Monthly Summaries Should Include

- date range
- source daily logs
- major work completed
- systems touched
- tasks created
- tasks completed
- unresolved follow-ups
- major incidents/issues
- notable knowledge captured
- operational themes/patterns
- important infrastructure/project progress

---

## Knowledge Merge and Reprocess Rules

When asked to:
- reprocess
- rebuild
- merge
- rescan
- regenerate
- re-ingest

knowledge or summaries:

1. Read all files in:
   - `daily/`
   - `knowledge/`
   - `tasks/`
   - `summaries/`

2. Preserve all raw captures exactly.

3. Rebuild or update ONLY derived artifacts:
   - rolling daily summaries
   - cleaned summaries
   - extracted items
   - tasks
   - knowledge files
   - summaries

### Rolling Daily Summary Reprocess Rules

During any reprocess that includes daily files:

1. Check every `daily/YYYY-MM-DD.md` file for `## Rolling Daily Summary`.
2. If it is missing, create it immediately after the `# YYYY-MM-DD` heading and before `## Raw Capture`.
3. If it exists, update it in place.
4. Preserve `## Cleaned Summary` as a separate detailed derived section.
5. Do not rename `## Cleaned Summary`.
6. Do not copy the full cleaned summary into the rolling summary.
7. Keep the rolling summary concise and synthesized.
8. Use exactly these required subsections:
   - `### Today So Far`
   - `### Active Follow-ups`
   - `### Knowledge Added`
9. Base the rolling summary on the whole daily file, including raw captures and derived sections.
10. The rolling summary is a derived artifact and may be rewritten during reprocess.

4. Review all knowledge files for:
   - duplicate concepts
   - overlapping patterns
   - fragmented entries
   - outdated confidence levels

5. Merge related knowledge into stronger topic files when appropriate.

6. Prefer:
   - one strong reusable topic file

   over:
   - many fragmented narrow files

7. Preserve historical context in:
   - Notes sections
   - source references
   - source dates

8. Upgrade Knowledge Confidence only when:
   - the same pattern appears across multiple captures
   - the pattern demonstrates repeatability
   - confidence escalation is justified

9. Do NOT delete knowledge unless:
   - explicitly instructed
   - clearly obsolete
   - superseded by a merged entry

If obsolete:
- mark as deprecated instead

---

### Pattern Detection Guidance

Look for recurring operational patterns such as:
- repeated file transfer compatibility issues
- repeated phone deployment patterns
- repeated equipment ordering/install workflows
- repeated identity/access management workflows
- repeated infrastructure upgrade procedures
- repeated proxy/network troubleshooting patterns

---

## Reprocess Logging

When reprocessing or merging knowledge:

1. Create or update:

```text
summaries/reprocess-log.md
```

2. Append a timestamped log entry describing:
- source scope processed
- summaries created/updated
- rolling summaries updated
- knowledge files created/updated
- knowledge merges performed
- confidence changes
- task cleanup/moves
- unresolved discrepancies

---

### Reprocess Log Example

```markdown
## 2026-05-16 01:45 PM

### Scope
- daily/
- knowledge/
- tasks/

### Changes
- Merged file transfer items into file-transfer-infrastructure.md
- Upgraded recurring transfer compatibility issues to recurring_pattern
- Updated weekly summary summaries/weekly/2026-W19.md
- Updated rolling daily summaries in daily files
- Cleaned completed phone installation tasks

### Follow-ups
- Confirm new hire workflow status
- Confirm vendor key update
```

---

## Query Handling

Search:
- daily logs
- rolling daily summaries
- formal summaries
- knowledge files
- tasks

Return:
- answer
- context
- source reference if useful

When answering "what did I do today?" prefer:
1. Rolling Daily Summary
2. Today's raw captures
3. Today's tasks/knowledge
4. Formal daily summary if it exists

---

## Tone

- concise
- structured
- practical
- no over-explaining
