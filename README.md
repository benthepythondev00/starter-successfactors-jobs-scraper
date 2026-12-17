# SuccessFactors Jobs Scraper Starter: Python and Node.js CLI for SAP Career Sites

Run the [SuccessFactors Jobs Scraper Apify Actor](https://apify.com/benthepythondev/successfactors-jobs-scraper) from a terminal with zero third-party dependencies. Pass one or more public SAP SuccessFactors career-search URLs and get one structured row per vacancy: `job_id`, `title`, `company`, `location`, `employment_type`, `requisition_id`, `posted_at`, `description`, `job_url`, `source`, `scraped_at`, `apply_url`, `valid_through`, `source_host` and `dedupe_key`. Python 3.9+ and Node.js 18+ clients share the same flags.

The default run is `{"searchUrls":["https://jobs.sap.com/search/?q=data"],"maxResults":3}`. On December 17, 2026 live run `mDD5kpYfMJV0eb9f7` (build `1.0.16`, dataset `XQHZNmrjO5HMzF3Lm`) returned three SAP Careers rows: `Data and Applied Scientist` in Bangalore (`REF5021Y`, posted `2026-12-14`), `Senior Data and Applied Scientist` in Bengaluru (`REF4988I`, posted `2026-12-15`) and `Journey Data Analyst` in Houston (`REF8399G`, posted `2026-12-14`). All three carry full descriptions and apply links on `jobs.smartrecruiters.com`. The run charged one `apify-actor-start` event and three `apify-default-dataset-item` events, `$0.00455` at Free-plan prices.

The starter validates the input, adds derived fields for URLs, application hosts, posting age and expiry, filters the `no_results` marker row, computes a worst-case Free-plan `maxTotalChargeUsd` cap and writes JSON or CSV. You need only a free Apify API token. The Actor reads public SAP SuccessFactors career pages without an employer account or login.

Last verified: December 17, 2026 against live Actor `dmfHcN8soryRPu6XA`, build `1.0.16` and run `mDD5kpYfMJV0eb9f7`.

## Quick start

1. Create a free Apify account and copy an API token from [Apify Console - API and Integrations](https://console.apify.com/settings/integrations). The Free plan includes $5 of monthly platform usage.
2. Export the token in your shell:

```bash
export APIFY_TOKEN="apify_api_..."
```

3. Fetch three SAP SuccessFactors jobs for `data` with Python or Node.js:

```bash
python3 python/successfactors_jobs_cli.py
node node/successfactors_jobs_cli.mjs
```

4. Search another SuccessFactors career site, filter by country and posting age, and write JSON plus CSV:

```bash
python3 python/successfactors_jobs_cli.py \
  --search-url "https://jobs.sap.com/search/?q=engineer" \
  --query engineer --country Germany --posted-last-days 14 \
  --max-results 10 --output jobs.json --csv jobs.csv
```

5. Preview the exact request and worst-case charge without calling Apify or reading a token:

```bash
node node/successfactors_jobs_cli.mjs --query data --max-results 20 --dry-run
```

Both commands print a JSON array of job rows. Add `--output jobs.json` to save the full rows or `--csv jobs.csv` to write a flat 41-column table for a spreadsheet, database or join.

### curl equivalent

```bash
curl -sS -X POST "https://api.apify.com/v2/acts/benthepythondev~successfactors-jobs-scraper/run-sync-get-dataset-items?maxTotalChargeUsd=0.00455&memory=512" \
  -H "Authorization: Bearer $APIFY_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"searchUrls":["https://jobs.sap.com/search/?q=data"],"query":"data","maxResults":3}'
```

For `maxResults=10` use `maxTotalChargeUsd=0.01505`. For `maxResults=1000` use `maxTotalChargeUsd=1.50005`.

## What is included

| File | Purpose |
| --- | --- |
| `python/successfactors_jobs_cli.py` | Zero-dependency Python 3.9+ CLI for `run-sync-get-dataset-items`, with repeatable `--search-url` and `--start-url`, `--query`, `--country`, `--posted-last-days`, `--no-description`, `--max-results`, dry-run preview, computed charge cap, JSON and CSV output |
| `node/successfactors_jobs_cli.mjs` | Zero-dependency Node.js 18+ ESM CLI with the same flags, validation, charge cap, dry-run output and CSV output |
| `examples/sample-input.json` | Ready input for the three-row SAP sample |
| `examples/sample-output.json` | Three real rows from live run `mDD5kpYfMJV0eb9f7` on December 17, 2026 (dataset `XQHZNmrjO5HMzF3Lm`), plus starter derived fields |
| `tests/test_starter.py` | Offline unit tests for input cleaning and clamping, URL and date helpers, derived fields, marker filtering, cost caps, CSV output, Python and Node parity, sample contracts, schema copies and README, SKILL and llms checks |
| `docs/starter-research.md` | Live pricing, competing SuccessFactors listings, customer voice, source behavior, data rights and verification notes |
| `schema/input-schema.json` | Input schema copied from the Actor package |
| `schema/dataset-schema.json` | Dataset view schema copied from the Actor package |
| `schema/output-schema.json` | Output schema copied from the Actor package |
| `schema/actor-snapshot.json` | Live Actor identity, per-plan pricing, default options, builds and sample run snapshot |
| `skills/successfactors-jobs-scraper-starter/SKILL.md` | Agent Skill for coding assistants |
| `llms.txt` | Short machine-readable map for coding agents |

## CLI options

| Option | Python | Node.js | Description |
| --- | --- | --- | --- |
| Search URL | `--search-url "https://jobs.sap.com/search/?q=data"` | `--search-url "https://jobs.sap.com/search/?q=data"` | Public SuccessFactors career-search URL. Repeatable or comma separated, maximum 20. Default: `https://jobs.sap.com/search/?q=data`. |
| Start URL | `--start-url "https://..."` | `--start-url "https://..."` | Optional search URL or single job detail URL (containing `/job/`). Repeatable or comma separated. When supplied without `--search-url`, the SAP default search URL is not added. |
| Query | `--query engineer` | `--query engineer` | Optional keywords sent to the career site search or used as an all-words post-filter. |
| Country | `--country Germany` | `--country Germany` | Optional location text filter; keeps rows whose location contains the value. Empty means off. |
| Posted last days | `--posted-last-days 14` | `--posted-last-days 14` | Keeps rows posted within the last N days, 0 to 3650. `0` means off and keeps jobs with no readable date. |
| No description | `--no-description` | `--no-description` | Set `includeDescription` to false for a lighter run without job description text. |
| Max results | `--max-results 3` | `--max-results 3` | Maximum rows, 1 to 1000 (CLI default 3, matches schema default and prefill). |
| Spending cap | `--max-charge 0.00455` | `--max-charge 0.00455` | Sent as Apify `maxTotalChargeUsd`. Default: computed worst case from `maxResults` and memory. |
| Timeout | `--timeout 300` | `--timeout 300` | Apify run timeout in seconds. |
| Memory | `--memory 512` | `--memory 512` | Apify run memory in MB, 512 to 1024 (default 512, keeps `apify-actor-start` at one event). |
| Token | `--token ...` | `--token ...` | Apify token. Default: `APIFY_TOKEN` environment variable. |
| JSON file | `--output jobs.json` | `--output jobs.json` | Write full rows to a file. |
| CSV file | `--csv jobs.csv` | `--csv jobs.csv` | Write the flat job table. |
| Dry run | `--dry-run` | `--dry-run` | Print the exact request, input and charge cap without calling Apify. |

Examples:

```bash
# Preview the request and spending cap before running
python3 python/successfactors_jobs_cli.py --search-url "https://jobs.sap.com/search/?q=data" --dry-run

# Fetch 10 recent German engineer jobs and write JSON plus CSV
node node/successfactors_jobs_cli.mjs \
  --search-url "https://jobs.sap.com/search/?q=engineer" \
  --country Germany --posted-last-days 14 --max-results 10 \
  --output jobs.json --csv jobs.csv

# Fetch one job detail page without descriptions
python3 python/successfactors_jobs_cli.py \
  --start-url "https://jobs.sap.com/en/jobs/744000166961030/data-and-applied-scientist/" \
  --no-description

# Set a lower spending ceiling than the computed worst case
python3 python/successfactors_jobs_cli.py --max-results 25 --max-charge 0.05
```

Both CLIs clamp `--max-results` to 1 to 1000 and `--posted-last-days` to 0 to 3650, cap `searchUrls` at 20 after trimming and removing duplicates, omit blank optional fields, keep `--memory` between 512 and 1024 MB and compute the cap before any call.

## Output and derived fields

Every row keeps the Actor fields:

| Field | Meaning |
| --- | --- |
| `job_id` | Requisition ID when present, otherwise the last path segment of `job_url`. |
| `title` | Job title from the detail page heading or JSON-LD `JobPosting`. |
| `company` | Employer name from the page site name, title suffix or host. |
| `location` | Job location text as shown on the detail page. |
| `employment_type` | Employment type such as `FULL_TIME` when the page or JSON-LD declares it. |
| `requisition_id` | Requisition ID parsed from the page metadata or JSON-LD identifier, else null. |
| `posted_at` | Posting date as published by the career site, for example `2026-12-14`. |
| `description` | Clean text description when `includeDescription` is true, else null. |
| `job_url` | Direct career-site job detail URL. |
| `source` | Always `successfactors`. |
| `scraped_at` | UTC timestamp when the row was normalized. |
| `apply_url` | Direct application URL from the apply link or `job_url`. |
| `valid_through` | Validity end date when the page or JSON-LD declares it, else null. |
| `source_host` | Hostname of `job_url`, for example `jobs.sap.com`. |
| `dedupe_key` | `requisition_id`, or `job_url` when there is no requisition ID. |

The starter adds fields that make an export easier to validate, join, filter and load into a spreadsheet or database:

| Field | Meaning |
| --- | --- |
| `job_url_host` | Lowercase hostname of `job_url`, else null. |
| `apply_host` | Lowercase hostname of `apply_url`, else null. |
| `job_url_slug` | Last non-empty path segment of `job_url`, for example `data-and-applied-scientist`, else null. |
| `job_url_id` | First all-digit path segment of `job_url`, for example `744000166961030`, else null. |
| `application_is_external` | True when `job_url_host` and `apply_host` both exist and differ, for example an ATS link on `jobs.smartrecruiters.com`. |
| `requisition_matches_job_id` | True when `requisition_id` is non-empty and equals `job_id`. |
| `has_requisition_id` | True when `requisition_id` is a non-empty string. |
| `has_description` | True when `description` is a non-empty string. |
| `description_chars` | Trimmed description length in characters, 0 when missing. |
| `description_words` | Whitespace-separated word count in the description, 0 when missing. |
| `has_posted_at` | True when `posted_at` is non-empty. |
| `posted_date` | `YYYY-MM-DD` prefix of `posted_at` when it is a valid ISO date, else null. |
| `posted_age_days` | Whole days between `scraped_at` and `posted_date`, clamped at 0; null when either date is not ISO. |
| `has_valid_through` | True when `valid_through` is non-empty. |
| `valid_through_date` | `YYYY-MM-DD` prefix of `valid_through` when it is a valid ISO date, else null. |
| `is_expired` | True when `valid_through_date` is earlier than the `scraped_at` date, else false. |
| `records_returned` | Job rows in the run after filtering the `no_results` marker. |
| `unique_job_ids` | Distinct non-empty `job_id` values in the run. |
| `unique_companies` | Distinct non-empty `company` values, case-insensitive. |
| `unique_locations` | Distinct non-empty `location` values, case-insensitive. |
| `unique_source_hosts` | Distinct non-empty `source_host` values (or `job_url_host` when missing), case-insensitive. |
| `with_description_count` | Rows with a non-empty description. |
| `with_requisition_id_count` | Rows with a non-empty requisition ID. |
| `with_posted_at_count` | Rows with a non-empty posting date. |
| `expired_count` | Rows where `is_expired` is true. |
| `external_apply_count` | Rows where `application_is_external` is true. |

The starter preserves every Actor field and adds the derived fields rather than rewriting Actor output. In CSV files, booleans are written as `true` or `false` and missing values as empty strings. Dates are parsed only from ISO `YYYY-MM-DD` prefixes. Other date formats are kept in `posted_at` and `valid_through` as the Actor returned them, and the derived date fields stay null.

## Behavior, coverage and limits

The Actor validates and bounds the input, opens each search URL or job detail URL, follows public career-site result links for up to 100 listing pages, opens each detail page and stops at `maxResults`. It reads the public page HTML and JSON-LD `JobPosting` data, de-duplicates by `job_id` or `job_url`, applies the `query`, `country` and `postedLastDays` filters, and saves one row per matching job. Jobs whose posted date cannot be parsed are kept when `postedLastDays` is set.

SAP's `jobs.sap.com` career site sits behind a Cloudflare managed challenge that returned HTTP 403 to plain HTTP clients from our test host. The Actor uses browser TLS impersonation through `curl_cffi` and tries direct access first, then a datacenter proxy, then a residential proxy, keeping the route that works for the rest of the run. Other SuccessFactors career sites usually answer directly. The Actor does not sign in to any HR system, does not bypass authentication and keeps no state between runs.

When a search returns no rows the Actor saves a single marker row `{"status": "no_results", "message": "The run finished and found no results for this input."}` and finishes SUCCEEDED. The starter filters that marker out, so an empty result prints `[]` and reports `0 SuccessFactors jobs returned`.

Input defaults on the live Actor are build `latest`, timeout 300 seconds and memory 512 MB. The starter pins `memory=512` so `apify-actor-start` is charged once. `maxResults` defaults to 3 on both the schema and the CLI.

## How is the cost calculated?

The Actor uses pay-per-event pricing with no monthly fee:

| Event | Free | Bronze | Silver | Gold | Platinum | Diamond |
| --- | --- | --- | --- | --- | --- | --- |
| `apify-actor-start` | $0.00005 | $0.000045 | $0.0000425 | $0.00004 | $0.0000375 | $0.000035 |
| `apify-default-dataset-item` | $0.0015 | $0.00135 | $0.001275 | $0.0012 | $0.001125 | $0.00105 |

The Free plan price is $1.50 per 1,000 results. The Store page lists "from $1.20 / 1,000 results", which is the Gold plan rate; Bronze is $0.00135, Silver $0.001275, Platinum $0.001125 and Diamond $0.00105 per result. The start event is charged once per GB of memory with a minimum of one event, so `memory=512` charges one start event.

The starter sends `maxTotalChargeUsd` equal to `ceil(memory / 1024) * $0.00005 + max(1, maxResults) * $0.0015` at Free-plan prices. Default input caps at `$0.00455`; `maxResults=10` caps at `$0.01505`; `maxResults=1000` caps at `$1.50005`. The cap is a ceiling, not a fixed charge: Apify charges only for the rows the Actor actually saves. Use `--dry-run` to inspect the exact request and cap before running, and `--max-charge` to set a lower ceiling.

## FAQ

**What does the SuccessFactors Jobs Scraper return?**
One JSON row per public job vacancy with job ID, title, company, location, employment type, requisition ID, posted date, description, job URL, apply URL, source host, dedupe key and scrape timestamp. The starter adds URL host, slug, numeric ID, external apply flag, posting age and expiry fields.

**Which career sites can I pass?**
Any public SAP SuccessFactors career site search URL, such as `https://jobs.sap.com/search/?q=data`, or a single job detail URL containing `/job/`. `searchUrls` accepts up to 20 URLs per run. `startUrls` accepts additional search or detail URLs.

**Does it need an employer login or API key?**
No. It reads only public career pages. You need a free Apify API token to call the Actor, from https://console.apify.com/settings/integrations.

**Why did my run return an empty list?**
The Actor returns a single `no_results` marker row when a search finds nothing or every source fails to load. The starter filters that row out, so `[]` means no matching jobs were found. Broaden `--query` or `--country`, remove `--posted-last-days`, or try another career site URL. Check the Actor run log when a site is behind a challenge or temporarily unavailable.

**Does it fetch full descriptions and apply links?**
Yes. Descriptions are included by default and `apply_url` is taken from the apply link on the detail page, falling back to the job URL. Add `--no-description` to skip description text for a lighter run.

**How much does a run cost?**
The Free plan charges $0.00005 per GB of memory for the start event and $0.0015 per saved result. The default three-row run costs at most $0.00455. The starter prints the exact ceiling with `--dry-run` and sends it as `maxTotalChargeUsd`.

**Can I export to CSV?**
Yes. Add `--csv jobs.csv` to write the flat table, or `--output jobs.json` to save the full JSON rows. Both flags work in the Python and Node.js clients.

## Data rights and attribution

SAP SuccessFactors career sites publish job vacancies for applicants on public pages. The Actor reads those public pages without signing in to an employer system or using a private API. `https://jobs.sap.com/robots.txt` and the SAP legal pages answered HTTP 403 Cloudflare challenges to our probe host on December 17, 2026, so this starter makes no claim about robots permissions for any specific employer site. Before redistributing rows, review each target career site's terms and robots rules plus SAP's terms.

Every row preserves `job_url`, `apply_url`, `source_host`, `job_id`, `requisition_id` and `scraped_at` so the record stays traceable to the publisher. Search results change continuously, so keep the run ID and observation time with any export. This is an independent MIT-licensed starter, not an official SAP, SuccessFactors or Apify product.

Product: https://apify.com/benthepythondev/successfactors-jobs-scraper. Data source example: https://jobs.sap.com/.
