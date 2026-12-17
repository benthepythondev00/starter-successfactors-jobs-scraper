#!/usr/bin/env python3
"""Zero-dependency CLI starter for the SuccessFactors Jobs Scraper Apify Actor.

Usage:
    export APIFY_TOKEN="apify_api_..."
    python3 python/successfactors_jobs_cli.py
    python3 python/successfactors_jobs_cli.py --query data --country Germany --posted-last-days 7
    python3 python/successfactors_jobs_cli.py --search-url https://jobs.sap.com/search/?q=data --max-results 10
    python3 python/successfactors_jobs_cli.py --start-url https://jobs.sap.com/en/jobs/744000166961030/data-and-applied-scientist/ --no-description
    python3 python/successfactors_jobs_cli.py --output jobs.json --csv jobs.csv
    python3 python/successfactors_jobs_cli.py --dry-run
"""

from __future__ import annotations

import argparse
import csv
import json
import math
import os
import re
import sys
from datetime import date
from typing import Any, Dict, List, Optional
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode, urlparse
from urllib.request import Request, urlopen

ACTOR_ID = "benthepythondev~successfactors-jobs-scraper"
API_BASE = "https://api.apify.com/v2"
PRODUCT_URL = "https://apify.com/benthepythondev/successfactors-jobs-scraper"
TOKEN_URL = "https://console.apify.com/settings/integrations"
DEFAULT_SEARCH_URL = "https://jobs.sap.com/search/?q=data"
DEFAULT_MAX_RESULTS = 3
MAX_RESULTS_LIMIT = 1000
MAX_SEARCH_URLS = 20
MAX_POSTED_LAST_DAYS = 3650
START_EVENT_USD = 0.00005
RESULT_EVENT_USD = 0.0015
DEFAULT_MEMORY_MB = 512
MIN_MEMORY_MB = 512
MAX_MEMORY_MB = 1024

ACTOR_FIELDS = [
    "job_id",
    "title",
    "company",
    "location",
    "employment_type",
    "requisition_id",
    "posted_at",
    "description",
    "job_url",
    "source",
    "scraped_at",
    "apply_url",
    "valid_through",
    "source_host",
    "dedupe_key",
]

DERIVED_FIELDS = [
    "job_url_host",
    "apply_host",
    "job_url_slug",
    "job_url_id",
    "application_is_external",
    "requisition_matches_job_id",
    "has_requisition_id",
    "has_description",
    "description_chars",
    "description_words",
    "has_posted_at",
    "posted_date",
    "posted_age_days",
    "has_valid_through",
    "valid_through_date",
    "is_expired",
    "records_returned",
    "unique_job_ids",
    "unique_companies",
    "unique_locations",
    "unique_source_hosts",
    "with_description_count",
    "with_requisition_id_count",
    "with_posted_at_count",
    "expired_count",
    "external_apply_count",
]

CSV_COLUMNS = ACTOR_FIELDS + DERIVED_FIELDS

_ISO_DATE_RE = re.compile(r"^(\d{4})-(\d{2})-(\d{2})")


def clean_text(value: Any) -> str:
    return re.sub(r"\s+", " ", str(value or "")).strip()


def parse_int_strict(value: Any, fallback: int) -> int:
    if isinstance(value, bool):
        return fallback
    if isinstance(value, int):
        return value
    if isinstance(value, float) and math.isfinite(value):
        return int(value)
    if isinstance(value, str) and re.fullmatch(r"[+-]?\d+", value.strip()):
        return int(value.strip())
    return fallback


def absolute_url(value: Any) -> Optional[str]:
    """Keep http(s) URLs, prepending https:// to a bare host, else return None."""
    text = clean_text(value)
    if not text or any(ch.isspace() for ch in text):
        return None
    if not re.match(r"^[a-z][a-z0-9+.-]*://", text, re.IGNORECASE):
        text = "https://" + text
    parsed = urlparse(text)
    if parsed.scheme.lower() not in ("http", "https") or not parsed.netloc:
        return None
    return text


def clean_urls(urls: Any = None, limit: Optional[int] = None) -> List[str]:
    """Normalize, drop invalid or duplicate URLs and cap the list when a limit is given."""
    if urls is None:
        return []
    items = urls if isinstance(urls, (list, tuple)) else [urls]
    out: List[str] = []
    for item in items:
        url = absolute_url(item)
        if url and url not in out:
            out.append(url)
    if limit is not None:
        out = out[:limit]
    return out


