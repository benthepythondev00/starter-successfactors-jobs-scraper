import csv
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "python"))

import successfactors_jobs_cli as cli  # noqa: E402

RAW_ROWS = [
    {
        "job_id": "REF5021Y",
        "title": "Data and Applied Scientist",
        "company": "SAP Careers",
        "location": "Bangalore, Karnataka, India",
        "employment_type": "FULL_TIME",
        "requisition_id": "REF5021Y",
        "posted_at": "2026-12-14",
        "description": "Job Description You'll design models and guide decisions.",
        "job_url": "https://jobs.sap.com/en/jobs/744000166961030/data-and-applied-scientist/",
        "source": "successfactors",
        "scraped_at": "2026-12-17T12:26:30.947404+00:00",
        "apply_url": "https://jobs.smartrecruiters.com/SAPITBusinessSysteme/744000166961030-data-and-applied-scientist?oga=true",
        "valid_through": None,
        "source_host": "jobs.sap.com",
        "dedupe_key": "REF5021Y",
    },
    {
        "job_id": "REF4988I",
        "title": "Senior Data and Applied Scientist",
        "company": "SAP Careers",
        "location": "Bengaluru, India",
        "employment_type": "FULL_TIME",
        "requisition_id": "REF4988I",
        "posted_at": "2026-12-15",
        "description": "Job Description Build enterprise AI agents.",
        "job_url": "https://jobs.sap.com/en/jobs/744000167224019/senior-data-and-applied-scientist/",
        "source": "successfactors",
        "scraped_at": "2026-12-17T12:26:30.951501+00:00",
        "apply_url": "https://jobs.smartrecruiters.com/SAPITBusinessSysteme/744000167224019-senior-data-and-applied-scientist?oga=true",
        "valid_through": None,
        "source_host": "jobs.sap.com",
        "dedupe_key": "REF4988I",
    },
    {
        "job_id": "REF8399G",
        "title": "Journey Data Analyst",
        "company": "SAP Careers",
        "location": "Houston, TX, United States",
        "employment_type": "FULL_TIME",
        "requisition_id": "REF8399G",
        "posted_at": "2026-12-14",
        "description": "Job Description Analyze marketing journeys.",
        "job_url": "https://jobs.sap.com/en/jobs/744000167037811/journey-data-analyst/",
        "source": "successfactors",
        "scraped_at": "2026-12-17T12:26:31.048852+00:00",
        "apply_url": "https://jobs.smartrecruiters.com/SAPITBusinessSysteme/744000167037811-journey-data-analyst?oga=true",
        "valid_through": None,
        "source_host": "jobs.sap.com",
        "dedupe_key": "REF8399G",
    },
]

EDGE_ROW = {
    "job_id": "999",
    "title": "Data Analyst",
    "company": "  ",
    "location": "",
    "employment_type": None,
    "requisition_id": "R-OTHER",
    "posted_at": "not a date",
    "description": None,
    "job_url": "https://careers.example.com/jobs/12345/data-analyst/",
    "source": "successfactors",
    "scraped_at": "2026-12-17T10:00:00Z",
    "apply_url": "https://careers.example.com/jobs/12345/data-analyst/apply",
    "valid_through": "2026-12-01",
    "source_host": None,
    "dedupe_key": "R-OTHER",
}

MARKER_ROW = {
    "status": "no_results",
    "message": "The run finished and found no results for this input.",
}


