# Total Recall

A personal work journal you keep by talking to Codex or Claude Code. Tell it what you worked on, and it files that into daily logs, a to-do list and knowledge notes. Later, ask it to find past work, look up how you fixed something or write a summary.

Everything is stored as Markdown files in your journal folder. There's no app, database or server.

## Get started

You need Codex or Claude Code.

1. Download [total-recall.zip](https://github.com/sayerbartlett/total-recall/releases/latest/download/total-recall.zip) and unzip it.
2. Open the folder in Codex or Claude Code and describe your work.

Each journal is for one person. To keep separate journals of your own, such as one per client, unzip another copy.

## How to use it

The idea is to give the agent the context of all the work you do. It turns that into daily logs, knowledge notes and a to-do list, and you can search all of it over time. The more you tell it, the more it can find for you later.

There are no special commands. Tell it something and it logs it. Ask a question and it answers from your journal. If something is unclear, it asks you.

### Tell it what you did

Do this at the end of the day, or as you go. Write or dictate it the way you'd tell a coworker. It doesn't need to be organized.

> Here's what I did today. I finished the budget review with Dana. Two of my expense reports got sent back because finance now needs a project code on each one, so I added the codes and resubmitted them. I also met with the vendor about renewing our contract, and I need to send them our headcount by Friday.

From that, the agent:

- saves your exact words in today's log, with a short summary
- adds "send the vendor our headcount" to your to-do list, due Friday
- writes a knowledge note that expense reports need a project code, so you can find it next time

Include the details you'd want later: what went wrong, what fixed it, who was involved, what you decided and what's left to do. If you're catching up on an earlier day, say which day it was. If you plan to [create invoices](billing/README.md), say how long things took.

You can also give it background that isn't tied to a day's work, such as how a process works, what a client prefers or who to contact about something.

### Ask about past work

- "What did I do this week?"
- "Have I seen this problem before?"
- "Why did my expense reports get sent back?"
- "What did we decide about the vendor contract?"

### Keep your to-do list current

- "What's on my to-do list?"
- "I sent the vendor our headcount, so mark that done."
- "Remind me to follow up with Dana next Tuesday."

Reminders go on your to-do list. The agent only runs while you're talking to it, so it can't alert you. Ask for the list when you start your day.

### Get a summary

Ask for a daily, weekly or monthly summary. The agent saves each one in `summaries/`.

- "Summarize this week."
- "Write a summary for March that I can use in my review."

## What's in the folder

| Path | Contents |
|---|---|
| `daily/` | One log per day, with your original words kept as written |
| `tasks/tasks.md` | Open, waiting and finished tasks |
| `knowledge/` | Fixes, patterns and background worth reusing |
| `summaries/` | Daily, weekly and monthly summaries |
| `billing/` | Optional monthly invoices built from the hours in your logs. See the [billing guide](billing/README.md). |
| `AGENTS.md` | The instructions the agent follows. Edit this to change how your journal works. |
| `design_specs/` | Design notes for the journal |

## Back up to GitHub

This is optional. Without it, your journal exists only on your computer. If you have Git and a GitHub account, ask the agent:

> Back this journal up to a private GitHub repository.

After that, the agent saves each change there too. Keep the repository private, because your notes may include sensitive details.

## License

[MIT](LICENSE)