def build_input(
    search_urls: Any = None,
    start_urls: Any = None,
    query: Any = "",
    country: Any = "",
    posted_last_days: Any = 0,
    include_description: Any = True,
    max_results: Any = DEFAULT_MAX_RESULTS,
) -> Dict[str, Any]:
    """Build the Actor input object, keeping only values the input schema accepts."""
    searches = clean_urls(search_urls, MAX_SEARCH_URLS)
    starts = clean_urls(start_urls)
    if not searches and not starts:
        searches = [DEFAULT_SEARCH_URL]
    payload: Dict[str, Any] = {}
    if searches:
        payload["searchUrls"] = searches
    if starts:
        payload["startUrls"] = starts
    keywords = clean_text(query)
    if keywords:
        payload["query"] = keywords
    place = clean_text(country)
    if place:
        payload["country"] = place
    days = parse_int_strict(posted_last_days, 0)
    days = max(0, min(MAX_POSTED_LAST_DAYS, days))
    if days > 0:
        payload["postedLastDays"] = days
    if include_description is False:
        payload["includeDescription"] = False
    max_int = parse_int_strict(max_results, DEFAULT_MAX_RESULTS)
    payload["maxResults"] = max(1, min(MAX_RESULTS_LIMIT, max_int))
    return payload


def estimate_cap(actor_input: Dict[str, Any], memory_mb: int = DEFAULT_MEMORY_MB) -> float:
    """Worst-case Free-plan charge: start events plus at most maxResults rows (or one marker row)."""
    rows = max(1, parse_int_strict(actor_input.get("maxResults"), 0))
    start_events = max(1, math.ceil(int(memory_mb) / 1024))
    return round(start_events * START_EVENT_USD + rows * RESULT_EVENT_USD, 6)


def build_run_url(
    max_charge_usd: Optional[float] = None,
    timeout_secs: Optional[int] = None,
    memory_mb: Optional[int] = None,
    api_base: str = API_BASE,
) -> str:
    params: Dict[str, Any] = {}
    if max_charge_usd is not None:
        params["maxTotalChargeUsd"] = f"{float(max_charge_usd):.5f}"
    if timeout_secs is not None:
        params["timeout"] = int(timeout_secs)
    if memory_mb is not None:
        params["memory"] = int(memory_mb)
    query = f"?{urlencode(params)}" if params else ""
    return f"{api_base}/acts/{ACTOR_ID}/run-sync-get-dataset-items{query}"


def host_of(value: Any) -> Optional[str]:
    if not isinstance(value, str) or not value.strip():
        return None
    parsed = urlparse(value.strip())
    if parsed.scheme.lower() not in ("http", "https") or not parsed.hostname:
        return None
    return parsed.hostname.lower()


def path_segments(value: Any) -> List[str]:
    if not isinstance(value, str) or not value.strip():
        return []
    parsed = urlparse(value.strip())
    if parsed.scheme.lower() not in ("http", "https") or not parsed.hostname:
        return []
    return [part for part in parsed.path.split("/") if part]


def job_url_slug(value: Any) -> Optional[str]:
    segments = path_segments(value)
    return segments[-1] if segments else None


def job_url_id(value: Any) -> Optional[str]:
    for segment in path_segments(value):
        if re.fullmatch(r"\d+", segment):
            return segment
    return None


def iso_date(value: Any) -> Optional[str]:
    """Return the YYYY-MM-DD prefix when value starts with a valid ISO date, else None."""
    if not isinstance(value, str):
        return None
    match = _ISO_DATE_RE.match(value.strip())
    if not match:
        return None
    candidate = match.group(0)
    try:
        date.fromisoformat(candidate)
    except ValueError:
        return None
    return candidate


def posted_age_days(posted_at: Any, scraped_at: Any) -> Optional[int]:
    posted = iso_date(posted_at)
    scraped = iso_date(scraped_at)
    if not posted or not scraped:
        return None
    delta = (date.fromisoformat(scraped) - date.fromisoformat(posted)).days
    return max(0, delta)


def _row_fields(row: Dict[str, Any]) -> Dict[str, Any]:
    job_url = row.get("job_url")
    apply_url = row.get("apply_url")
    job_host = host_of(job_url)
    apply_host = host_of(apply_url)
    job_id = clean_text(row.get("job_id"))
    requisition = clean_text(row.get("requisition_id"))
    description = row.get("description")
    description_text = description if isinstance(description, str) else ""
    posted_at = row.get("posted_at")
    scraped_at = row.get("scraped_at")
    valid_through = row.get("valid_through")
    posted_date = iso_date(posted_at)
    valid_date = iso_date(valid_through)
    scraped_date = iso_date(scraped_at)
    return {
        "job_url_host": job_host,
        "apply_host": apply_host,
        "job_url_slug": job_url_slug(job_url),
        "job_url_id": job_url_id(job_url),
        "application_is_external": bool(job_host and apply_host and job_host != apply_host),
        "requisition_matches_job_id": bool(requisition and job_id and requisition == job_id),
        "has_requisition_id": bool(requisition),
        "has_description": bool(description_text.strip()),
        "description_chars": len(description_text.strip()),
        "description_words": len(description_text.split()),
        "has_posted_at": bool(clean_text(posted_at)),
        "posted_date": posted_date,
        "posted_age_days": posted_age_days(posted_at, scraped_at),
        "has_valid_through": bool(clean_text(valid_through)),
        "valid_through_date": valid_date,
        "is_expired": bool(valid_date and scraped_date and valid_date < scraped_date),
    }