class SuccessFactorsStarterTests(unittest.TestCase):
    def test_build_input_defaults_and_clamping(self) -> None:
        self.assertEqual(
            cli.build_input(),
            {"searchUrls": ["https://jobs.sap.com/search/?q=data"], "maxResults": 3},
        )
        self.assertEqual(
            cli.build_input(
                ["https://careers.example.com/search/?q=data", "https://careers.example.com/search/?q=data", "careers.example.com/jobs/"],
                ["https://jobs.example.com/job/42/"],
                "  data   engineer ",
                " Germany ",
                7,
                False,
                5000,
            ),
            {
                "searchUrls": [
                    "https://careers.example.com/search/?q=data",
                    "https://careers.example.com/jobs/",
                ],
                "startUrls": ["https://jobs.example.com/job/42/"],
                "query": "data engineer",
                "country": "Germany",
                "postedLastDays": 7,
                "includeDescription": False,
                "maxResults": 1000,
            },
        )
        self.assertEqual(
            cli.build_input(None, ["https://jobs.example.com/job/42/"]),
            {"startUrls": ["https://jobs.example.com/job/42/"], "maxResults": 3},
        )
        self.assertEqual(
            cli.build_input(["  ", "ftp://example.com/x", "not a url"], [], " ", "", 0, True, 0),
            {"searchUrls": ["https://jobs.sap.com/search/?q=data"], "maxResults": 1},
        )
        self.assertEqual(cli.build_input(None, None, "", "", 9999, True, "bad")["postedLastDays"], 3650)
        self.assertNotIn("postedLastDays", cli.build_input(None, None, "", "", -5))
        self.assertEqual(cli.build_input(None, None, "", "", 0, True, "-4")["maxResults"], 1)

    def test_estimate_cap_and_run_url(self) -> None:
        default = cli.build_input()
        self.assertAlmostEqual(cli.estimate_cap(default), 0.00455, places=6)
        one = cli.build_input(None, None, "", "", 0, True, 1)
        self.assertAlmostEqual(cli.estimate_cap(one), 0.00155, places=6)
        ten = cli.build_input("https://jobs.sap.com/search/?q=data", None, "", "", 0, True, 10)
        self.assertAlmostEqual(cli.estimate_cap(ten), 0.01505, places=6)
        maximum = cli.build_input("https://jobs.sap.com/search/?q=data", None, "", "", 0, True, 1000)
        self.assertAlmostEqual(cli.estimate_cap(maximum), 1.50005, places=6)
        self.assertAlmostEqual(cli.estimate_cap(default, memory_mb=2048), 0.0046, places=6)
        self.assertAlmostEqual(cli.estimate_cap({"maxResults": 0}), 0.00155, places=6)
        url = cli.build_run_url(max_charge_usd=0.00455, memory_mb=512)
        self.assertIn(
            "/acts/benthepythondev~successfactors-jobs-scraper/run-sync-get-dataset-items?",
            url,
        )
        self.assertIn("maxTotalChargeUsd=0.00455", url)
        self.assertIn("memory=512", url)

    def test_url_and_date_helpers(self) -> None:
        self.assertEqual(
            cli.host_of("https://jobs.sap.com/en/jobs/744000166961030/data-and-applied-scientist/"),
            "jobs.sap.com",
        )
        self.assertEqual(
            cli.job_url_slug("https://jobs.sap.com/en/jobs/744000166961030/data-and-applied-scientist/"),
            "data-and-applied-scientist",
        )
        self.assertEqual(
            cli.job_url_id("https://jobs.sap.com/en/jobs/744000166961030/data-and-applied-scientist/"),
            "744000166961030",
        )
        self.assertEqual(
            cli.job_url_id("https://careers.example.com/jobs/12345/data-analyst/"),
            "12345",
        )
        for bad in (None, "", "not a url", "ftp://example.com/jobs/1/"):
            self.assertIsNone(cli.host_of(bad), bad)
            self.assertIsNone(cli.job_url_slug(bad), bad)
            self.assertIsNone(cli.job_url_id(bad), bad)
        self.assertEqual(cli.iso_date("2026-12-14"), "2026-12-14")
        self.assertEqual(cli.iso_date("2026-12-14T10:20:30+00:00"), "2026-12-14")
        for bad in (None, "", "not a date", "2026-02-30", "14/12/2026"):
            self.assertIsNone(cli.iso_date(bad), bad)
        self.assertEqual(cli.posted_age_days("2026-12-14", "2026-12-17T12:26:30+00:00"), 3)
        self.assertEqual(cli.posted_age_days("2026-12-17", "2026-12-17T00:00:00Z"), 0)
        self.assertEqual(cli.posted_age_days("2026-12-20", "2026-12-17T00:00:00Z"), 0)
        self.assertIsNone(cli.posted_age_days("not a date", "2026-12-17T00:00:00Z"))

    def test_normalize_rows_adds_derived_fields_and_run_stats(self) -> None:
        rows = cli.normalize_rows(RAW_ROWS)
        self.assertEqual(len(rows), 3)
        first = rows[0]
        self.assertEqual(first["job_id"], "REF5021Y")
        self.assertEqual(first["job_url_host"], "jobs.sap.com")
        self.assertEqual(first["apply_host"], "jobs.smartrecruiters.com")
        self.assertEqual(first["job_url_slug"], "data-and-applied-scientist")
        self.assertEqual(first["job_url_id"], "744000166961030")
        self.assertTrue(first["application_is_external"])
        self.assertTrue(first["requisition_matches_job_id"])
        self.assertTrue(first["has_requisition_id"])
        self.assertTrue(first["has_description"])
        self.assertEqual(first["description_chars"], len(RAW_ROWS[0]["description"]))
        self.assertEqual(first["description_words"], len(RAW_ROWS[0]["description"].split()))
        self.assertTrue(first["has_posted_at"])
        self.assertEqual(first["posted_date"], "2026-12-14")
        self.assertEqual(first["posted_age_days"], 3)
        self.assertFalse(first["has_valid_through"])
        self.assertIsNone(first["valid_through_date"])
        self.assertFalse(first["is_expired"])
        self.assertEqual(first["records_returned"], 3)
        self.assertEqual(first["unique_job_ids"], 3)
        self.assertEqual(first["unique_companies"], 1)
        self.assertEqual(first["unique_locations"], 3)
        self.assertEqual(first["unique_source_hosts"], 1)
        self.assertEqual(first["with_description_count"], 3)
        self.assertEqual(first["with_requisition_id_count"], 3)
        self.assertEqual(first["with_posted_at_count"], 3)
        self.assertEqual(first["expired_count"], 0)
        self.assertEqual(first["external_apply_count"], 3)
        self.assertEqual(rows[1]["posted_age_days"], 2)

        edge = cli.normalize_rows([EDGE_ROW, MARKER_ROW])
        self.assertEqual(len(edge), 1)
        row = edge[0]
        self.assertEqual(row["job_url_host"], "careers.example.com")
        self.assertEqual(row["job_url_slug"], "data-analyst")
        self.assertEqual(row["job_url_id"], "12345")
        self.assertFalse(row["application_is_external"])
        self.assertFalse(row["requisition_matches_job_id"])
        self.assertTrue(row["has_requisition_id"])
        self.assertFalse(row["has_description"])
        self.assertEqual(row["description_chars"], 0)
        self.assertEqual(row["description_words"], 0)
        self.assertTrue(row["has_posted_at"])
        self.assertIsNone(row["posted_date"])
        self.assertIsNone(row["posted_age_days"])
        self.assertTrue(row["has_valid_through"])
        self.assertEqual(row["valid_through_date"], "2026-12-01")
        self.assertTrue(row["is_expired"])
        self.assertEqual(row["records_returned"], 1)
        self.assertEqual(row["unique_job_ids"], 1)
        self.assertEqual(row["unique_companies"], 0)
        self.assertEqual(row["unique_locations"], 0)
        self.assertEqual(row["unique_source_hosts"], 1)
        self.assertEqual(row["with_description_count"], 0)
        self.assertEqual(row["with_requisition_id_count"], 1)
        self.assertEqual(row["with_posted_at_count"], 1)
        self.assertEqual(row["expired_count"], 1)
        self.assertEqual(row["external_apply_count"], 0)

        self.assertEqual(cli.normalize_rows([]), [])
        self.assertEqual(cli.normalize_rows([MARKER_ROW]), [])
        self.assertEqual(cli.normalize_rows([MARKER_ROW, RAW_ROWS[0]])[0]["records_returned"], 1)
        self.assertEqual(cli.normalize_rows([{"not": "a job"}])[0]["records_returned"], 1)
        self.assertIsNone(cli.normalize_row(MARKER_ROW))
        self.assertIsNone(cli.normalize_row({"not": "a job"})["job_url_slug"])

    def test_csv_output(self) -> None:
        rows = cli.normalize_rows(RAW_ROWS)
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "jobs.csv"
            cli.write_csv(rows, str(path))
            with path.open(encoding="utf-8", newline="") as handle:
                parsed = list(csv.DictReader(handle))
        self.assertEqual(len(parsed), 3)
        self.assertEqual(
            list(parsed[0].keys()),
            cli.ACTOR_FIELDS + cli.DERIVED_FIELDS,
        )
        self.assertEqual(parsed[0]["job_id"], "REF5021Y")
        self.assertEqual(parsed[0]["job_url_slug"], "data-and-applied-scientist")
        self.assertEqual(parsed[0]["application_is_external"], "true")
        self.assertEqual(parsed[0]["requisition_matches_job_id"], "true")
        self.assertEqual(parsed[0]["valid_through"], "")
        self.assertEqual(parsed[0]["records_returned"], "3")
        self.assertEqual(parsed[0]["posted_age_days"], "3")

    def test_summarize(self) -> None:
        self.assertEqual(cli.summarize([]), "0 SuccessFactors jobs returned")
        rows = cli.normalize_rows(RAW_ROWS)
        self.assertEqual(
            cli.summarize(rows),
            "3 SuccessFactors job(s), 1 unique company(s), 3 with a description",
        )

    def test_cli_dry_run_matches_python_and_node(self) -> None:
        args = [
            "--search-url",
            "https://jobs.sap.com/search/?q=data",
            "--search-url",
            "https://careers.example.com/search/?q=engineer",
            "--query",
            "data engineer",
            "--country",
            "Germany",
            "--posted-last-days",
            "7",
            "--no-description",
            "--max-results",
            "20",
            "--max-charge",
            "0.05",
            "--timeout",
            "120",
            "--dry-run",
        ]
        py = subprocess.run(
            [sys.executable, "python/successfactors_jobs_cli.py", *args],
            cwd=ROOT,
            text=True,
            capture_output=True,
            check=True,
        )
        node = subprocess.run(
            ["node", "node/successfactors_jobs_cli.mjs", *args],
            cwd=ROOT,
            text=True,
            capture_output=True,
            check=True,
        )
        py_payload = json.loads(py.stdout)
        node_payload = json.loads(node.stdout)
        self.assertEqual(py_payload, node_payload)
        self.assertEqual(
            py_payload["input"],
            {
                "searchUrls": [
                    "https://jobs.sap.com/search/?q=data",
                    "https://careers.example.com/search/?q=engineer",
                ],
                "query": "data engineer",
                "country": "Germany",
                "postedLastDays": 7,
                "includeDescription": False,
                "maxResults": 20,
            },
        )
        self.assertAlmostEqual(py_payload["max_total_charge_usd"], 0.05, places=6)
        self.assertAlmostEqual(py_payload["estimated_max_charge_usd"], 0.03005, places=6)
        self.assertEqual(py_payload["estimated_max_rows"], 20)
        self.assertIn("memory=512", py_payload["url"])
        self.assertIn("maxTotalChargeUsd=0.05000", py_payload["url"])

    def test_cli_default_dry_run_cap_and_invalid_input(self) -> None:
        for cmd in (
            [sys.executable, "python/successfactors_jobs_cli.py", "--dry-run"],
            ["node", "node/successfactors_jobs_cli.mjs", "--dry-run"],
        ):
            result = subprocess.run(cmd, cwd=ROOT, text=True, capture_output=True, check=True)
            payload = json.loads(result.stdout)
            self.assertEqual(
                payload["input"],
                {"searchUrls": ["https://jobs.sap.com/search/?q=data"], "maxResults": 3},
            )
            self.assertAlmostEqual(payload["max_total_charge_usd"], 0.00455, places=6)
            self.assertEqual(payload["estimated_max_rows"], 3)
        for cmd in (
            [sys.executable, "python/successfactors_jobs_cli.py", "--memory", "256", "--dry-run"],
            ["node", "node/successfactors_jobs_cli.mjs", "--memory", "256", "--dry-run"],
        ):
            result = subprocess.run(cmd, cwd=ROOT, text=True, capture_output=True)
            self.assertEqual(result.returncode, 2)
            self.assertIn("Input error", result.stderr)
        for cmd in (
            [sys.executable, "python/successfactors_jobs_cli.py", "--max-charge", "0", "--dry-run"],
            ["node", "node/successfactors_jobs_cli.mjs", "--max-charge", "0", "--dry-run"],
        ):
            result = subprocess.run(cmd, cwd=ROOT, text=True, capture_output=True)
            self.assertEqual(result.returncode, 2)
        args = ["--start-url", "https://jobs.sap.com/en/jobs/744000166961030/data-and-applied-scientist/", "--dry-run"]
        py_payload = json.loads(
            subprocess.run(
                [sys.executable, "python/successfactors_jobs_cli.py", *args],
                cwd=ROOT,
                text=True,
                capture_output=True,
                check=True,
            ).stdout
        )
        node_payload = json.loads(
            subprocess.run(
                ["node", "node/successfactors_jobs_cli.mjs", *args],
                cwd=ROOT,
                text=True,
                capture_output=True,
                check=True,
            ).stdout
        )
        self.assertEqual(py_payload, node_payload)
        self.assertEqual(
            py_payload["input"],
            {
                "startUrls": ["https://jobs.sap.com/en/jobs/744000166961030/data-and-applied-scientist/"],
                "maxResults": 3,
            },
        )

    def test_node_helpers_match_python(self) -> None:
        script = (
            "import { buildInput, estimateCap, hostOf, isoDate, jobUrlSlug, jobUrlId, postedAgeDays, normalizeRows, summarize } from './node/successfactors_jobs_cli.mjs';"
            "console.log(JSON.stringify({"
            "input: buildInput(['https://jobs.sap.com/search/?q=data','careers.example.com/search/?q=x'],['https://jobs.example.com/job/42/'],' data ',' Germany ',7,false,20),"
            "cap: estimateCap(buildInput(['https://jobs.sap.com/search/?q=data'],null,'','',0,true,3),512),"
            "host: hostOf('https://jobs.sap.com/en/jobs/744000166961030/data-and-applied-scientist/'),"
            "badHost: hostOf('not a url'),"
            "slug: jobUrlSlug('https://jobs.sap.com/en/jobs/744000166961030/data-and-applied-scientist/'),"
            "id: jobUrlId('https://jobs.sap.com/en/jobs/744000166961030/data-and-applied-scientist/'),"
            "date: isoDate('2026-12-14T10:20:30Z'),"
            "badDate: isoDate('2026-02-30'),"
            "age: postedAgeDays('2026-12-14','2026-12-17T12:26:30Z'),"
            "rows: normalizeRows([{job_id:'1',title:'A',company:'C',location:'L',requisition_id:'1',posted_at:'2026-12-14',scraped_at:'2026-12-17T00:00:00Z',description:'Hello world',job_url:'https://jobs.sap.com/job/123/a/',apply_url:'https://jobs.smartrecruiters.com/x/123',source_host:'jobs.sap.com',valid_through:null}]),"
            "summary: summarize([])"
            "}));"
        )
        result = subprocess.run(
            ["node", "--input-type=module", "-e", script],
            cwd=ROOT,
            text=True,
            capture_output=True,
            check=True,
        )
        node = json.loads(result.stdout)
        self.assertEqual(
            node["input"],
            {
                "searchUrls": [
                    "https://jobs.sap.com/search/?q=data",
                    "https://careers.example.com/search/?q=x",
                ],
                "startUrls": ["https://jobs.example.com/job/42/"],
                "query": "data",
                "country": "Germany",
                "postedLastDays": 7,
                "includeDescription": False,
                "maxResults": 20,
            },
        )
        self.assertAlmostEqual(node["cap"], 0.00455, places=6)
        self.assertEqual(node["host"], "jobs.sap.com")
        self.assertIsNone(node["badHost"])
        self.assertEqual(node["slug"], "data-and-applied-scientist")
        self.assertEqual(node["id"], "744000166961030")
        self.assertEqual(node["date"], "2026-12-14")
        self.assertIsNone(node["badDate"])
        self.assertEqual(node["age"], 3)
        row = node["rows"][0]
        self.assertEqual(row["job_url_host"], "jobs.sap.com")
        self.assertEqual(row["apply_host"], "jobs.smartrecruiters.com")
        self.assertTrue(row["application_is_external"])
        self.assertTrue(row["requisition_matches_job_id"])
        self.assertEqual(row["description_words"], 2)
        self.assertEqual(row["posted_date"], "2026-12-14")
        self.assertEqual(row["posted_age_days"], 3)
        self.assertFalse(row["is_expired"])
        self.assertEqual(node["summary"], "0 SuccessFactors jobs returned")

    def test_sample_output_and_snapshot_contract(self) -> None:
        sample = json.loads((ROOT / "examples/sample-output.json").read_text(encoding="utf-8"))
        self.assertEqual(len(sample), 3)
        raw = [{key: row[key] for key in cli.ACTOR_FIELDS} for row in sample]
        self.assertEqual(sample, cli.normalize_rows(raw))
        self.assertEqual([row["job_id"] for row in sample], ["REF5021Y", "REF4988I", "REF8399G"])
        self.assertTrue(all(row["application_is_external"] for row in sample))
        self.assertTrue(all(row["records_returned"] == 3 for row in sample))
        sample_input = json.loads((ROOT / "examples/sample-input.json").read_text(encoding="utf-8"))
        self.assertEqual(
            sample_input,
            {
                "searchUrls": ["https://jobs.sap.com/search/?q=data"],
                "query": "data",
                "maxResults": 3,
            },
        )
        snapshot = json.loads((ROOT / "schema/actor-snapshot.json").read_text(encoding="utf-8"))
        self.assertEqual(snapshot["actor"]["id"], "dmfHcN8soryRPu6XA")
        self.assertEqual(snapshot["actor"]["fullName"], "benthepythondev/successfactors-jobs-scraper")
        self.assertEqual(snapshot["actor"]["title"], "SuccessFactors Jobs Scraper - Public Career Data")
        self.assertAlmostEqual(snapshot["pricing"]["apify-default-dataset-item"]["FREE"], 0.0015, places=7)
        self.assertAlmostEqual(snapshot["pricing"]["apify-default-dataset-item"]["GOLD"], 0.0012, places=7)
        self.assertAlmostEqual(snapshot["pricing"]["apify-default-dataset-item"]["DIAMOND"], 0.00105, places=7)
        self.assertAlmostEqual(snapshot["pricing"]["apify-actor-start"]["FREE"], 0.00005, places=7)
        self.assertEqual(snapshot["sampleRun"]["runId"], "mDD5kpYfMJV0eb9f7")
        self.assertEqual(snapshot["sampleRun"]["datasetId"], "XQHZNmrjO5HMzF3Lm")
        self.assertEqual(snapshot["sampleRun"]["rows"], 3)
        self.assertEqual(snapshot["sampleRun"]["buildNumber"], "1.0.16")
        self.assertEqual(snapshot["defaultRunOptions"]["memoryMbytes"], 512)
        self.assertEqual(snapshot["defaultRunOptions"]["timeoutSecs"], 300)
        self.assertEqual(snapshot["verifiedAt"], "2026-12-17")

    def test_schema_copies_are_valid(self) -> None:
        input_schema = json.loads((ROOT / "schema/input-schema.json").read_text(encoding="utf-8"))
        props = input_schema["properties"]
        self.assertEqual(props["searchUrls"]["default"], ["https://jobs.sap.com/search/?q=data"])
        self.assertEqual(props["searchUrls"]["prefill"], ["https://jobs.sap.com/search/?q=data"])
        self.assertEqual(props["searchUrls"]["maxItems"], 20)
        self.assertEqual(props["query"]["default"], "")
        self.assertEqual(props["query"]["prefill"], "")
        self.assertEqual(props["country"]["default"], "")
        self.assertEqual(props["postedLastDays"]["minimum"], 0)
        self.assertEqual(props["postedLastDays"]["maximum"], 3650)
        self.assertTrue(props["includeDescription"]["prefill"])
        self.assertEqual(props["maxResults"]["default"], 3)
        self.assertEqual(props["maxResults"]["prefill"], 3)
        self.assertEqual(props["maxResults"]["minimum"], 1)
        self.assertEqual(props["maxResults"]["maximum"], 1000)
        self.assertEqual(input_schema["required"], [])
        dataset_schema = json.loads((ROOT / "schema/dataset-schema.json").read_text(encoding="utf-8"))
        fields = dataset_schema["views"]["overview"]["transformation"]["fields"]
        self.assertEqual(set(fields), set(cli.ACTOR_FIELDS))
        output_schema = json.loads((ROOT / "schema/output-schema.json").read_text(encoding="utf-8"))
        self.assertIn("results", output_schema["properties"])

    def test_readme_and_skill_contract(self) -> None:
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        for needle in (
            "https://apify.com/benthepythondev/successfactors-jobs-scraper",
            "python/successfactors_jobs_cli.py",
            "node/successfactors_jobs_cli.mjs",
            "maxTotalChargeUsd",
            "searchUrls",
            "startUrls",
            "postedLastDays",
            "includeDescription",
            "maxResults",
            "jobs.sap.com",
            "job_url_slug",
            "0.00455",
            "0.01505",
            "1.50005",
            "REF5021Y",
        ):
            self.assertIn(needle, readme)
        skill = (ROOT / "skills/successfactors-jobs-scraper-starter/SKILL.md").read_text(encoding="utf-8")
        self.assertTrue(skill.startswith("---\nname: successfactors-jobs-scraper-starter\n"))
        llms = (ROOT / "llms.txt").read_text(encoding="utf-8")
        self.assertIn("SuccessFactors Jobs Scraper", llms)
        self.assertIn("searchUrls", llms)
        self.assertIn("job_url_slug", llms)
        self.assertIn("jobs.sap.com", llms)


if __name__ == "__main__":
    unittest.main()
