---
name: successfactors-jobs-scraper-starter
description: Fetch public SAP SuccessFactors job vacancies with the SuccessFactors Jobs Scraper Apify Actor. Returns JSON rows with job_id, title, company, location, employment_type, requisition_id, posted_at, description, job_url, source, scraped_at, apply_url, valid_through, source_host and dedupe_key plus derived job_url_host, apply_host, job_url_slug, job_url_id, application_is_external, requisition_matches_job_id, has_description, description_chars, description_words, posted_date, posted_age_days, is_expired and run totals. Use for SAP SuccessFactors career-site job research, hiring-signal lists, requisition tracking and CSV exports in Python or Node.js. No employer login needed.
---

# SuccessFactors Jobs Scraper Starter

## What this skill does

This skill runs the public [SuccessFactors Jobs Scraper Apify Actor](https://apify.com/benthepythondev/successfactors-jobs-scraper) and returns public SAP SuccessFactors career-site vacancies as structured JSON. Each row carries `job_id`, `title`, `company`, `location`, `employment_type`, `requisition_id`, `posted_at`, `description`, `job_url`, `source`, `scraped_at`, `apply_url`, `valid_through`, `source_host` and `dedupe_key`, plus starter fields `job_url_host`, `apply_host`, `job_url_slug`, `job_url_id`, `application_is_external`, `requisition_matches_job_id`, `has_requisition_id`, `has_description`, `description_chars`, `description_words`, `has_posted_at`, `posted_date`, `posted_age_days`, `has_valid_through`, `valid_through_date`, `is_expired`, `records_returned`, `unique_job_ids`, `unique_companies`, `unique_locations`, `unique_source_hosts`, `with_description_count`, `with_requisition_id_count`, `with_posted_at_count`, `expired_count` and `external_apply_count`. Only a free Apify token is needed.

Use it when a task asks for jobs from an employer that runs SAP SuccessFactors, such as `jobs.sap.com`, SAP SuccessFactors career-search URLs, requisition IDs, posting dates, job descriptions, apply links or a CSV of enterprise vacancies for a lead list, job board, labour-market analysis or agent workflow. The Actor opens search and detail pages over public HTTP, reads HTML and JSON-LD `JobPosting` data, de-duplicates rows and stops at `maxResults`. It does not sign in to an HR system, use an employer API key or keep state between runs.

## Setup

1. Get an Apify API token from [Apify Console](https://console.apify.com/settings/integrations) and export it as `APIFY_TOKEN`.
2. Run the bundled starter from this repository:

```bash
python3 python/successfactors_jobs_cli.py --query data --max-results 3 --output jobs.json --csv jobs.csv
```

3. Or call the Actor directly:

```bash
curl -sS -X POST "https://api.apify.com/v2/acts/benthepythondev~successfactors-jobs-scraper/run-sync-get-dataset-items?maxTotalChargeUsd=0.00455&memory=512" \
  -H "Authorization: Bearer $APIFY_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"searchUrls":["https://jobs.sap.com/search/?q=data"],"query":"data","maxResults":3}'
```

4. Or use the Node.js client with the same flags:

```bash
node node/successfactors_jobs_cli.mjs --search-url "https://jobs.sap.com/search/?q=engineer" --country Germany --posted-last-days 14 --max-results 10 --output jobs.json --csv jobs.csv
```

## Inputs

| Field | Type | Notes |
| --- | --- | --- |
| `searchUrls` | array | Public SuccessFactors career-search URLs, up to 20. Default and prefill: `["https://jobs.sap.com/search/?q=data"]`. A value without a scheme gets `https://` prepended by the starter. |
| `startUrls` | array | Optional search URLs or single job detail URLs containing `/job/`. Used together with `searchUrls`. When supplied without `searchUrls`, no default SAP search URL is added. |
| `query` | string | Optional keywords sent to the career site search or used as an all-words post-filter. Default `""`. |
| `country` | string | Optional location text filter such as `Germany`; keeps rows whose location contains the value. Default `""`. |
| `postedLastDays` | integer | Keeps jobs posted within the last N days, 0 to 3650. `0` means off and keeps jobs with no readable date. Default `0`. |
| `includeDescription` | boolean | Include the clean public job description. Default `true`. |
| `maxResults` | integer | Rows to save, 1 to 1000. Schema default and prefill: 3. CLI default: 3. |

The CLI also accepts repeatable `--search-url` and `--start-url` (comma separated values work too), `--query`, `--country`, `--posted-last-days`, `--no-description`, `--max-results`, `--max-charge`, `--timeout`, `--memory` (512 to 1024), `--token`, `--output`, `--csv` and `--dry-run`.

## Output fields

| Field | Meaning |
| --- | --- |
| `job_id` | Requisition ID when present, otherwise the last path segment of `job_url`. |
| `title` | Job title from the detail page heading or JSON-LD `JobPosting`. |
| `company` | Employer name from the page site name, title suffix or host. |
| `location` | Job location text as shown on the detail page. |
| `employment_type` | Employment type when the page or JSON-LD declares it, for example `FULL_TIME`. |
| `requisition_id` | Requisition ID parsed from the page or JSON-LD identifier, else null. |
| `posted_at` | Posting date as published by the career site, for example `2026-12-14`. |
| `description` | Clean text description when `includeDescription` is true, else null. |
| `job_url` | Direct career-site job detail URL. |
| `source` | Always `successfactors`. |
| `scraped_at` | UTC timestamp when the row was normalized. |
| `apply_url` | Direct application URL from the apply link or `job_url`. |
| `valid_through` | Validity end date when the page or JSON-LD declares it, else null. |
| `source_host` | Hostname of `job_url`, for example `jobs.sap.com`. |
| `dedupe_key` | `requisition_id`, or `job_url` when there is no requisition ID. |
| `job_url_host` | Lowercase hostname of `job_url`, else null. |
| `apply_host` | Lowercase hostname of `apply_url`, else null. |
| `job_url_slug` | Last non-empty path segment of `job_url`, else null. |
| `job_url_id` | First all-digit path segment of `job_url`, else null. |
| `application_is_external` | True when `job_url_host` and `apply_host` both exist and differ. |
| `requisition_matches_job_id` | True when `requisition_id` is non-empty and equals `job_id`. |
| `has_requisition_id` | True when `requisition_id` is non-empty. |
| `has_description` | True when `description` is non-empty. |
| `description_chars` | Trimmed description length in characters. |
| `description_words` | Whitespace-separated description word count. |
| `has_posted_at` | True when `posted_at` is non-empty. |
| `posted_date` | `YYYY-MM-DD` prefix of `posted_at` when it is a valid ISO date, else null. |
| `posted_age_days` | Whole days between `scraped_at` and `posted_date`, clamped at 0, else null. |
| `has_valid_through` | True when `valid_through` is non-empty. |
| `valid_through_date` | `YYYY-MM-DD` prefix of `valid_through` when it is a valid ISO date, else null. |
| `is_expired` | True when `valid_through_date` is earlier than the `scraped_at` date. |
| `records_returned` | Job rows in the run after filtering the `no_results` marker. |
| `unique_job_ids` | Distinct non-empty `job_id` values. |
| `unique_companies` | Distinct non-empty company names, case-insensitive. |
| `unique_locations` | Distinct non-empty location labels, case-insensitive. |
| `unique_source_hosts` | Distinct non-empty source hosts, case-insensitive. |
| `with_description_count` | Rows with a non-empty description. |
| `with_requisition_id_count` | Rows with a non-empty requisition ID. |
| `with_posted_at_count` | Rows with a non-empty posting date. |
| `expired_count` | Rows where `is_expired` is true. |
| `external_apply_count` | Rows where `application_is_external` is true. |

## Cost rule

The Free Apify plan charges $0.0015 per result ($1.50 per 1,000 results) plus a $0.00005 Actor Start event per GB of memory with a minimum of one event. Bronze pays $0.00135 per result and $0.000045 per start event, Silver $0.001275 and $0.0000425, Gold $0.0012 ($1.20 per 1,000 from the Store page) and $0.00004, Platinum $0.001125 and $0.0000375, Diamond $0.00105 and $0.000035. The starter computes `maxTotalChargeUsd` as `ceil(memory / 1024) * $0.00005 + max(1, maxResults) * $0.0015` at Free-plan prices, sets `memory=512` so the start event is charged once, and prints the request with `--dry-run` before spending. Default input caps at `$0.00455`; `maxResults=10` caps at `$0.01505`; `maxResults=1000` caps at `$1.50005`. Apify charges only for rows actually saved; a no-results run saves one marker row and is charged for one result.

## Limits and data quirks

SAP's `jobs.sap.com` career site sits behind a Cloudflare managed challenge that returned HTTP 403 to plain HTTP clients from our test host. The Actor uses `curl_cffi` browser TLS impersonation and a route ladder (direct, datacenter proxy, residential proxy) and keeps the route that passes for the rest of the run. Other SuccessFactors career sites usually answer directly. The Actor follows up to 100 listing pages of result links, opens each detail page and stops at `maxResults`. It reads public HTML and JSON-LD `JobPosting` data only and does not sign in or call a private HR API. A zero-row run saves one `{"status": "no_results", "message": "The run finished and found no results for this input."}` marker row that the starter filters out. Date-derived fields require ISO `YYYY-MM-DD` formatting; other date strings stay in `posted_at` and `valid_through` with null derived fields. `company` may fall back to the host or page title when a career site publishes no employer name.

## Data rights

The Actor reads public career pages published for applicants. `https://jobs.sap.com/robots.txt` and SAP legal pages answered HTTP 403 Cloudflare challenges to our probe host on December 17, 2026, so no robots permission claim is made for any employer site. Check each target career site's current terms and robots rules and SAP's terms before redistributing rows. Keep `job_url`, `apply_url`, `source_host`, `job_id`, `requisition_id` and `scraped_at` with any reuse, and note the run ID and observation time because job listings change. The starter stores nothing beyond the files you ask it to write. This is an independent MIT-licensed starter, not an official SAP, SuccessFactors or Apify product.

## Files

- `python/successfactors_jobs_cli.py` and `node/successfactors_jobs_cli.mjs`: zero-dependency CLIs with `--search-url`, `--start-url`, `--query`, `--country`, `--posted-last-days`, `--no-description`, `--max-results`, `--max-charge`, `--timeout`, `--memory`, `--dry-run`, `--output` and `--csv`
- `examples/sample-input.json` and `examples/sample-output.json`: real input and three rows from live run `mDD5kpYfMJV0eb9f7`
- `docs/starter-research.md`: live pricing, competing listings, source behavior and verification notes
- `schema/`: input, dataset, output and actor snapshot JSON
- `llms.txt`: compact repository map
