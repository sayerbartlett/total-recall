#!/usr/bin/env python3
"""
Generate a polished monthly invoice from Total Recall V0 daily markdown files.

Usage:
    scripts/create-invoice.py 2026-06
"""

from __future__ import annotations

import argparse
import csv
import json
import os
import re
import shutil
import sys
import textwrap
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
BUNDLED_PYTHON = Path.home() / ".cache/codex-runtimes/codex-primary-runtime/dependencies/python/bin/python3"

try:
    from reportlab.lib import colors
    from reportlab.lib.enums import TA_LEFT, TA_RIGHT
    from reportlab.lib.pagesizes import letter
    from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
    from reportlab.lib.units import inch
    from reportlab.platypus import (
        BaseDocTemplate,
        Frame,
        PageTemplate,
        Paragraph,
        Spacer,
        Table,
        TableStyle,
    )
except ImportError as exc:  # pragma: no cover - exercised in local environments only
    if BUNDLED_PYTHON.exists() and Path(sys.executable).resolve() != BUNDLED_PYTHON.resolve():
        os.execv(str(BUNDLED_PYTHON), [str(BUNDLED_PYTHON), *sys.argv])
    raise SystemExit(
        "Missing ReportLab. Use the bundled Codex Python runtime or install it with "
        "`python3 -m pip install reportlab`."
    ) from exc


DAILY_DIR = ROOT / "daily"
BILLING_DIR = ROOT / "billing"
CONFIG_PATH = BILLING_DIR / "config.json"
EXAMPLE_CONFIG_PATH = BILLING_DIR / "config.example.json"
INVOICE_COPY_DIR = BILLING_DIR / "invoice-copy"


NUMBER_WORDS = {
    "zero": Decimal("0"),
    "one": Decimal("1"),
    "two": Decimal("2"),
    "three": Decimal("3"),
    "four": Decimal("4"),
    "five": Decimal("5"),
    "six": Decimal("6"),
    "seven": Decimal("7"),
    "eight": Decimal("8"),
    "nine": Decimal("9"),
    "ten": Decimal("10"),
    "eleven": Decimal("11"),
    "twelve": Decimal("12"),
    "half": Decimal("0.5"),
    "half an": Decimal("0.5"),
    "half a": Decimal("0.5"),
    "a half": Decimal("0.5"),
    "another": Decimal("1"),
    "an": Decimal("1"),
    "a": Decimal("1"),
}

NON_BILLABLE_PATTERNS = [
    re.compile(pattern, re.IGNORECASE)
    for pattern in [
        r"not\s+logging\s+any\s+hours",
        r"not\s+log(?:ging)?\s+hours",
        r"no\s+hours\s+should\s+be\s+logged",
        r"no\s+hours?\s+(?:for|should)",
        r"not\s+work\s+done",
        r"non[- ]billable",
    ]
]

WORK_TIME_HINT = re.compile(
    r"\b(spent|count|counted|logging|logged|log|add|bill|billable|work|worked|time|assist(?:ed|ing)?|support(?:ed|ing)?|meeting|check[- ]?in|call)\b",
    re.IGNORECASE,
)

TIME_VALUE_RE = re.compile(
    r"\b(?P<num>half\s+an|half\s+a|a\s+half|\d+(?:\.\d+)?|zero|one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|half|another|an|a)\s+"
    r"(?P<more>more\s+)?"
    r"(?P<unit>hours?|hrs?|minutes?|mins?)\b",
    re.IGNORECASE,
)

MIXED_HOUR_RE = re.compile(
    r"\b(?P<whole>\d+(?:\.\d+)?|one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve)"
    r"\s+and\s+a\s+half\s+(?P<unit>hours?|hrs?)\b",
    re.IGNORECASE,
)

HOUR_AND_A_HALF_RE = re.compile(
    r"\b(?P<prefix>another|an|a|one)\s+(?:hour|hr)\s+and\s+a\s+half\b",
    re.IGNORECASE,
)

DAILY_TOTAL_RE = re.compile(
    r"\b(?:counted|logged|work time counted:?|day'?s total(?: to)?|bringing(?: the)? day total to|bringing .*? total to|total(?: work)?(?: time)?(?: counted)?[: ]+)\s*"
    r"(?P<num>\d+(?:\.\d+)?|zero|one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|half)"
    r"\s*(?:total\s*)?(?P<unit>hours?|hrs?|minutes?|mins?)",
    re.IGNORECASE,
)


@dataclass
class TimeEntry:
    entry_date: date
    hours: Decimal
    description: str
    source_path: str
    source_time: str
    confidence: str = "explicit_raw_capture"


@dataclass
class DayData:
    day: date
    path: Path
    entries: list[TimeEntry] = field(default_factory=list)
    summary_bullets: list[str] = field(default_factory=list)
    derived_total: Decimal | None = None

    @property
    def total_hours(self) -> Decimal:
        if not self.entries:
            return Decimal("0")
        return sum((entry.hours for entry in self.entries), Decimal("0"))


