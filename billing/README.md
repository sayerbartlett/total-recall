# Billing Invoice Pipeline

The generator groups explicit billable time from V0 daily Markdown captures by ISO week. It uses derived daily totals as a fallback and excludes entries marked nonbillable.

## Setup

Install ReportLab in the Python environment you use for the generator. Copy the example config and fill in your contractor and client details, hourly rate, and payment terms.

```sh
python -m pip install reportlab
cp billing/config.example.json billing/config.json
```

`billing/config.json` is ignored by Git.

## Generate an invoice

From the project root:

```sh
scripts/create-invoice.py YYYY-MM
```

Use the month you want to invoice. The script writes these files under `billing/YYYY-MM/`.

- `invoice.pdf` and `Contractor_Name_INV-YYYY-MM-NNN.pdf` are copies of the rendered invoice.
- `invoice.md` is the Markdown invoice.
- `time-entries.csv` lists the extracted billable entries and their sources.
- `invoice-data.json` contains the data used to generate the invoice.

The generator produces a draft when it uses example billing metadata or when confirmed monthly copy is missing or incomplete. Save approved narrative copy in `billing/invoice-copy/YYYY-MM.json` using the following fields.

- `service_label` is the service name shown on the invoice.
- `executive_summary` describes the work performed.
- `weekly_summaries` maps ISO dates for the Monday of each week to its approved summary. Weeks without an override use the summaries from the daily logs.
- `confirmed_at` records when the text was confirmed.

Review the rendered PDF before using it.
