import json
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
from xml.etree import ElementTree

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from publication_common import current_artifact_specs

latest = runpy.run_path(str(ROOT / "scripts" / "latest-publication.py"))
Invalid = latest["Invalid"]
COMMIT = "a" * 40
VERSION = "12345678-1234-1234-1234-123456789abc"
ORIGIN = "https://framework.example.invalid"
EXPECTED = {"revision.json": (b"{}", "application/json"), "README.md": (b"# Framework", "text/markdown"),
            "index.html": (b"<h1>Framework</h1>", "text/html"),
            "assets/hacf.png": ((ROOT / "assets/hacf.png").read_bytes(), "image/png"),
            "assets/readme.css": ((ROOT / "assets/readme.css").read_bytes(), "text/css"),
            "sitemap.xml": ((ROOT / "publication/sitemap.xml").read_bytes(), "application/xml")}
HEADERS = {"Cache-Control": "public, max-age=0, must-revalidate",
           "Content-Security-Policy": latest["CSP"], "X-Content-Type-Options": "nosniff",
           "Referrer-Policy": "no-referrer"}


class LatestWorkflowTests(unittest.TestCase):
    def test_only_one_manual_workflow_and_one_restricted_publish_job(self):
        workflows = ROOT / ".github" / "workflows"
        manual = [file.name for file in workflows.glob("*.yml")
                  if "workflow_dispatch" in json.loads(file.read_text(encoding="utf-8-sig"))["on"]]
        self.assertEqual(manual, ["publish-latest.yml"])
        workflow = json.loads((workflows / manual[0]).read_text(encoding="utf-8"))
        self.assertEqual(workflow["name"], "Publish current framework")
        self.assertEqual(workflow["on"], {"workflow_dispatch": {}})
        self.assertEqual(workflow["permissions"], {"contents": "read"})
        self.assertFalse(workflow["concurrency"]["cancel-in-progress"])
        self.assertEqual(list(workflow["jobs"]), ["publish"])
        job = workflow["jobs"]["publish"]
        self.assertEqual(job["if"],
                         "${{ github.repository == '" + latest["CURRENT_REPOSITORY"] +
                         "' && github.ref == '" + latest["MAIN"] +
                         "' && github.actor_id == '" + latest["OWNER_ID"] +
                         "' && github.run_attempt == 1 }}")
        self.assertEqual(job["environment"], "framework-publication")
        self.assertEqual(job["steps"][0]["with"], {"ref": "${{ github.sha }}", "persist-credentials": False})
        self.assertNotIn("secrets.", json.dumps(job["steps"][:-1]))
        self.assertIn("scripts/latest-publication.py publish", job["steps"][-1]["run"])

    def test_dispatch_requires_canonical_first_owner_attempt(self):
        valid = {"GITHUB_REPOSITORY": latest["CURRENT_REPOSITORY"], "GITHUB_EVENT_NAME": "workflow_dispatch",
                 "GITHUB_REF": latest["MAIN"], "GITHUB_RUN_ATTEMPT": "1",
                 "GITHUB_ACTOR_ID": latest["OWNER_ID"], "GITHUB_SHA": COMMIT}
        self.assertEqual(latest["dispatch_commit"](valid), COMMIT)
        for key in valid:
            with self.subTest(key=key), self.assertRaises(Invalid):
                latest["dispatch_commit"]({**valid, key: "unexpected"})

    def test_fetch_identifies_the_verifier(self):
        with patch("urllib.request.OpenerDirector.open") as open_request:
            latest["fetch"](ORIGIN + "/", 1)
            request = open_request.call_args.args[0]
            self.assertEqual(request.get_header("User-agent"), "HACF-Publication-Verifier/1.0")

    def test_sitemap_lists_each_public_html_page_once(self):
        origin = "https://hacf-framework-publication.robert-1a0.workers.dev"
        paths = ["index.html", *(path for _, path, _, kind in current_artifact_specs() if kind == "html")]
        namespace = "{http://www.sitemaps.org/schemas/sitemap/0.9}"
        sitemap = ElementTree.fromstring(EXPECTED["sitemap.xml"][0])
        self.assertEqual(sitemap.tag, namespace + "urlset")
        urls = [entry.text for entry in sitemap.findall(f"{namespace}url/{namespace}loc")]
        self.assertCountEqual(urls, [f"{origin}/{path}" for path in paths])

    def test_delivery_checks_homepage_exact_bytes_headers_and_missing_paths(self):
        requests = []

        def reader(url, limit, changed=None):
            path = url.removeprefix(ORIGIN + "/")
            requests.append(path)
            if not path:
                status = 404 if changed == "root missing" else 302
                location = "https://other.example.invalid/index.html" if changed == "wrong redirect" else "/index.html"
                return status, {"Location": location}, b""
            if path not in EXPECTED:
                status = 200 if changed == "missing" else 404
                return status, {}, b""
            body, mime = EXPECTED[path]
            self.assertEqual(limit, len(body) + 1)
            headers = {**HEADERS, "Content-Type": mime + "; charset=utf-8"}
            if path == "README.md":
                if changed == "body":
                    body = b"old"
                if changed == "headers":
                    headers["X-Content-Type-Options"] = ""
            if path == "index.html" and changed == "wrong homepage":
                body = b"<h1>Old</h1>"
            if path == "sitemap.xml" and changed == "wrong sitemap type":
                headers["Content-Type"] = "text/plain"
            if path == "assets/hacf.png" and changed == "wrong image type":
                headers["Content-Type"] = "text/plain"
            return 200, headers, body

        latest["verify_delivery"](ORIGIN, EXPECTED, reader)
        self.assertEqual(requests, ["", "revision.json", "README.md", "index.html", "assets/hacf.png",
                                    "assets/readme.css", "sitemap.xml",
                                    "__publication_missing__.html", "_headers", "_redirects", "revision.json"])
        for changed in ("root missing", "wrong redirect", "wrong homepage", "body", "headers", "missing",
                        "wrong sitemap type", "wrong image type"):
            with self.subTest(changed=changed), self.assertRaises(Invalid):
                latest["verify_delivery"](ORIGIN, EXPECTED, lambda url, limit: reader(url, limit, changed))

    def test_stale_main_stops_before_wrangler(self):
        deploy = latest["deploy_and_verify"]
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            summary = root / "summary"
            with patch.object(subprocess, "run", return_value=subprocess.CompletedProcess(
                    [], 0, stdout=f"{'b' * 40}\trefs/heads/main\n".encode())) as run:
                with self.assertRaisesRegex(Invalid, "Canonical main changed"):
                    deploy(COMMIT, root, ORIGIN, EXPECTED, root / "wrangler.js", summary)
            self.assertEqual(run.call_count, 1)
            self.assertIn("Deployment skipped", summary.read_text(encoding="utf-8"))

    def test_deploy_once_and_use_only_read_only_checks_on_uncertain_result(self):
        deploy = latest["deploy_and_verify"]
        for acknowledged in (True, False):
            with self.subTest(acknowledged=acknowledged), tempfile.TemporaryDirectory() as directory:
                root = Path(directory)
                summary = root / "summary"

                def wrangler(args, **options):
                    self.assertEqual(args[:3], ["node", str(root / "wrangler.js"), "deploy"])
                    self.assertEqual(args[args.index("--assets") + 1], str(root))
                    if not acknowledged:
                        raise subprocess.TimeoutExpired(args, 120)
                    Path(options["env"]["WRANGLER_OUTPUT_FILE_PATH"]).write_text(json.dumps({
                        "type": "deploy", "worker_name": latest["WORKER"], "version_id": VERSION,
                    }), encoding="utf-8")
                    return subprocess.CompletedProcess(args, 0)

                with patch.dict(deploy.__globals__, {"check_current_main": lambda _: None}), \
                        patch.object(subprocess, "run", side_effect=wrangler) as run, \
                        patch.object(latest["time"], "sleep"), \
                        patch.dict(deploy.__globals__, {"verify_delivery": self.delivery_check(acknowledged)}):
                    if acknowledged:
                        deploy(COMMIT, root, ORIGIN, EXPECTED, root / "wrangler.js", summary)
                    else:
                        with self.assertRaisesRegex(Invalid, "owner inspection"):
                            deploy(COMMIT, root, ORIGIN, EXPECTED, root / "wrangler.js", summary)
                self.assertEqual(run.call_count, 1)
                text = summary.read_text(encoding="utf-8")
                self.assertIn(COMMIT, text)
                self.assertIn(VERSION if acknowledged else "Unverified after three read-only checks", text)

    @staticmethod
    def delivery_check(acknowledged):
        def verify(origin, expected):
            if not acknowledged:
                raise Invalid("The old manifest is still served")
        return verify