def money(value: Decimal | None) -> str:
    if value is None:
        return "TBD"
    return f"${value.quantize(Decimal('0.01'), rounding=ROUND_HALF_UP):,.2f}"


def fmt_date(value: str | date) -> str:
    parsed = date.fromisoformat(value) if isinstance(value, str) else value
    return f"{parsed.strftime('%B')} {parsed.day}, {parsed.year}"


def fmt_service_period(start: str, end: str) -> str:
    start_date = date.fromisoformat(start)
    end_date = date.fromisoformat(end)
    if start_date.year == end_date.year and start_date.month == end_date.month:
        return f"{start_date.strftime('%B')} {start_date.day}-{end_date.day}, {start_date.year}"
    return f"{fmt_date(start_date)} to {fmt_date(end_date)}"


def fmt_service_month(month_key: str) -> str:
    year, month = parse_month(month_key)
    return date(year, month, 1).strftime("%B %Y")


def default_service_label(month_key: str) -> str:
    return f"Professional Services - {fmt_service_month(month_key)}"


def fmt_hours(value: Decimal) -> str:
    rounded = value.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    if rounded == rounded.to_integral():
        return str(int(rounded))
    return str(rounded.normalize())


def fmt_hours_tenth(value: Decimal) -> str:
    return str(value.quantize(Decimal("0.1"), rounding=ROUND_HALF_UP))


def parse_number(raw: str, unit: str) -> Decimal:
    normalized = re.sub(r"\s+", " ", raw.lower()).strip()
    value = NUMBER_WORDS.get(normalized)
    if value is None:
        value = Decimal(normalized)
    if unit.lower().startswith(("min",)):
        value = value / Decimal("60")
    return value


def parse_month(raw: str) -> tuple[int, int]:
    if not re.fullmatch(r"\d{4}-\d{2}", raw):
        raise SystemExit("Month must use YYYY-MM format, for example: 2026-06")
    year, month = raw.split("-")
    month_int = int(month)
    if month_int < 1 or month_int > 12:
        raise SystemExit("Month must be between 01 and 12.")
    return int(year), month_int


def month_dates(year: int, month: int) -> tuple[date, date]:
    start = date(year, month, 1)
    if month == 12:
        end = date(year + 1, 1, 1) - timedelta(days=1)
    else:
        end = date(year, month + 1, 1) - timedelta(days=1)
    return start, end


def load_config() -> dict[str, Any]:
    config_path = CONFIG_PATH if CONFIG_PATH.exists() else EXAMPLE_CONFIG_PATH
    with config_path.open("r", encoding="utf-8") as handle:
        config = json.load(handle)
    config["_source"] = str(config_path.relative_to(ROOT))
    config["_is_example"] = config_path == EXAMPLE_CONFIG_PATH
    return config


def load_invoice_copy(month_key: str) -> dict[str, Any]:
    copy_path = INVOICE_COPY_DIR / f"{month_key}.json"
    if not copy_path.exists():
        return {
            "_source": str(copy_path.relative_to(ROOT)),
            "_exists": False,
            "_confirmed": False,
            "_missing": ["executive_summary", "confirmed_at"],
        }

    with copy_path.open("r", encoding="utf-8") as handle:
        invoice_copy = json.load(handle)

    missing = []
    if not str(invoice_copy.get("executive_summary", "")).strip():
        missing.append("executive_summary")
    if not str(invoice_copy.get("confirmed_at", "")).strip():
        missing.append("confirmed_at")

    invoice_copy["_source"] = str(copy_path.relative_to(ROOT))
    invoice_copy["_exists"] = True
    invoice_copy["_confirmed"] = not missing
    invoice_copy["_missing"] = missing
    return invoice_copy


def section(markdown: str, heading: str) -> str:
    pattern = re.compile(
        rf"^## {re.escape(heading)}\s*$\n(?P<body>.*?)(?=^## |\Z)",
        re.MULTILINE | re.DOTALL,
    )
    match = pattern.search(markdown)
    return match.group("body").strip() if match else ""


def subsection(markdown: str, heading: str) -> str:
    pattern = re.compile(
        rf"^### {re.escape(heading)}\s*$\n(?P<body>.*?)(?=^### |\Z)",
        re.MULTILINE | re.DOTALL,
    )
    match = pattern.search(markdown)
    return match.group("body").strip() if match else ""


def raw_capture_entries(markdown: str) -> list[tuple[str, str]]:
    raw = section(markdown, "Raw Capture")
    if not raw:
        return []
    pattern = re.compile(
        r"^### (?P<time>.+?)\s*$\n(?P<body>.*?)(?=^### |\Z)",
        re.MULTILINE | re.DOTALL,
    )
    return [
        (match.group("time").strip(), match.group("body").strip())
        for match in pattern.finditer(raw)
    ]


