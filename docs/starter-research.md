# SuccessFactors Jobs Scraper starter: research and verification notes

Checked on 2026-12-17 against the live Apify API, the Actor source, the public Apify Store listings and a live Actor run.

## Product facts

- Actor: `benthepythondev/successfactors-jobs-scraper` (id `dmfHcN8soryRPu6XA`), page https://apify.com/benthepythondev/successfactors-jobs-scraper
- Live title: "SuccessFactors Jobs Scraper - Public Career Data"
- Live description: "Collect public SAP SuccessFactors vacancies with title, employer, location, requisition ID, employment type, description and job URL."
- Actor stats from the live API on 2026-12-17 after this job's sample run: 358 total runs, 9 total users, 1 user in the last 7 and 30 days, 3 users in the last 90 days, 0 ratings, 0 reviews, 0 bookmarks, 16 total builds. Public run stats for the last 30 days: 29 SUCCEEDED, 0 FAILED, 0 ABORTED, 0 TIMED-OUT. The Store markdown line is "9 total users, 1 monthly users, 100.0% runs succeeded, 0 bookmarks" and "No ratings yet".
- Default run options from the live API: build `latest`, timeout 300 seconds, memory 512 MB. The package declares `minMemoryMbytes: 512` and `maxMemoryMbytes: 1024`; the starter sends `memory=512` so `apify-actor-start` is charged once.
- Latest and beta tagged build at the start of this job: `1.0.16` (`ANiNJ3qfXRBcIwSj6`), finished 2026-11-27T10:49:15.652Z, SUCCEEDED.
- Beta build for this job: `1.0.17` (`S72O0E6jkDQyjOsXf`), finished 2026-12-17T12:35:57.483Z, SUCCEEDED. Beta run `GiW7RCegJqAMG32I9` (dataset `H1pg7qkJVvKzXlaao`) returned 3 rows for the sample input, charged 1 `apify-actor-start` and 3 `apify-default-dataset-item` events, and finished in about 10 seconds.
- Input schema: `searchUrls` (array of strings, up to 20, default and prefill `["https://jobs.sap.com/search/?q=data"]`), `startUrls` (array of optional search or single job detail URLs, default `[]`), `query` (string, default `""`), `country` (string, default `""`), `postedLastDays` (integer 0 to 3650, default 0), `includeDescription` (boolean, default and prefill true) and `maxResults` (integer 1 to 1000, default and prefill 3). `required` is empty.
- Output: one row per accepted vacancy with `job_id`, `title`, `company`, `location`, `employment_type`, `requisition_id`, `posted_at`, `description`, `job_url`, `source`, `scraped_at`, `apply_url`, `valid_through`, `source_host` and `dedupe_key`. When a search returns nothing the dataset holds a single `{"status": "no_results", "message": "The run finished and found no results for this input."}` marker row.

### Live pricing (pay per event, per plan)

| Event | Free | Bronze | Silver | Gold | Platinum | Diamond |
| --- | --- | --- | --- | --- | --- | --- |
| `apify-actor-start` | $0.00005 | $0.000045 | $0.0000425 | $0.00004 | $0.0000375 | $0.000035 |
| `apify-default-dataset-item` | $0.0015 | $0.00135 | $0.001275 | $0.0012 | $0.001125 | $0.00105 |

The Free plan price is $1.50 per 1,000 results. The Store page offer "from $1.20 / 1,000 results" is the Gold plan rate; Bronze is $0.00135, Silver $0.001275, Platinum $0.001125 and Diamond $0.00105 per result. The start event is charged once per GB of memory with a minimum of one event.

## Live sample run used for the example rows

