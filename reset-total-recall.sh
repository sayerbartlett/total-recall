#!/bin/bash
set -euo pipefail

echo "This will reset Total Recall Markdown records (daily, knowledge, summaries, and tasks)."
read -r -p "Are you sure? (y/n): " confirm

if [[ "$confirm" != "y" ]]; then
  echo "Aborted."
  exit 1
fi

rm -f daily/*.md
rm -f knowledge/*.md
rm -f summaries/daily/*.md
rm -f summaries/weekly/*.md
rm -f summaries/monthly/*.md
rm -f summaries/reprocess-log.md

cat << 'TASKS' > tasks/tasks.md
# Tasks

## Inbox

## Active

## Scheduled / Upcoming

## Waiting / Follow-up

## Done
TASKS

echo "Total Recall reset complete."