def should_skip_time(text: str) -> bool:
    return any(pattern.search(text) for pattern in NON_BILLABLE_PATTERNS)


def normalize_mixed_hour_phrases(text: str) -> str:
    def replace_mixed(match: re.Match[str]) -> str:
        whole = parse_number(match.group("whole"), "hours")
        return f"{fmt_hours(whole + Decimal('0.5'))} {match.group('unit')}"

    def replace_hour_and_a_half(match: re.Match[str]) -> str:
        additive = "another " if match.group("prefix").lower() == "another" else ""
        return f"{additive}1.5 hours"

    normalized = MIXED_HOUR_RE.sub(replace_mixed, text)
    return HOUR_AND_A_HALF_RE.sub(replace_hour_and_a_half, normalized)


def extract_hours_from_text(text: str) -> Decimal:
    if should_skip_time(text):
        return Decimal("0")

    text = normalize_mixed_hour_phrases(text)
    candidates: list[tuple[Decimal, bool]] = []
    for match in TIME_VALUE_RE.finditer(text):
        start = max(0, match.start() - 80)
        end = min(len(text), match.end() + 80)
        window = text[start:end]
        if not WORK_TIME_HINT.search(window):
            continue
        prefix = text[max(0, match.start() - 30) : match.start()]
        phrase = match.group(0).lower()
        additive = bool(
            re.search(r"\b(add|another|additional)\b", prefix, re.IGNORECASE)
            or match.group("more")
            or "another" in phrase
        )
        candidates.append((parse_number(match.group("num"), match.group("unit")), additive))

    if not candidates:
        return Decimal("0")
    values = [value for value, _additive in candidates]
    if len(set(values)) == 1 and not any(additive for _value, additive in candidates):
        return values[0]
    return sum(values, Decimal("0"))


def extract_derived_total(markdown: str) -> Decimal | None:
    if should_skip_time(markdown):
        return None
    totals: list[Decimal] = []
    for match in DAILY_TOTAL_RE.finditer(markdown):
        totals.append(parse_number(match.group("num"), match.group("unit")))
    if not totals:
        return None
    return max(totals)


def clean_bullet(raw: str) -> str:
    cleaned = raw.strip()
    cleaned = re.sub(r"^-+\s*", "", cleaned)
    cleaned = re.sub(r"\s+", " ", cleaned)
    return cleaned.strip()


def is_time_bullet(text: str) -> bool:
    return bool(re.search(r"\b(hour|hours|minutes|work time counted|logged)\b", text, re.IGNORECASE))


def extract_summary_bullets(markdown: str) -> list[str]:
    rolling = section(markdown, "Rolling Daily Summary")
    today = subsection(rolling, "Today So Far") if rolling else ""
    cleaned = section(markdown, "Cleaned Summary")
    candidates: list[str] = []
    for source in [today, cleaned]:
        for line in source.splitlines():
            if not line.strip().startswith("-"):
                continue
            bullet = clean_bullet(line)
            if not bullet or is_time_bullet(bullet):
                continue
            candidates.append(bullet)

    deduped: list[str] = []
    seen: set[str] = set()
    for bullet in candidates:
        key = bullet.lower()
        if key in seen:
            continue
        seen.add(key)
        deduped.append(bullet)
    return deduped[:5]


def is_time_tracking_sentence(text: str) -> bool:
    if re.search(r"\b(add|log|logging|count|counted)\b.*?\b(hours?|hrs?|minutes?|mins?)\b", text, re.IGNORECASE):
        return True
    if re.search(r"\b(hours?|hrs?|minutes?|mins?)\b.*?\b(work|time)\b", text, re.IGNORECASE):
        return True
    return False


def short_description(text: str, fallback_bullets: list[str] | None = None) -> str:
    text = re.sub(r"\s+", " ", text).strip()
    sentences = re.split(r"(?<=[.!?])\s+", text)
    useful = []
    for sentence in sentences:
        sentence = sentence.strip()
        if not sentence or should_skip_time(sentence):
            continue
        if re.fullmatch(r"add this to what i did today\.?", sentence, re.IGNORECASE):
            continue
        if is_time_tracking_sentence(sentence):
            continue
        useful.append(sentence)
    if useful:
        picked = useful[0]
    elif fallback_bullets:
        picked = fallback_bullets[0]
    else:
        picked = text

    picked = re.sub(r"^(okay,?\s+|oh,?\s+and also\s+|just to clarify,?\s+)", "", picked, flags=re.IGNORECASE)
    picked = re.sub(r"\b(?:add|log|logging|count|counted)\b.*?\b(hours?|minutes?)\b.*", "", picked, flags=re.IGNORECASE)
    picked = picked.strip(" .")
    if (
        fallback_bullets
        and re.search(r"\b(hours?|hrs?|minutes?|mins?)\b", picked, re.IGNORECASE)
        and not re.search(r"\b(meeting|check[- ]?in|call)\b", picked, re.IGNORECASE)
    ):
        picked = fallback_bullets[0]
    if not picked:
        picked = "Billable work captured in daily log"
    return textwrap.shorten(picked, width=130, placeholder="...")