- Run `mDD5kpYfMJV0eb9f7`, dataset `XQHZNmrjO5HMzF3Lm`, started 2026-12-17T12:26:13.127Z, finished 2026-12-17T12:26:33.565Z, build `1.0.16` (`ANiNJ3qfXRBcIwSj6`), SUCCEEDED.
- Input `{"searchUrls":["https://jobs.sap.com/search/?q=data"],"query":"data","maxResults":3}` with `maxTotalChargeUsd=0.00455`, `memory=512` and timeout 300.
- Three rows returned. `REF5021Y`, `Data and Applied Scientist`, `SAP Careers`, `Bangalore, Karnataka, India`, `FULL_TIME`, posted `2026-12-14`, job URL `https://jobs.sap.com/en/jobs/744000166961030/data-and-applied-scientist/`, apply URL `https://jobs.smartrecruiters.com/SAPITBusinessSysteme/744000166961030-data-and-applied-scientist?oga=true`. `REF4988I`, `Senior Data and Applied Scientist`, `SAP Careers`, `Bengaluru, India`, posted `2026-12-15`, job URL `https://jobs.sap.com/en/jobs/744000167224019/senior-data-and-applied-scientist/`. `REF8399G`, `Journey Data Analyst`, `SAP Careers`, `Houston, TX, United States`, posted `2026-12-14`, job URL `https://jobs.sap.com/en/jobs/744000167037811/journey-data-analyst/`.
- Charged events on the run: 1 `apify-actor-start` and 3 `apify-default-dataset-item`; `usageTotalUsd` `0.004114864062029455`.
- All three rows carry full descriptions (5,906, 7,874 and 6,189 characters), external apply links on `jobs.smartrecruiters.com`, `valid_through: null`, and `requisition_id` matching `job_id`.

## Source behavior verified from `successfactors-jobs-scraper/apify-actor/src/main.py`

- Reads `searchUrls` (cap 20 in the schema), optional `startUrls`, `query`, `country`, `postedLastDays`, `includeDescription` and `maxResults` (clamped 1 to 1000, default 3). When both URL lists are empty it falls back to `https://jobs.sap.com/search/?q=data`.
- A source URL is treated as a job detail URL when its path contains `/job/` or matches `/jobs/<digits>/` and does not start with `/search`. Detail URLs are fetched directly; search URLs are opened, result links are collected from anchors containing `/job/` or `/jobs/`, and up to 100 listing pages are followed.
- `jobs.sap.com/search/?q=x` maps to `https://jobs.sap.com/en/jobs/?search=x` because a bare `/search/` answers the Cloudflare challenge. The Actor fetches with `curl_cffi` browser TLS impersonation and a route ladder: direct with `chrome124`, then datacenter proxy with `safari15_5`, then residential proxy with `chrome124`, keeping the first route that answers HTTP 200 for the rest of the run.
- Detail parsing reads the JSON-LD `JobPosting` object, the page heading, the `Requisition ID:` and `Employment Type:` metadata line, the `.jobdescription` block and the apply link. `company` comes from `og:site_name`, then a title suffix, then the host. `apply_url` joins the first apply link against `job_url` and falls back to `job_url`.
- Filters keep a row when its dedupe key is new, the title is non-empty, the query matches all words across title, company, location and description (when the search route did not already send the query), the country text appears in location, and the posting date is within `postedLastDays` when that value is above 0. Unparseable posted dates are kept.
- A zero-row run pushes one `{"status": "no_results", "message": "The run finished and found no results for this input."}` marker row and finishes SUCCEEDED. The starter filters that marker out.
- The Actor does not sign in, call a private HR API, run a browser or keep state between runs.

## Live upstream probes (2026-12-17)

- `https://jobs.sap.com/search/?q=data` and `https://jobs.sap.com/robots.txt` answered HTTP 403 Cloudflare "Just a moment..." pages to plain curl and to `curl_cffi` with `chrome`, `chrome124` and `safari15_5` fingerprints from this VPS. The live Actor passed the challenge through its proxy route ladder and returned three rows.
- `https://www.sap.com/about/legal/terms-of-use.html` and `https://www.sap.com/products/hcm/recruiting.html` answered HTTP 403 to the probe request. No robots permission or open-data license was confirmed on the checked pages, so the starter makes no permission claim.
- The Apify Actor page, its `.md` twin, its `/api/openapi` endpoint and the builder profile answered HTTP 200. The `.md` twin reported "from $1.20 / 1,000 results", "9 total users, 1 monthly users, 100.0% runs succeeded, 0 bookmarks" and "No ratings yet".
- `gh api repos/benthepythondev00/starter-successfactors-jobs-scraper` returned 404 and no `starter-successfactors-jobs-scraper` directory existed under `_marketing/ecosystem/` when this job started.

## Adjacent and competing Store listings (Apify Store API, 2026-12-17)

