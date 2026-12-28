# Total Recall — High-Level Design Specification

## 1. Vision

**Total Recall** is a work-focused memory system that helps one person capture, structure, and retrieve what they learn at work with minimal friction.

It transforms daily work activity into a continuously growing, searchable knowledge base—capturing not just what was done, but how, why, and what was learned.

> Core idea:
> *A work journal that becomes a searchable memory of your work.*

---

## 2. Goals

### 2.1 Primary Goals

* Capture daily work activity with **low friction (especially via voice)**
* Preserve **raw human input** as the source of truth
* Convert raw notes into:

  * structured summaries
  * tasks
  * knowledge entries
* Build a **long-term knowledge base** from real work
* Enable natural language queries over accumulated experience
* Support both:

  * real-time capture (throughout the day)
  * end-of-day reflection (daily interview)

---

### 2.2 Secondary Goals

* Generate insights over time:

  * what work is being done
  * recurring issues
  * time distribution
* Write down useful details that would otherwise live only in your head

---

## 3. Non-Goals

Total Recall is explicitly **NOT**:

* A shared or multi-user system
* A project management system (Jira)
* A formal documentation platform (Confluence)
* A change management system
* A rigid structured data entry system
* A system that requires manual categorization or organization

> The system prioritizes **capture first, structure later**.

---

## 4. Core Principles

### 4.1 Capture First, Organize Later

Users should not need to structure their input. The system handles extraction and organization.

### 4.2 Preserve Raw Input

All dictated or typed input is stored verbatim with timestamps.

### 4.3 Minimize Friction

No required forms, categories, or rigid workflows.

### 4.4 AI as Interpreter

The system interprets and structures data after capture:

* tasks
* systems
* knowledge
* follow-ups

### 4.5 Incremental Knowledge Growth

Knowledge emerges over time through repeated observations and usage.

---

## 5. Core Workflows

### 5.1 Real-Time Capture (Throughout the Day)

User inputs (voice or text):

> “Fixed a badge reader issue, might be related to duplicate card records.”

System:

* timestamps entry
* stores raw input
* optionally extracts:

  * tasks
  * systems
  * knowledge candidates

---

### 5.2 Daily Interview (End-of-Day)

System prompts:

> “What did you work on today?”

User dictates freely.

System:

* asks follow-up questions as needed
* generates:

  * daily summary
  * tasks
  * knowledge candidates
  * systems touched

---

### 5.3 Retrieval / Query

User asks:

> “Have I seen this issue before?”

System:

* searches across:

  * daily logs
  * knowledge files
  * tasks
* returns contextual answer with references

---

### 5.4 Task Management

Tasks come from:

* explicit user input
* inferred follow-ups from notes

Stored centrally and linked back to source entries.

---

### 5.5 Knowledge Extraction

Raw notes are processed into structured knowledge.

Example:

Raw:

> “Badge issue caused by duplicate card records.”

Becomes:

```markdown
## Duplicate card records can cause badge issues

Status: seen_once

Symptoms:
- Badge not working
- User appears valid

Fix:
- Check for duplicate active card records
```

---

## 6. Data Model Concepts

### 6.1 Raw Entries

* Timestamped
* Stored verbatim
* Source of truth

---

### 6.2 Derived Data

Generated from raw entries:

* Summaries
* Tasks
* Knowledge entries
* Tags (systems, people, etc.)

---

### 6.3 Knowledge Status (Maturity)

Each knowledge item may have a status:

```text
raw_observation
seen_once
recurring_pattern
confirmed_fix
needs_verification
deprecated
```

---

### 6.4 Categories (Inferred)

The system may infer categories:

* note
* task
* troubleshooting
* decision
* change
* follow-up

Users are **not required to assign these**.

---

## 7. Metrics (Future Capability)

Over time, the system can generate:

* Time spent by system or domain
* Most frequent issues
* Recurring patterns
* Task completion rates
* Systems touched per week/month
* Knowledge growth over time

Metrics can be derived from the Markdown logs.

---

## 8. Local Files and Codex

* Markdown-based system
* Directory structure:

  * `/daily`
  * `/tasks`
  * `/knowledge`
  * `/summaries`
* Codex/agent interprets commands and manages files
* Natural language interaction
* Timestamped entries
* Basic extraction and summaries

---

## 9. Storage Approach (v0)

* Markdown files as source of truth
* Structured directories:

```text
/daily/YYYY-MM-DD.md
/tasks/tasks.md
/knowledge/{topic}.md
/summaries/{timeframe}.md
```

---

## 10. Interaction Model (v0)

Natural language-driven:

Examples:

```text
Capture: Fixed badge issue...
What did I do today?
Summarize this week.
Show my tasks.
Have I seen this before?
```

Commands are interpreted by Codex via instruction files (e.g., `AGENTS.md`).

---

## 11. Naming

### Primary Name

* **Total Recall**

### Alternative Names

* RecallOps
* WorkMemory
* OpsMemory
* Breadcrumb
* ContextBase

---

## 12. Key Risks / Open Questions

* How aggressive should knowledge extraction be?
* When does “raw note” become “trusted knowledge”?
* How to prevent noisy or low-quality knowledge accumulation?
* How to balance automation vs user control?

---

## 13. Summary

Total Recall is a system designed to:

* Capture real work as it happens
* Preserve raw human knowledge
* Convert it into structured, reusable memory
* Enable powerful retrieval across time

It prioritizes:

> **Speed of capture > structure at input > intelligence at retrieval**