def read_day(path: Path) -> DayData:
    day = date.fromisoformat(path.stem)
    markdown = path.read_text(encoding="utf-8")
    data = DayData(
        day=day,
        path=path,
        summary_bullets=extract_summary_bullets(markdown),
        derived_total=extract_derived_total(markdown),
    )

    for source_time, raw_text in raw_capture_entries(markdown):
        hours = extract_hours_from_text(raw_text)
        if hours <= 0:
            continue
        data.entries.append(
            TimeEntry(
                entry_date=day,
                hours=hours,
                description=short_description(raw_text, data.summary_bullets),
                source_path=str(path.relative_to(ROOT)),
                source_time=source_time,
            )
        )

    if data.derived_total and data.derived_total > data.total_hours:
        adjustment = data.derived_total - data.total_hours
        data.entries.append(
            TimeEntry(
                entry_date=day,
                hours=adjustment,
                description="Daily derived total reconciliation from summary",
                source_path=str(path.relative_to(ROOT)),
                source_time="derived total",
                confidence="derived_total_reconciliation",
            )
        )

    return data


def load_month_days(year: int, month: int) -> list[DayData]:
    start, end = month_dates(year, month)
    days: list[DayData] = []
    for path in sorted(DAILY_DIR.glob(f"{year:04d}-{month:02d}-*.md")):
        day = date.fromisoformat(path.stem)
        if start <= day <= end:
            days.append(read_day(path))
    return days


def week_start(day: date) -> date:
    return day - timedelta(days=day.weekday())


def invoice_number_for(month_key: str, config: dict[str, Any]) -> str:
    year, month = parse_month(month_key)
    invoice_config = config.get("invoice", {})
    prefix = str(invoice_config.get("prefix", "INV")).strip() or "INV"
    sequence = int(invoice_config.get("sequence", 1) or 1)
    return f"{prefix}-{year:04d}-{month:02d}-{sequence:03d}"


def summarize_week(days: list[DayData]) -> str:
    bullets: list[str] = []
    seen: set[str] = set()
    max_length = 430
    for day in days:
        if day.total_hours <= 0:
            continue
        for bullet in day.summary_bullets:
            key = bullet.lower()
            if key in seen:
                continue
            seen.add(key)
            bullets.append(bullet)
            if len(bullets) >= 4:
                break
        if len(bullets) >= 4:
            break
    if not bullets:
        return "Billable work captured from daily logs."
    summary = bullets[0]
    for bullet in bullets[1:]:
        candidate = f"{summary} {bullet}"
        if len(candidate) <= max_length:
            summary = candidate
    if len(summary) <= max_length:
        return summary

    sentence_match = re.match(r"^(.+?[.!?])(?:\s|$)", summary)
    if sentence_match:
        return sentence_match.group(1)
    return summary