The Store search for `successfactors`, `successfactors jobs`, `sap jobs` and `sap careers` returned a small direct category with 9 SuccessFactors-specific listings and a much larger adjacent career-site and ATS jobs category. All direct SuccessFactors listings had no written reviews or ratings on 2026-12-17.

| Actor | Monthly (total) users | Rating | Price | Notes |
| --- | --- | --- | --- | --- |
| [signalcrawl/successfactors-jobs-api](https://apify.com/signalcrawl/successfactors-jobs-api) | 7 (47) | No ratings | $1.50 per 1,000 results ($0.0015 result, $0.00005 start) | Category leader; 687 total runs, 100.0% succeeded, 1 bookmark; public SuccessFactors, Recruiting Marketing and jobs2web.com career sites, search listings and detail pages, plain-text and optional HTML descriptions, dedupe keys |
| [yugenox/successfactors-jobs-scraper](https://apify.com/yugenox/successfactors-jobs-scraper) | 3 (7) | No ratings | $1.50 per 1,000 jobs ($0.0015 per job) | 236 total runs, 100.0% succeeded; classic and Career Site Builder sites, keyword and location search or full catalogs, 65 employer presets, extra site fields |
| [glitchbound/successfactors-jobs-api](https://apify.com/glitchbound/successfactors-jobs-api) | 1 (2) | No ratings | from $1.50 per 1,000 job postings ($0.003 result, $0.02 company, $0.00005 start) | 225 total runs; title claims 83,000 SuccessFactors job listings; country, seniority, postedAfter and newWithin filters, company event priced separately |
| [thejobsapi/successfactors-jobs-api](https://apify.com/thejobsapi/successfactors-jobs-api) | 1 (2) | No ratings | $0.50 per 1,000 jobs ($0.0005 per job-returned) | 38 total runs; SAP SuccessFactors Jobs API limited to US and Canada |
| [joesimo/successfactors-jobs](https://apify.com/joesimo/successfactors-jobs) | 1 (2) | No ratings | $0.50 per 1,000 listing jobs ($0.0005 job, $0.0015 job-with-details) | 27 total runs; any SuccessFactors career site, two detail tiers |
| [ahmed_jasarevic/sap-scraper](https://apify.com/ahmed_jasarevic/sap-scraper) | 1 (2) | No ratings | $1.50 per 1,000 results ($0.0015 result, $0.00005 start) | 12 total runs; title highlights $1.50/1K |
| [koatiromeo/sap-successfactors-jobs-scraper](https://apify.com/koatiromeo/sap-successfactors-jobs-scraper) | 1 (2) | No ratings | $2.00 per 1,000 jobs ($0.002 job-scraped) | 16 total runs |
| [actor-forge/successfactors-jobs](https://apify.com/actor-forge/successfactors-jobs) | 1 (2) | No ratings | $1.50 per 1,000 results ($0.0015 job-result, $0.00005 start) | 14 total runs; career sites to JSON |
| [notarealgamedev/successfactors-jobs](https://apify.com/notarealgamedev/successfactors-jobs) | 1 (2) | No ratings | $8.00 per 1,000 results ($0.008 per dataset item) plus $0.00005 start | 13 total runs; title advertises full ads, pay and job alerts |
| [benthepythondev/successfactors-jobs-scraper](https://apify.com/benthepythondev/successfactors-jobs-scraper) (this Actor) | 1 (9) | No ratings | $1.50 per 1,000 results on Free ($0.0015/result), $1.20 on Gold ($0.0012/result), $0.00005 start | 358 total runs, 100.0% runs succeeded; public career-search and detail pages, JSON-LD and HTML parsing, query, country, postedLastDays and description controls |

Adjacent career-site and ATS job listings show the wider demand pool:

| Actor | Monthly (total) users | Rating | Notes |
| --- | --- | --- | --- |
| [fantastic-jobs/career-site-job-listing-api](https://apify.com/fantastic-jobs/career-site-job-listing-api) | 1,649 (10,452) | 4.11 from 14 ratings | 1,516,910 total runs; broad career-site job API |
| [jobo.world/ats-jobs-api](https://apify.com/jobo.world/ats-jobs-api) | 415 (1,393) | 4.58 from 3 ratings | 142,818 total runs; career-site jobs API |
| [openclawai/career-site-ats-jobs-scraper](https://apify.com/openclawai/career-site-ats-jobs-scraper) | 79 (197) | 5.00 from 3 ratings | 1,375 total runs; career-site and ATS jobs |
| [memo23/career-site-ats-jobs-api](https://apify.com/memo23/career-site-ats-jobs-api) | 55 (366) | 5.00 from 6 ratings | 4,532 total runs; 116 ATS career sites |

Our Actor's Free price matches five direct competitors at $1.50 per 1,000 results and sits above the two $0.50 listings. The direct category has low adoption and no written reviews, while adjacent career-site APIs carry 10 to 100 times the traffic. No price or plan change is proposed in this job. The starter makes first use and the cost ceiling explicit so a developer can try the Actor on the default input in one command.

## Voice of the customer and market context

- Written reviews on the direct SuccessFactors listings were empty on 2026-12-17. Reviews on adjacent career-site and ATS job Actors show what buyers ask for:
  - "Need to be able to eliminate or just segment the country you desire to receive leads." 4 stars, on [jobo.world/ats-jobs-api reviews](https://apify.com/jobo.world/ats-jobs-api/reviews). This supports the starter's `--country` flag and derived location fields.
  - "Kick ass product, highly accurate, great company data enrichment, and a great rate! 6 weeks in and very happy" 5 stars, on [jobo.world/ats-jobs-api reviews](https://apify.com/jobo.world/ats-jobs-api/reviews). Accuracy and price value are what buyers praise.
  - "it is very faster than job scraper i used to use before and quality is also good" 5 stars, on [pk07007/ats-jobs-api reviews](https://apify.com/pk07007/ats-jobs-api/reviews). Speed and output quality matter.
  - "I recommend each one of you to use this actor and this actor and its developer both deserves claps and 5 star rating. Must include in your list." 5 stars, on [memo23/career-site-ats-jobs-api reviews](https://apify.com/memo23/career-site-ats-jobs-api/reviews).
- Apify buyer preferences recorded in the engine playbook: buyers value clean data, per-run spending caps and easy API or n8n use, and dislike costs that climb at scale and runs without a cost estimate (https://www.trustpilot.com/review/apify.com?page=3 cited in the playbook; the Trustpilot page answered HTTP 403 to this session's probe). Exact category revenue and conversion rates are not public, so this research makes no revenue claim.

## Data rights and attribution

- The Actor reads public career pages published for applicants. It does not sign in to an HR system, use an employer API key or copy competitor code, branding or listing text.
- `https://jobs.sap.com/robots.txt` answered HTTP 403 Cloudflare challenges to plain curl and `curl_cffi` probes from this host on 2026-12-17. SAP legal pages also answered HTTP 403. No robots permission or open-data license was confirmed for jobs.sap.com or the other employer sites, so the starter tells users to check each target career site's terms and robots rules plus SAP terms before redistribution.
- Every row preserves `job_url`, `apply_url`, `source_host`, `job_id`, `requisition_id` and `scraped_at`. Keep the run ID, dataset ID and observation time with reused rows.
- The starter links only to Apify pages, Apify API docs and the example data source `jobs.sap.com`. It copies no competitor code or review content into the package. It is an independent MIT-licensed project, not an official SAP, SuccessFactors or Apify product.

## Why a starter for this Actor

- No public starter repository existed for this Actor: `gh api repos/benthepythondev00/starter-successfactors-jobs-scraper` returned 404 on 2026-12-17, and no `starter-successfactors-jobs-scraper` directory existed under `_marketing/ecosystem/`.
- The Actor had 1 monthly user and 9 total users on 2026-12-17 while direct competitors had between 1 and 7 monthly users. The gap is discovery and a clear first run rather than missing core fields.
- The default input returns three real SAP Careers rows with descriptions and apply links. The starter adds URL, host, requisition, posting age and expiry fields that make filtering, joins and spreadsheet exports easier, and prints an exact cost cap before spending.

## What the starter adds beyond the raw Actor

| Field | Rule |
| --- | --- |
| `job_url_host` | Lowercase hostname of `job_url`, else null |
| `apply_host` | Lowercase hostname of `apply_url`, else null |
| `job_url_slug` | Last non-empty path segment of `job_url`, else null |
| `job_url_id` | First all-digit path segment of `job_url`, else null |
| `application_is_external` | True when `job_url_host` and `apply_host` both exist and differ |
| `requisition_matches_job_id` | True when `requisition_id` is non-empty and equals `job_id` |
| `has_requisition_id` | True when `requisition_id` is non-empty |
| `has_description` | True when `description` is non-empty |
| `description_chars` | Trimmed description length in characters, 0 when missing |
| `description_words` | Whitespace-separated description word count, 0 when missing |
| `has_posted_at` | True when `posted_at` is non-empty |
| `posted_date` | `YYYY-MM-DD` prefix of `posted_at` when it is a valid ISO date, else null |
| `posted_age_days` | Whole days between `scraped_at` and `posted_date`, clamped at 0, null when either date is not ISO |
| `has_valid_through` | True when `valid_through` is non-empty |
| `valid_through_date` | `YYYY-MM-DD` prefix of `valid_through` when it is a valid ISO date, else null |
| `is_expired` | True when `valid_through_date` is earlier than the `scraped_at` date, else false |
| `records_returned` | Job rows after filtering the `no_results` marker |
| `unique_job_ids` | Distinct non-empty `job_id` values |
| `unique_companies` | Distinct non-empty company names, case-insensitive |
| `unique_locations` | Distinct non-empty location labels, case-insensitive |
| `unique_source_hosts` | Distinct non-empty source hosts (or `job_url_host`), case-insensitive |
| `with_description_count` | Rows with a non-empty description |
| `with_requisition_id_count` | Rows with a non-empty requisition ID |
| `with_posted_at_count` | Rows with a non-empty posting date |
| `expired_count` | Rows where `is_expired` is true |
| `external_apply_count` | Rows where `application_is_external` is true |

The CLIs also cap `searchUrls` at 20, validate or default `startUrls`, clamp `--max-results` to 1 to 1000 and `--posted-last-days` to 0 to 3650, validate memory between 512 and 1024 MB, compute the Free-plan worst-case `maxTotalChargeUsd` from `maxResults` and memory, support JSON and CSV output and print the exact request with `--dry-run` without reading `APIFY_TOKEN`.

## Verified commands

```bash
python3 -m unittest discover -s tests -p 'test_*.py'
python3 python/successfactors_jobs_cli.py --query data --max-results 3 --dry-run
node node/successfactors_jobs_cli.mjs --search-url "https://jobs.sap.com/search/?q=engineer" --country Germany --posted-last-days 14 --max-results 20 --dry-run
```

## Sources

- https://apify.com/benthepythondev/successfactors-jobs-scraper
- https://api.apify.com/v2/acts/dmfHcN8soryRPu6XA
- https://apify.com/benthepythondev/successfactors-jobs-scraper.md
- https://apify.com/benthepythondev/successfactors-jobs-scraper/api/openapi
- https://apify.com/signalcrawl/successfactors-jobs-api
- https://apify.com/yugenox/successfactors-jobs-scraper
- https://apify.com/glitchbound/successfactors-jobs-api
- https://apify.com/thejobsapi/successfactors-jobs-api
- https://apify.com/joesimo/successfactors-jobs
- https://apify.com/ahmed_jasarevic/sap-scraper
- https://apify.com/koatiromeo/sap-successfactors-jobs-scraper
- https://apify.com/actor-forge/successfactors-jobs
- https://apify.com/notarealgamedev/successfactors-jobs
- https://apify.com/fantastic-jobs/career-site-job-listing-api
- https://apify.com/jobo.world/ats-jobs-api
- https://apify.com/jobo.world/ats-jobs-api/reviews
- https://apify.com/openclawai/career-site-ats-jobs-scraper
- https://apify.com/memo23/career-site-ats-jobs-api
- https://apify.com/memo23/career-site-ats-jobs-api/reviews
- https://apify.com/pk07007/ats-jobs-api/reviews
- https://jobs.sap.com/
- https://jobs.sap.com/robots.txt
- https://www.sap.com/about/legal/terms-of-use.html
- https://docs.apify.com/actors/monetize/pay-per-event