def run_stats(rows: List[Dict[str, Any]]) -> Dict[str, Any]:
    job_ids = {clean_text(row.get("job_id")) for row in rows if clean_text(row.get("job_id"))}
    companies = {
        clean_text(row.get("company")).lower()
        for row in rows
        if clean_text(row.get("company"))
    }
    locations = {
        clean_text(row.get("location")).lower()
        for row in rows
        if clean_text(row.get("location"))
    }
    hosts = {
        (clean_text(row.get("source_host")) or clean_text(row.get("job_url_host"))).lower()
        for row in rows
        if clean_text(row.get("source_host")) or clean_text(row.get("job_url_host"))
    }
    return {
        "records_returned": len(rows),
        "unique_job_ids": len(job_ids),
        "unique_companies": len(companies),
        "unique_locations": len(locations),
        "unique_source_hosts": len(hosts),
        "with_description_count": sum(1 for row in rows if row.get("has_description")),
        "with_requisition_id_count": sum(1 for row in rows if row.get("has_requisition_id")),
        "with_posted_at_count": sum(1 for row in rows if row.get("has_posted_at")),
        "expired_count": sum(1 for row in rows if row.get("is_expired")),
        "external_apply_count": sum(1 for row in rows if row.get("application_is_external")),
    }


def _is_no_results_marker(row: Dict[str, Any]) -> bool:
    return row.get("status") == "no_results" and not row.get("job_url") and not row.get("title")