def build_invoice_data(month_key: str, config: dict[str, Any], days: list[DayData]) -> dict[str, Any]:
    year, month = parse_month(month_key)
    start, end = month_dates(year, month)
    now = date.today()
    invoice_config = config.get("invoice", {})
    invoice_copy = load_invoice_copy(month_key)
    copy_confirmed = bool(invoice_copy.get("_confirmed"))
    due_days = int(invoice_config.get("due_days") or 0)
    rate_raw = invoice_config.get("hourly_rate")
    hourly_rate = Decimal(str(rate_raw)) if rate_raw is not None else None

    billable_days = [day for day in days if day.total_hours > 0]
    weeks: dict[date, list[DayData]] = {}
    for day in billable_days:
        weeks.setdefault(week_start(day.day), []).append(day)

    weekly_rows = []
    for start_day, week_days in sorted(weeks.items()):
        end_day = start_day + timedelta(days=6)
        hours = sum((day.total_hours for day in week_days), Decimal("0"))
        amount = hours * hourly_rate if hourly_rate is not None else None
        weekly_rows.append(
            {
                "week_start": start_day.isoformat(),
                "week_end": end_day.isoformat(),
                "summary": summarize_week(week_days),
                "hours": str(hours),
                "amount": str(amount) if amount is not None else None,
            }
        )

    copy_weekly_summaries = invoice_copy.get("weekly_summaries", {})
    if isinstance(copy_weekly_summaries, dict):
        for row in weekly_rows:
            confirmed_summary = str(copy_weekly_summaries.get(row["week_start"], "")).strip()
            if confirmed_summary:
                row["summary"] = confirmed_summary

    entries = [
        {
            "date": entry.entry_date.isoformat(),
            "hours": str(entry.hours),
            "description": entry.description,
            "source_path": entry.source_path,
            "source_time": entry.source_time,
            "confidence": entry.confidence,
        }
        for day in billable_days
        for entry in day.entries
    ]

    total_hours = sum((Decimal(row["hours"]) for row in weekly_rows), Decimal("0"))
    total_amount = total_hours * hourly_rate if hourly_rate is not None else None
    invoice_number = invoice_number_for(month_key, config)
    service_label = str(invoice_copy.get("service_label", "")).strip() or default_service_label(month_key)
    executive_summary = str(invoice_copy.get("executive_summary", "")).strip()
    draft_reasons = []
    if bool(config.get("_is_example")):
        draft_reasons.append("invoice metadata uses billing/config.example.json")
    if not copy_confirmed:
        draft_reasons.append(
            f"confirmed monthly invoice copy is missing/incomplete: {invoice_copy.get('_source')}"
        )

    return {
        "month": month_key,
        "service_period": {
            "start": start.isoformat(),
            "end": end.isoformat(),
        },
        "service_month": fmt_service_month(month_key),
        "service_label": service_label,
        "invoice_number": invoice_number,
        "invoice_date": now.isoformat(),
        "due_date": (now + timedelta(days=due_days)).isoformat(),
        "config_source": config.get("_source"),
        "uses_example_config": bool(config.get("_is_example")),
        "invoice_copy_source": invoice_copy.get("_source"),
        "invoice_copy_confirmed": copy_confirmed,
        "invoice_copy_missing": invoice_copy.get("_missing", []),
        "is_draft": bool(draft_reasons),
        "draft_reasons": draft_reasons,
        "executive_summary": executive_summary,
        "contractor": config.get("contractor", {}),
        "client": config.get("client", {}),
        "invoice": invoice_config,
        "hourly_rate": str(hourly_rate) if hourly_rate is not None else None,
        "weekly_rows": weekly_rows,
        "entries": entries,
        "total_hours": str(total_hours),
        "total_amount": str(total_amount) if total_amount is not None else None,
    }


def write_json(path: Path, data: dict[str, Any]) -> None:
    path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")


def write_csv(path: Path, entries: list[dict[str, str]]) -> None:
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(
            handle,
            fieldnames=[
                "date",
                "hours",
                "description",
                "source_path",
                "source_time",
                "confidence",
            ],
        )
        writer.writeheader()
        writer.writerows(entries)


def filename_part(value: str, fallback: str) -> str:
    cleaned = re.sub(r"[^A-Za-z0-9.-]+", "_", value.strip())
    cleaned = re.sub(r"_+", "_", cleaned).strip("_.")
    return cleaned or fallback


def invoice_pdf_filename(data: dict[str, Any]) -> str:
    contractor = data.get("contractor", {})
    contractor_name = filename_part(str(contractor.get("name", "")), "Contractor")
    invoice_number = filename_part(str(data.get("invoice_number", "")), "Invoice")
    return f"{contractor_name}_{invoice_number}.pdf"


def format_address(block: dict[str, Any]) -> list[str]:
    lines = [str(block.get("name", "")).strip()]
    role = str(block.get("role", "")).strip()
    if role:
        lines.append(role)
    lines.extend(str(line).strip() for line in block.get("address_lines", []) if str(line).strip())
    for key in ["contact", "email", "phone"]:
        value = str(block.get(key, "")).strip()
        if value:
            lines.append(value)
    return [line for line in lines if line]


def write_markdown(path: Path, data: dict[str, Any]) -> None:
    hourly_rate = Decimal(data["hourly_rate"]) if data["hourly_rate"] else None
    total_amount = Decimal(data["total_amount"]) if data["total_amount"] else None
    lines = [
        f"# Invoice {data['invoice_number']}",
        "",
        f"- Invoice for: {data['service_label']}",
        f"- Invoice date: {data['invoice_date']}",
        f"- Due date: {data['due_date']}",
        f"- Service month: {data['service_month']}",
        f"- Service period: {data['service_period']['start']} to {data['service_period']['end']}",
        f"- Total hours: {fmt_hours(Decimal(data['total_hours']))}",
        f"- Hourly rate: {money(hourly_rate)}",
        f"- Amount due: {money(total_amount)}",
    ]
    if data["is_draft"]:
        lines.extend(
            [
                "",
                "> DRAFT - not final for sending.",
                ">",
                "> Reasons:",
            ]
        )
        lines.extend(f"> - {reason}" for reason in data["draft_reasons"])

    lines.extend(["", "## From", ""])
    lines.extend(format_address(data["contractor"]) or ["Contractor details not configured."])
    lines.extend(["", "## Bill To", ""])
    lines.extend(format_address(data["client"]) or ["Client details not configured."])
    if data["executive_summary"]:
        lines.extend(["", "## Summary of Work Performed", "", data["executive_summary"]])
    lines.extend(["", "## Weekly Summary", ""])
    lines.append("| Week | Summary | Hours | Amount |")
    lines.append("| --- | --- | ---: | ---: |")
    for row in data["weekly_rows"]:
        amount = Decimal(row["amount"]) if row["amount"] else None
        week = f"{row['week_start']} to {row['week_end']}"
        lines.append(
            f"| {week} | {row['summary']} | {fmt_hours_tenth(Decimal(row['hours']))} | {money(amount)} |"
        )

    lines.extend(["", "## Time Detail", ""])
    lines.append("| Date | Hours | Description | Source | Confidence |")
    lines.append("| --- | ---: | --- | --- | --- |")
    for entry in data["entries"]:
        source = f"{entry['source_path']} {entry['source_time']}"
        lines.append(
            f"| {entry['date']} | {fmt_hours(Decimal(entry['hours']))} | {entry['description']} | {source} | {entry['confidence']} |"
        )

    lines.extend(
        [
            "",
            "## Payment",
            "",
            f"- Terms: {data['invoice'].get('payment_terms', '')}",
            f"- Instructions: {data['invoice'].get('payment_instructions', '')}",
            f"- Notes: {data['invoice'].get('notes', '')}",
            "",
        ]
    )
    path.write_text("\n".join(lines), encoding="utf-8")


