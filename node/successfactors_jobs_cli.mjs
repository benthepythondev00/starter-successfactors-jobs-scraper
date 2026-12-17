#!/usr/bin/env node
// Zero-dependency CLI starter for the SuccessFactors Jobs Scraper Apify Actor.
//
// Usage:
//   export APIFY_TOKEN="apify_api_..."
//   node node/successfactors_jobs_cli.mjs
//   node node/successfactors_jobs_cli.mjs --query data --country Germany --posted-last-days 7
//   node node/successfactors_jobs_cli.mjs --search-url https://jobs.sap.com/search/?q=data --max-results 10
//   node node/successfactors_jobs_cli.mjs --start-url https://jobs.sap.com/en/jobs/744000166961030/data-and-applied-scientist/ --no-description
//   node node/successfactors_jobs_cli.mjs --output jobs.json --csv jobs.csv
//   node node/successfactors_jobs_cli.mjs --dry-run

import { writeFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

const ACTOR_ID = "benthepythondev~successfactors-jobs-scraper";
const API_BASE = "https://api.apify.com/v2";
const PRODUCT_URL = "https://apify.com/benthepythondev/successfactors-jobs-scraper";
const TOKEN_URL = "https://console.apify.com/settings/integrations";
const DEFAULT_SEARCH_URL = "https://jobs.sap.com/search/?q=data";
const DEFAULT_MAX_RESULTS = 3;
const MAX_RESULTS_LIMIT = 1000;
const MAX_SEARCH_URLS = 20;
const MAX_POSTED_LAST_DAYS = 3650;
const START_EVENT_USD = 0.00005;
const RESULT_EVENT_USD = 0.0015;
const DEFAULT_MEMORY_MB = 512;
const MIN_MEMORY_MB = 512;
const MAX_MEMORY_MB = 1024;

const ACTOR_FIELDS = [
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
];

const DERIVED_FIELDS = [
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
];

const CSV_COLUMNS = [...ACTOR_FIELDS, ...DERIVED_FIELDS];
const ISO_DATE_RE = /^(\d{4})-(\d{2})-(\d{2})/;

function cleanText(value) {
  return String(value ?? "").replace(/\s+/g, " ").trim();
}

function parseIntStrict(value, fallback) {
  if (typeof value === "number" && Number.isFinite(value)) return Math.trunc(value);
  if (typeof value === "string" && /^[+-]?\d+$/.test(value.trim())) {
    return Number.parseInt(value.trim(), 10);
  }
  return fallback;
}

function absoluteUrl(value) {
  let text = cleanText(value);
  if (!text || /\s/.test(text)) return null;
  if (!/^[a-z][a-z0-9+.-]*:\/\//i.test(text)) text = `https://${text}`;
  let parsed;
  try {
    parsed = new URL(text);
  } catch {
    return null;
  }
  if (!["http:", "https:"].includes(parsed.protocol) || !parsed.hostname) return null;
  return text;
}

function cleanUrls(urls = null, limit = null) {
  if (urls === null || urls === undefined) return [];
  const items = Array.isArray(urls) ? urls : [urls];
  const out = [];
  for (const item of items) {
    const url = absoluteUrl(item);
    if (url && !out.includes(url)) out.push(url);
  }
  return limit === null ? out : out.slice(0, limit);
}

function buildInput(
  searchUrls = null,
  startUrls = null,
  query = "",
  country = "",
  postedLastDays = 0,
  includeDescription = true,
  maxResults = DEFAULT_MAX_RESULTS,
) {
  let searches = cleanUrls(searchUrls, MAX_SEARCH_URLS);
  const starts = cleanUrls(startUrls);
  if (!searches.length && !starts.length) searches = [DEFAULT_SEARCH_URL];
  const payload = {};
  if (searches.length) payload.searchUrls = searches;
  if (starts.length) payload.startUrls = starts;
  const keywords = cleanText(query);
  if (keywords) payload.query = keywords;
  const place = cleanText(country);
  if (place) payload.country = place;
  const days = Math.max(0, Math.min(MAX_POSTED_LAST_DAYS, parseIntStrict(postedLastDays, 0)));
  if (days > 0) payload.postedLastDays = days;
  if (includeDescription === false) payload.includeDescription = false;
  const maxInt = parseIntStrict(maxResults, DEFAULT_MAX_RESULTS);
  payload.maxResults = Math.max(1, Math.min(MAX_RESULTS_LIMIT, maxInt));
  return payload;
}

function estimateCap(actorInput, memoryMb = DEFAULT_MEMORY_MB) {
  const rows = Math.max(1, parseIntStrict(actorInput.maxResults, 0));
  const startEvents = Math.max(1, Math.ceil(Number(memoryMb) / 1024));
  return Number((startEvents * START_EVENT_USD + rows * RESULT_EVENT_USD).toFixed(6));
}

function buildRunUrl(maxChargeUsd = null, timeoutSecs = null, memoryMb = null, apiBase = API_BASE) {
  const params = new URLSearchParams();
  if (maxChargeUsd !== null) params.set("maxTotalChargeUsd", Number(maxChargeUsd).toFixed(5));
  if (timeoutSecs !== null) params.set("timeout", String(Number.parseInt(timeoutSecs, 10)));
  if (memoryMb !== null) params.set("memory", String(Number.parseInt(memoryMb, 10)));
  const query = params.toString();
  return `${apiBase}/acts/${ACTOR_ID}/run-sync-get-dataset-items${query ? `?${query}` : ""}`;
}

function parseHttpUrl(value) {
  if (typeof value !== "string" || !value.trim()) return null;
  let parsed;
  try {
    parsed = new URL(value.trim());
  } catch {
    return null;
  }
  if (!["http:", "https:"].includes(parsed.protocol) || !parsed.hostname) return null;
  return parsed;
}

function hostOf(value) {
  const parsed = parseHttpUrl(value);
  return parsed ? parsed.hostname.toLowerCase() : null;
}

function pathSegments(value) {
  const parsed = parseHttpUrl(value);
  if (!parsed) return [];
  return parsed.pathname.split("/").filter(Boolean);
}

function jobUrlSlug(value) {
  const segments = pathSegments(value);
  return segments.length ? segments[segments.length - 1] : null;
}

function jobUrlId(value) {
  for (const segment of pathSegments(value)) {
    if (/^[0-9]+$/.test(segment)) return segment;
  }
  return null;
}

function isoDate(value) {
  if (typeof value !== "string") return null;
  const match = ISO_DATE_RE.exec(value.trim());
  if (!match) return null;
  const year = Number.parseInt(match[1], 10);
  const month = Number.parseInt(match[2], 10);
  const day = Number.parseInt(match[3], 10);
  const stamp = Date.UTC(year, month - 1, day);
  const check = new Date(stamp);
  if (check.getUTCFullYear() !== year || check.getUTCMonth() !== month - 1 || check.getUTCDate() !== day) {
    return null;
  }
  return match[0];
}

function dateStamp(value) {
  const iso = isoDate(value);
  if (!iso) return null;
  const [year, month, day] = iso.split("-").map((part) => Number.parseInt(part, 10));
  return Date.UTC(year, month - 1, day);
}

function postedAgeDays(postedAt, scrapedAt) {
  const posted = dateStamp(postedAt);
  const scraped = dateStamp(scrapedAt);
  if (posted === null || scraped === null) return null;
  return Math.max(0, Math.round((scraped - posted) / 86400000));
}

function rowFields(row) {
  const jobHost = hostOf(row.job_url);
  const applyHost = hostOf(row.apply_url);
  const jobId = cleanText(row.job_id);
  const requisition = cleanText(row.requisition_id);
  const description = typeof row.description === "string" ? row.description : "";
  const postedDate = isoDate(row.posted_at);
  const validDate = isoDate(row.valid_through);
  const scrapedDate = isoDate(row.scraped_at);
  return {
    job_url_host: jobHost,
    apply_host: applyHost,
    job_url_slug: jobUrlSlug(row.job_url),
    job_url_id: jobUrlId(row.job_url),
    application_is_external: Boolean(jobHost && applyHost && jobHost !== applyHost),
    requisition_matches_job_id: Boolean(requisition && jobId && requisition === jobId),
    has_requisition_id: Boolean(requisition),
    has_description: Boolean(description.trim()),
    description_chars: description.trim().length,
    description_words: description.split(/\s+/).filter(Boolean).length,
    has_posted_at: Boolean(cleanText(row.posted_at)),
    posted_date: postedDate,
    posted_age_days: postedAgeDays(row.posted_at, row.scraped_at),
    has_valid_through: Boolean(cleanText(row.valid_through)),
    valid_through_date: validDate,
    is_expired: Boolean(validDate && scrapedDate && validDate < scrapedDate),
  };
}

function runStats(rows) {
  const jobIds = new Set(rows.map((row) => cleanText(row.job_id)).filter(Boolean));
  const companies = new Set(rows.map((row) => cleanText(row.company).toLowerCase()).filter(Boolean));
  const locations = new Set(rows.map((row) => cleanText(row.location).toLowerCase()).filter(Boolean));
  const hosts = new Set(
    rows
      .map((row) => (cleanText(row.source_host) || cleanText(row.job_url_host)).toLowerCase())
      .filter(Boolean),
  );
  return {
    records_returned: rows.length,
    unique_job_ids: jobIds.size,
    unique_companies: companies.size,
    unique_locations: locations.size,
    unique_source_hosts: hosts.size,
    with_description_count: rows.filter((row) => row.has_description).length,
    with_requisition_id_count: rows.filter((row) => row.has_requisition_id).length,
    with_posted_at_count: rows.filter((row) => row.has_posted_at).length,
    expired_count: rows.filter((row) => row.is_expired).length,
    external_apply_count: rows.filter((row) => row.application_is_external).length,
  };
}

function isNoResultsMarker(row) {
  return row.status === "no_results" && !row.job_url && !row.title;
}

function normalizeRows(rows) {
  const normalized = [];
  for (const row of rows) {
    if (row === null || typeof row !== "object" || Array.isArray(row)) continue;
    if (isNoResultsMarker(row)) continue;
    normalized.push({ ...row, ...rowFields(row) });
  }
  const stats = runStats(normalized);
  return normalized.map((row) => ({ ...row, ...stats }));
}

function csvCell(value) {
  if (value === null || value === undefined) return "";
  if (typeof value === "boolean") return value ? "true" : "false";
  if (Array.isArray(value)) {
    return value
      .filter((item) => item !== null && item !== undefined)
      .map(csvCell)
      .join("; ");
  }
  if (typeof value === "object") return JSON.stringify(value);
  return String(value);
}

function csvValue(text) {
  if (/[",\r\n]/.test(text)) return `"${text.replaceAll('"', '""')}"`;
  return text;
}

function writeCsv(rows, path) {
  const lines = [CSV_COLUMNS.join(",")];
  for (const row of rows) {
    lines.push(CSV_COLUMNS.map((column) => csvValue(csvCell(row[column]))).join(","));
  }
  writeFileSync(path, `${lines.join("\n")}\n`, "utf8");
}

function summarize(rows) {
  if (!rows.length) return "0 SuccessFactors jobs returned";
  const stats = runStats(rows);
  return (
    `${stats.records_returned} SuccessFactors job(s), ` +
    `${stats.unique_companies} unique company(s), ` +
    `${stats.with_description_count} with a description`
  );
}

function splitUrlArgs(values) {
  const out = [];
  for (const value of values || []) {
    for (const part of String(value).split(",")) {
      const trimmed = part.trim();
      if (trimmed) out.push(trimmed);
    }
  }
  return out;
}

function parseArgs(argv) {
  const args = {
    searchUrl: [],
    startUrl: [],
    query: "",
    country: "",
    postedLastDays: 0,
    noDescription: false,
    maxResults: DEFAULT_MAX_RESULTS,
    maxCharge: null,
    timeout: null,
    memory: DEFAULT_MEMORY_MB,
    token: null,
    output: null,
    csv: null,
    dryRun: false,
  };
  for (let i = 0; i < argv.length; i += 1) {
    const arg = argv[i];
    const next = () => {
      if (i + 1 >= argv.length) throw new Error(`Input error: ${arg} needs a value`);
      i += 1;
      return argv[i];
    };
    if (arg === "--search-url") args.searchUrl.push(next());
    else if (arg === "--start-url") args.startUrl.push(next());
    else if (arg === "--query") args.query = next();
    else if (arg === "--country") args.country = next();
    else if (arg === "--posted-last-days") args.postedLastDays = Number(next());
    else if (arg === "--no-description") args.noDescription = true;
    else if (arg === "--max-results") args.maxResults = next();
    else if (arg === "--max-charge") args.maxCharge = Number(next());
    else if (arg === "--timeout") args.timeout = Number(next());
    else if (arg === "--memory") args.memory = Number(next());
    else if (arg === "--token") args.token = next();
    else if (arg === "--output") args.output = next();
    else if (arg === "--csv") args.csv = next();
    else if (arg === "--dry-run") args.dryRun = true;
    else if (arg === "--help" || arg === "-h") {
      console.log(
        "Usage: node node/successfactors_jobs_cli.mjs [--search-url URL] [--start-url URL] " +
          '[--query data] [--country Germany] [--posted-last-days 0] [--no-description] [--max-results 3] ' +
          "[--max-charge 0.00455] [--timeout 300] [--memory 512] [--token ...] [--output jobs.json] " +
          "[--csv jobs.csv] [--dry-run]",
      );
      process.exit(0);
    } else throw new Error(`Input error: unknown option ${arg}`);
  }
  if (args.dryRun) return args;
  if (args.maxCharge !== null && (!Number.isFinite(args.maxCharge) || args.maxCharge <= 0)) {
    throw new Error("Input error: --max-charge must be a number greater than 0");
  }
  if (args.timeout !== null && (!Number.isInteger(args.timeout) || args.timeout <= 0)) {
    throw new Error("Input error: --timeout must be a positive integer");
  }
  if (!Number.isFinite(args.postedLastDays)) {
    throw new Error("Input error: --posted-last-days must be an integer");
  }
  return args;
}

async function fetchRows(payload, token, cap, timeout, memory) {
  const url = buildRunUrl(cap, timeout, memory);
  let response;
  try {
    response = await fetch(url, {
      method: "POST",
      headers: {
        Authorization: `Bearer ${token}`,
        "Content-Type": "application/json",
        "User-Agent": "starter-successfactors-jobs-scraper/1.0",
        "X-IE-Probe": "1",
      },
      body: JSON.stringify(payload),
    });
  } catch (error) {
    throw new Error(`Could not reach the Apify API: ${error.message}`);
  }
  const text = await response.text();
  if (!response.ok) {
    throw new Error(`Apify API returned HTTP ${response.status}: ${text.slice(0, 500)}`);
  }
  let parsed;
  try {
    parsed = JSON.parse(text);
  } catch {
    throw new Error(`Unexpected response from the Apify API: ${text.slice(0, 500)}`);
  }
  if (!Array.isArray(parsed)) {
    throw new Error(`Unexpected response from the Apify API: ${text.slice(0, 500)}`);
  }
  return parsed;
}

async function main() {
  let args;
  try {
    args = parseArgs(process.argv.slice(2));
  } catch (error) {
    console.error(error.message);
    return 2;
  }
  if (args.memory < MIN_MEMORY_MB || args.memory > MAX_MEMORY_MB || !Number.isFinite(args.memory)) {
    console.error(`Input error: --memory must be between ${MIN_MEMORY_MB} and ${MAX_MEMORY_MB}`);
    return 2;
  }
  const payload = buildInput(
    splitUrlArgs(args.searchUrl),
    splitUrlArgs(args.startUrl),
    args.query,
    args.country,
    args.postedLastDays,
    !args.noDescription,
    args.maxResults,
  );
  const computedCap = estimateCap(payload, args.memory);
  const cap = args.maxCharge !== null ? args.maxCharge : computedCap;
  if (!Number.isFinite(cap) || cap <= 0) {
    console.error("Input error: --max-charge must be greater than 0");
    return 2;
  }
  const url = buildRunUrl(cap, args.timeout, args.memory);
  if (args.dryRun) {
    console.log(
      JSON.stringify(
        {
          url,
          input: payload,
          max_total_charge_usd: cap,
          estimated_max_charge_usd: computedCap,
          estimated_max_rows: payload.maxResults,
        },
        null,
        2,
      ),
    );
    return 0;
  }
  const token = args.token || process.env.APIFY_TOKEN || "";
  if (!token) {
    console.error(`Missing APIFY_TOKEN. Get a free token at ${TOKEN_URL} and export APIFY_TOKEN.`);
    return 2;
  }
  let rows;
  try {
    rows = await fetchRows(payload, token, cap, args.timeout, args.memory);
  } catch (error) {
    console.error(error.message);
    return 1;
  }
  const normalized = normalizeRows(rows);
  if (args.output) writeFileSync(args.output, `${JSON.stringify(normalized, null, 2)}\n`, "utf8");
  if (args.csv) writeCsv(normalized, args.csv);
  if (args.output || args.csv) {
    console.error(summarize(normalized));
    if (args.output) console.error(`JSON: ${args.output}`);
    if (args.csv) console.error(`CSV: ${args.csv}`);
  } else {
    console.log(JSON.stringify(normalized, null, 2));
  }
  return 0;
}

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
  process.exitCode = await main();
}
export {
  ACTOR_ID,
  ACTOR_FIELDS,
  CSV_COLUMNS,
  DERIVED_FIELDS,
  PRODUCT_URL,
  buildInput,
  buildRunUrl,
  cleanText,
  cleanUrls,
  estimateCap,
  hostOf,
  isoDate,
  jobUrlId,
  jobUrlSlug,
  normalizeRows,
  postedAgeDays,
  runStats,
  summarize,
};