def normalize_rows(rows: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Keep every Actor field, drop the no_results marker, and add derived fields plus run totals."""
    normalized: List[Dict[str, Any]] = []
    for row in rows:
        if not isinstance(row, dict):
            continue
        if _is_no_results_marker(row):
            continue
        normalized.append({**row, **_row_fields(row)})
    stats = run_stats(normalized)
    return [{**row, **stats} for row in normalized]


def normalize_row(row: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    rows = normalize_rows([row])
    return rows[0] if rows else None


def _csv_cell(value: Any) -> str:
    if value is None:
        return ""
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, (list, tuple)):
        return "; ".join(_csv_cell(item) for item in value if item is not None)
    if isinstance(value, dict):
        return json.dumps(value, ensure_ascii=False, sort_keys=True)
    return str(value)


def write_csv(rows: List[Dict[str, Any]], path: str) -> None:
    with open(path, "w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle, lineterminator="\n")
        writer.writerow(CSV_COLUMNS)
        for row in rows:
            writer.writerow([_csv_cell(row.get(column)) for column in CSV_COLUMNS])


def fetch(
    actor_input: Dict[str, Any],
    token: str,
    max_charge_usd: Optional[float] = None,
    timeout_secs: Optional[int] = None,
    memory_mb: Optional[int] = None,
) -> List[Dict[str, Any]]:
    url = build_run_url(
        max_charge_usd=max_charge_usd,
        timeout_secs=timeout_secs,
        memory_mb=memory_mb,
    )
    body = json.dumps(actor_input).encode("utf-8")
    request = Request(
        url,
        data=body,
        method="POST",
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
            "User-Agent": "starter-successfactors-jobs-scraper/1.0",
            "X-IE-Probe": "1",
        },
    )
    try:
        with urlopen(request, timeout=900) as response:
            payload = json.loads(response.read().decode("utf-8"))
    except HTTPError as exc:
        detail = exc.read().decode("utf-8", "replace")[:500]
        raise RuntimeError(f"Apify API returned HTTP {exc.code}: {detail}") from exc
    except URLError as exc:
        raise RuntimeError(f"Could not reach the Apify API: {exc.reason}") from exc
    if not isinstance(payload, list):
        raise RuntimeError(f"Unexpected response from the Apify API: {str(payload)[:500]}")
    return payload


def summarize(rows: List[Dict[str, Any]]) -> str:
    if not rows:
        return "0 SuccessFactors jobs returned"
    stats = run_stats(rows)
    return (
        f"{stats['records_returned']} SuccessFactors job(s), "
        f"{stats['unique_companies']} unique company(s), "
        f"{stats['with_description_count']} with a description"
    )


def split_url_args(values: Optional[List[str]]) -> List[str]:
    out: List[str] = []
    for value in values or []:
        out.extend(part.strip() for part in str(value).split(",") if part.strip())
    return out


def parse_args(argv: Optional[List[str]] = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Fetch public SAP SuccessFactors jobs with the SuccessFactors Jobs Scraper Apify Actor.",
        epilog=f"Actor page: {PRODUCT_URL}",
    )
    parser.add_argument(
        "--search-url",
        action="append",
        default=[],
        help='Public SuccessFactors career-search URL; repeatable or comma separated (default "https://jobs.sap.com/search/?q=data")',
    )
    parser.add_argument(
        "--start-url",
        action="append",
        default=[],
        help="Optional search URL or single job detail URL; repeatable or comma separated",
    )
    parser.add_argument("--query", default="", help="Optional post-filter keywords")
    parser.add_argument("--country", default="", help='Optional location text filter, for example "Germany"')
    parser.add_argument(
        "--posted-last-days",
        type=int,
        default=0,
        help="Keep jobs posted within the last N days, 0-3650 (default 0 = off)",
    )
    parser.add_argument(
        "--no-description",
        action="store_true",
        help="Set includeDescription to false and skip job descriptions",
    )
    parser.add_argument(
        "--max-results",
        type=int,
        default=DEFAULT_MAX_RESULTS,
        help="Maximum rows, 1-1000 (default 3)",
    )
    parser.add_argument(
        "--max-charge",
        type=float,
        default=None,
        help="Apify maxTotalChargeUsd cap; defaults to the computed worst case",
    )
    parser.add_argument("--timeout", type=int, default=None, help="Apify run timeout in seconds")
    parser.add_argument(
        "--memory",
        type=int,
        default=DEFAULT_MEMORY_MB,
        help="Apify run memory in MB, 512-1024 (default 512)",
    )
    parser.add_argument(
        "--token",
        default=None,
        help="Apify token (default: APIFY_TOKEN environment variable)",
    )
    parser.add_argument("--output", default=None, help="Write the full JSON rows to this file")
    parser.add_argument("--csv", dest="csv_path", default=None, help="Write a flat CSV to this file")
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Print the request without calling Apify",
    )
    return parser.parse_args(argv)


def main(argv: Optional[List[str]] = None) -> int:
    args = parse_args(argv)
    if args.memory < MIN_MEMORY_MB or args.memory > MAX_MEMORY_MB:
        print(
            f"Input error: --memory must be between {MIN_MEMORY_MB} and {MAX_MEMORY_MB}",
            file=sys.stderr,
        )
        return 2
    payload = build_input(
        search_urls=split_url_args(args.search_url),
        start_urls=split_url_args(args.start_url),
        query=args.query,
        country=args.country,
        posted_last_days=args.posted_last_days,
        include_description=not args.no_description,
        max_results=args.max_results,
    )
    computed_cap = estimate_cap(payload, args.memory)
    cap = args.max_charge if args.max_charge is not None else computed_cap
    if cap <= 0:
        print("Input error: --max-charge must be greater than 0", file=sys.stderr)
        return 2
    url = build_run_url(max_charge_usd=cap, timeout_secs=args.timeout, memory_mb=args.memory)
    if args.dry_run:
        print(
            json.dumps(
                {
                    "url": url,
                    "input": payload,
                    "max_total_charge_usd": cap,
                    "estimated_max_charge_usd": computed_cap,
                    "estimated_max_rows": payload["maxResults"],
                },
                indent=2,
            )
        )
        return 0
    token = args.token or os.environ.get("APIFY_TOKEN", "")
    if not token:
        print(
            f"Missing APIFY_TOKEN. Get a free token at {TOKEN_URL} and export APIFY_TOKEN.",
            file=sys.stderr,
        )
        return 2
    try:
        rows = fetch(
            payload,
            token,
            max_charge_usd=cap,
            timeout_secs=args.timeout,
            memory_mb=args.memory,
        )
    except RuntimeError as exc:
        print(str(exc), file=sys.stderr)
        return 1
    normalized = normalize_rows(rows)
    if args.output:
        with open(args.output, "w", encoding="utf-8") as handle:
            json.dump(normalized, handle, indent=2, ensure_ascii=False)
            handle.write("\n")
    if args.csv_path:
        write_csv(normalized, args.csv_path)
    if args.output or args.csv_path:
        print(summarize(normalized), file=sys.stderr)
        if args.output:
            print(f"JSON: {args.output}", file=sys.stderr)
        if args.csv_path:
            print(f"CSV: {args.csv_path}", file=sys.stderr)
    else:
        print(json.dumps(normalized, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