def para(text: str, style: ParagraphStyle) -> Paragraph:
    safe = (
        str(text)
        .replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace("\n", "<br/>")
    )
    return Paragraph(safe, style)


def draw_page(canvas, doc) -> None:  # type: ignore[no-untyped-def]
    canvas.saveState()
    width, height = letter
    canvas.setFillColor(colors.HexColor("#243447"))
    canvas.rect(0, height - 0.42 * inch, width, 0.42 * inch, stroke=0, fill=1)
    label = str(getattr(doc, "top_bar_label", "") or "").strip()
    if label:
        canvas.setFillColor(colors.white)
        canvas.setFont("Helvetica-Bold", 9)
        canvas.drawString(0.65 * inch, height - 0.27 * inch, label)
    canvas.setFont("Helvetica", 8)
    canvas.drawRightString(width - 0.65 * inch, 0.38 * inch, f"Page {doc.page}")
    canvas.restoreState()


def build_pdf(path: Path, data: dict[str, Any]) -> None:
    styles = getSampleStyleSheet()
    styles.add(
        ParagraphStyle(
            name="InvoiceTitle",
            parent=styles["Title"],
            fontName="Helvetica-Bold",
            fontSize=25,
            leading=28,
            alignment=TA_RIGHT,
            textColor=colors.HexColor("#243447"),
            spaceAfter=10,
        )
    )
    styles.add(
        ParagraphStyle(
            name="SmallMuted",
            parent=styles["BodyText"],
            fontName="Helvetica",
            fontSize=8,
            leading=10,
            textColor=colors.HexColor("#667085"),
        )
    )
    styles.add(
        ParagraphStyle(
            name="SmallMutedRight",
            parent=styles["SmallMuted"],
            alignment=TA_RIGHT,
        )
    )
    styles.add(
        ParagraphStyle(
            name="SectionHeading",
            parent=styles["Heading2"],
            fontName="Helvetica-Bold",
            fontSize=10,
            leading=12,
            textColor=colors.HexColor("#243447"),
            spaceBefore=8,
            spaceAfter=5,
        )
    )
    styles.add(
        ParagraphStyle(
            name="BillToHeading",
            parent=styles["SectionHeading"],
            spaceBefore=0,
        )
    )
    styles.add(
        ParagraphStyle(
            name="BodySmall",
            parent=styles["BodyText"],
            fontName="Helvetica",
            fontSize=8,
            leading=10,
            textColor=colors.HexColor("#243447"),
        )
    )
    styles.add(
        ParagraphStyle(
            name="BodySmallRight",
            parent=styles["BodySmall"],
            alignment=TA_RIGHT,
        )
    )
    styles.add(
        ParagraphStyle(
            name="ExecutiveSummary",
            parent=styles["BodySmall"],
            leading=11.2,
        )
    )
    styles.add(
        ParagraphStyle(
            name="AmountLabel",
            parent=styles["BodySmallRight"],
            fontName="Helvetica-Bold",
            fontSize=10,
            leading=12,
        )
    )
    styles.add(
        ParagraphStyle(
            name="AmountValue",
            parent=styles["BodySmallRight"],
            fontName="Helvetica-Bold",
            fontSize=14,
            leading=16,
        )
    )
    styles.add(
        ParagraphStyle(
            name="DraftNotice",
            parent=styles["BodySmall"],
            fontName="Helvetica-Bold",
            fontSize=8,
            leading=10,
            textColor=colors.HexColor("#92400E"),
        )
    )

    doc = BaseDocTemplate(
        str(path),
        pagesize=letter,
        leftMargin=0.65 * inch,
        rightMargin=0.65 * inch,
        topMargin=0.75 * inch,
        bottomMargin=0.62 * inch,
        title=f"Invoice {data['invoice_number']}",
        author=str(data.get("contractor", {}).get("name", "")),
    )
    top_bar_label = str(data.get("service_label") or data.get("invoice", {}).get("top_bar_label", "Contractor Invoice"))
    doc.top_bar_label = f"Draft {top_bar_label}" if data["is_draft"] else top_bar_label
    frame = Frame(doc.leftMargin, doc.bottomMargin, doc.width, doc.height, id="normal")
    doc.addPageTemplates([PageTemplate(id="normal", frames=[frame], onPage=draw_page)])

    hourly_rate = Decimal(data["hourly_rate"]) if data["hourly_rate"] else None
    total_amount = Decimal(data["total_amount"]) if data["total_amount"] else None

    story: list[Any] = []
    meta_rows = [
        ["Invoice #", data["invoice_number"]],
        ["Invoice For", data["service_month"]],
        ["Invoice Date", fmt_date(data["invoice_date"])],
        ["Due Date", fmt_date(data["due_date"])],
        ["Service Period", fmt_service_period(data["service_period"]["start"], data["service_period"]["end"])],
    ]
    header_table = Table(
        [
            [
                para("\n".join(format_address(data["contractor"]) or ["Contractor details not configured."]), styles["BodySmall"]),
                para("INVOICE", styles["InvoiceTitle"]),
            ],
            [
                "",
                Table(
                    [[para(label, styles["SmallMuted"]), para(value, styles["BodySmallRight"])] for label, value in meta_rows],
                    colWidths=[1.05 * inch, 1.95 * inch],
                    hAlign="RIGHT",
                ),
            ],
        ],
        colWidths=[3.7 * inch, 3.5 * inch],
    )
    header_table.setStyle(
        TableStyle(
            [
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("ALIGN", (1, 0), (1, -1), "RIGHT"),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
                ("TOPPADDING", (0, 0), (0, 0), 9.5),
                ("BOTTOMPADDING", (0, 0), (0, 0), 4.5),
            ]
        )
    )
    story.append(header_table)
    story.append(Spacer(1, 0.08 * inch))

    bill_to = Table(
        [
            [para("Bill To", styles["BillToHeading"])],
            [para("\n".join(format_address(data["client"]) or ["Client details not configured."]), styles["BodySmall"])],
        ],
        colWidths=[3.7 * inch],
    )
    bill_to.setStyle(
        TableStyle(
            [
                ("LEFTPADDING", (0, 0), (-1, -1), 0),
                ("TOPPADDING", (0, 0), (-1, 0), -7),
            ]
        )
    )
    totals_table = Table(
        [
            [para("Total Hours", styles["SmallMutedRight"]), para(fmt_hours(Decimal(data["total_hours"])), styles["BodySmallRight"])],
            [para("Hourly Rate", styles["SmallMutedRight"]), para(money(hourly_rate), styles["BodySmallRight"])],
            [para("Amount Due", styles["AmountLabel"]), ""],
            [para(money(total_amount), styles["AmountValue"]), ""],
        ],
        colWidths=[1.15 * inch, 1.55 * inch],
        hAlign="RIGHT",
    )
    totals_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#F8FAFC")),
                ("BOX", (0, 0), (-1, -1), 0.65, colors.HexColor("#D0D5DD")),
                ("LINEABOVE", (0, 2), (-1, 2), 0.8, colors.HexColor("#98A2B3")),
                ("SPAN", (0, 2), (-1, 2)),
                ("SPAN", (0, 3), (-1, 3)),
                ("ALIGN", (0, 0), (-1, -1), "RIGHT"),
                ("LEFTPADDING", (0, 0), (-1, -1), 8),
                ("RIGHTPADDING", (0, 0), (-1, -1), 8),
                ("TOPPADDING", (0, 0), (-1, 1), 6),
                ("BOTTOMPADDING", (0, 0), (-1, 1), 3),
                ("TOPPADDING", (0, 2), (-1, 2), 8),
                ("BOTTOMPADDING", (0, 2), (-1, 2), 0),
                ("TOPPADDING", (0, 3), (-1, 3), 0),
                ("BOTTOMPADDING", (0, 3), (-1, 3), 8),
            ]
        )
    )
    top_summary = Table([[bill_to, totals_table]], colWidths=[3.7 * inch, 3.5 * inch])
    top_summary.setStyle(
        TableStyle(
            [
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("ALIGN", (1, 0), (1, 0), "RIGHT"),
                ("RIGHTPADDING", (1, 0), (1, 0), 12),
            ]
        )
    )
    story.append(top_summary)

    if data["is_draft"]:
        story.append(Spacer(1, 0.08 * inch))
        draft_text = "DRAFT - not final for sending. " + " ".join(data["draft_reasons"])
        story.append(para(draft_text, styles["DraftNotice"]))

    if data["executive_summary"]:
        story.append(para("Summary of Work Performed", styles["SectionHeading"]))
        story.append(para(data["executive_summary"], styles["ExecutiveSummary"]))

    story.append(para("Weekly Summary", styles["SectionHeading"]))
    weekly_data = [
        [
            para("Week", styles["SmallMuted"]),
            para("Work Summary", styles["SmallMuted"]),
            para("Hours", styles["SmallMutedRight"]),
            para("Amount", styles["SmallMutedRight"]),
        ]
    ]
    for row in data["weekly_rows"]:
        amount = Decimal(row["amount"]) if row["amount"] else None
        weekly_data.append(
            [
                para(f"{row['week_start']}\nto {row['week_end']}", styles["BodySmall"]),
                para(row["summary"], styles["BodySmall"]),
                para(fmt_hours_tenth(Decimal(row["hours"])), styles["BodySmallRight"]),
                para(money(amount), styles["BodySmallRight"]),
            ]
        )
    weekly_table = Table(
        weekly_data,
        colWidths=[1.15 * inch, 4.25 * inch, 0.65 * inch, 1.15 * inch],
        repeatRows=1,
    )
    weekly_table.setStyle(invoice_table_style())
    weekly_table.setStyle(TableStyle([("ALIGN", (2, 0), (3, -1), "RIGHT")]))
    story.append(weekly_table)

    payment_text = (
        f"Terms: {data['invoice'].get('payment_terms', '')}\n"
        f"Payment instructions: {data['invoice'].get('payment_instructions', '')}\n"
        f"{data['invoice'].get('notes', '')}"
    )
    story.append(Spacer(1, 0.18 * inch))
    story.append(para("Payment", styles["SectionHeading"]))
    story.append(para(payment_text, styles["BodySmall"]))

    if data["invoice"].get("include_daily_detail", True):
        story.append(para("Time Detail", styles["SectionHeading"]))
        detail_data = [
            [
                para("Date", styles["SmallMuted"]),
                para("Hours", styles["SmallMuted"]),
                para("Description", styles["SmallMuted"]),
            ]
        ]
        for entry in data["entries"]:
            detail_data.append(
                [
                    para(entry["date"], styles["BodySmall"]),
                    para(fmt_hours(Decimal(entry["hours"])), styles["BodySmallRight"]),
                    para(entry["description"], styles["BodySmall"]),
                ]
            )
        detail_table = Table(
            detail_data,
            colWidths=[0.95 * inch, 0.65 * inch, 5.6 * inch],
            repeatRows=1,
        )
        detail_table.setStyle(invoice_table_style())
        story.append(detail_table)

    doc.build(story)


def invoice_table_style() -> TableStyle:
    return TableStyle(
        [
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#F2F4F7")),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.HexColor("#344054")),
            ("LINEBELOW", (0, 0), (-1, 0), 0.7, colors.HexColor("#D0D5DD")),
            ("LINEBELOW", (0, 1), (-1, -1), 0.35, colors.HexColor("#EAECF0")),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("LEFTPADDING", (0, 0), (-1, -1), 6),
            ("RIGHTPADDING", (0, 0), (-1, -1), 6),
            ("TOPPADDING", (0, 0), (-1, -1), 6),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
        ]
    )


def main() -> int:
    parser = argparse.ArgumentParser(description="Create a monthly invoice from Total Recall daily logs.")
    parser.add_argument("month", help="Month to invoice in YYYY-MM format, for example 2026-06.")
    args = parser.parse_args()

    year, month = parse_month(args.month)
    config = load_config()
    days = load_month_days(year, month)
    data = build_invoice_data(args.month, config, days)
    data["pdf_filename"] = invoice_pdf_filename(data)

    out_dir = BILLING_DIR / args.month
    out_dir.mkdir(parents=True, exist_ok=True)
    pdf_path = out_dir / data["pdf_filename"]
    pdf_alias_path = out_dir / "invoice.pdf"

    write_json(out_dir / "invoice-data.json", data)
    write_csv(out_dir / "time-entries.csv", data["entries"])
    write_markdown(out_dir / "invoice.md", data)
    build_pdf(pdf_path, data)
    if pdf_path != pdf_alias_path:
        shutil.copyfile(pdf_path, pdf_alias_path)

    print(f"Wrote {out_dir / 'invoice.md'}")
    print(f"Wrote {out_dir / 'time-entries.csv'}")
    print(f"Wrote {out_dir / 'invoice-data.json'}")
    print(f"Wrote {pdf_path}")
    if pdf_path != pdf_alias_path:
        print(f"Wrote {pdf_alias_path}")
    print(f"Total hours: {fmt_hours(Decimal(data['total_hours']))}")
    print(f"Amount due: {money(Decimal(data['total_amount'])) if data['total_amount'] else 'TBD'}")
    print(f"Invoice status: {'DRAFT' if data['is_draft'] else 'FINAL'}")
    for reason in data["draft_reasons"]:
        print(f"Draft reason: {reason}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
