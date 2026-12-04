"""Build or publish the current public framework snapshot."""
import argparse
from http.client import HTTPException
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import time
from urllib.error import HTTPError
from urllib.request import HTTPRedirectHandler, ProxyHandler, Request, build_opener

from publication_common import CURRENT_ORIGIN, CURRENT_REPOSITORY, Invalid, git, require
from publication_snapshot import build_snapshot, verify_snapshot

OWNER_ID = "37987463"
MAIN = "refs/heads/main"
WORKER = "hacf-framework-publication"
CSP = "default-src 'none'; base-uri 'none'; form-action 'none'; frame-ancestors 'none'; img-src 'self'; style-src 'self'"
CONFIG = Path(__file__).resolve().parents[1] / "publication" / "wrangler.json"


def dispatch_commit(env):
    require(env.get("GITHUB_REPOSITORY") == CURRENT_REPOSITORY and
            env.get("GITHUB_EVENT_NAME") == "workflow_dispatch" and
            env.get("GITHUB_REF") == MAIN and env.get("GITHUB_RUN_ATTEMPT") == "1" and
            env.get("GITHUB_ACTOR_ID") == OWNER_ID,
            "Publication requires a new owner dispatch on canonical main")
    commit = env.get("GITHUB_SHA", "")
    require(re.fullmatch(r"[a-f0-9]{40}", commit), "Expected a full dispatch commit")
    return commit


def check_current_main(commit):
    result = subprocess.run(
        ["git", "ls-remote", "--refs", "--exit-code", CURRENT_ORIGIN, MAIN],
        capture_output=True, timeout=15, check=True,
        env={k: v for k, v in os.environ.items() if k != "CLOUDFLARE_API_TOKEN"},
    )
    require(result.stdout.strip() == f"{commit}\t{MAIN}".encode(),
            "Canonical main changed; review it and start a fresh run")


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


def fetch(url, limit):
    request = Request(url, headers={"User-Agent": "HACF-Publication-Verifier/1.0",
                                    "Accept-Encoding": "identity", "Cache-Control": "no-cache"})
    try:
        with build_opener(ProxyHandler({}), NoRedirect()).open(request, timeout=5) as response:
            return response.status, response.headers, response.read(limit)
    except HTTPError as exc:
        with exc:
            return exc.code, exc.headers, b""


def verify_delivery(origin, expected, read=fetch):
    status, headers, _ = read(f"{origin}/", 1)
    require(status == 302 and headers.get("Location") in ("/index.html", f"{origin}/index.html"),
            "Expected the root to redirect to /index.html")
    for path in [*expected, "__publication_missing__.html", "_headers", "_redirects", "revision.json"]:
        if path not in expected:
            status, _, _ = read(f"{origin}/{path}", 1)
            require(status == 404, f"Expected HTTP 404 for {path}")
            continue
        data, mime = expected[path]
        status, headers, body = read(f"{origin}/{path}", len(data) + 1)
        require(status == 200 and body == data, f"Unexpected response bytes or status for {path}")
        require(headers.get("Content-Type", "").split(";", 1)[0].strip().lower() == mime,
                f"Wrong content type for {path}")
        cache = {item.strip().lower() for item in headers.get("Cache-Control", "").split(",")}
        require("no-cache" in cache or {"max-age=0", "must-revalidate"} <= cache,
                f"Wrong cache policy for {path}")
        require(headers.get("Content-Security-Policy") == CSP and
                headers.get("X-Content-Type-Options") == "nosniff" and
                headers.get("Referrer-Policy") == "no-referrer", f"Wrong security headers for {path}")


def deployment_version(output):
    try:
        records = [json.loads(line) for line in output.read_text(encoding="utf-8").splitlines()]
    except (OSError, ValueError):
        return "Unavailable"
    for record in reversed(records):
        if isinstance(record, dict) and record.get("type") == "deploy" and record.get("worker_name") == WORKER:
            version = record.get("version_id")
            if isinstance(version, str) and re.fullmatch(r"[a-f0-9]{8}(?:-[a-f0-9]{4}){3}-[a-f0-9]{12}", version):
                return version
    return "Unavailable"


def deploy_and_verify(commit, package, origin, expected, wrangler, summary):
    with tempfile.TemporaryDirectory(prefix="wp1-wrangler-") as directory:
        output = Path(directory) / "deploy.ndjson"
        wrangler_env = {**os.environ, "WRANGLER_OUTPUT_FILE_PATH": str(output), "WRANGLER_SEND_METRICS": "false"}
        try:
            check_current_main(commit)
        except (Invalid, OSError, subprocess.SubprocessError):
            with summary.open("a", encoding="utf-8") as stream:
                stream.write(f"- Source commit `{commit}`\n"
                             "- Deployment skipped because current main could not be confirmed.\n")
            raise
        try:
            result = subprocess.run(
                ["node", str(wrangler), "deploy", "--config", str(CONFIG), "--assets", str(package),
                 "--strict", "--message", f"Framework {commit}"],
                env=wrangler_env, stdin=subprocess.DEVNULL, timeout=120,
            )
            acknowledged = result.returncode == 0
        except (OSError, subprocess.TimeoutExpired):
            acknowledged = False

        verified = False
        for attempt in range(3):
            try:
                verify_delivery(origin, expected)
                verified = True
                outcome = "Verified the homepage redirect, all snapshot files, sitemap, headers and missing paths"
                break
            except (Invalid, OSError, HTTPException) as exc:
                detail = str(exc) if isinstance(exc, Invalid) else "Public HTTPS check failed"
                if attempt < 2:
                    time.sleep(5)
        else:
            outcome = f"Unverified after three read-only checks ({detail})"

        status = "Acknowledged" if acknowledged else "Uncertain. Owner inspection required before another dispatch."
        version = deployment_version(output)
        with summary.open("a", encoding="utf-8") as stream:
            stream.write(f"## Framework publication\n\n"
                         f"- Source commit `{commit}`\n"
                         f"- Cloudflare Worker version `{version}`\n"
                         f"- Deployment {status}\n"
                         f"- Delivery {outcome}\n")
        require(acknowledged and verified, "Publication needs owner inspection. See the run summary.")


def publish(package, wrangler, env):
    commit = dispatch_commit(env)
    require(git(".", "rev-parse", "HEAD").decode().strip() == commit,
            "The workflow checkout differs from the authorized commit")
    account = env.get("CLOUDFLARE_ACCOUNT_ID", "")
    subdomain = env.get("CLOUDFLARE_WORKERS_SUBDOMAIN", "")
    require(re.fullmatch(r"[a-f0-9]{32}", account) and account != "0" * 32 and
            re.fullmatch(r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?", subdomain) and
            env.get("CLOUDFLARE_API_TOKEN") and env.get("GITHUB_STEP_SUMMARY"),
            "Cloudflare publication environment is not configured")
    manifest = verify_snapshot(".", package, commit, commit)
    expected = {"revision.json": ((package / "revision.json").read_bytes(), "application/json")}
    expected.update({item["path"]: ((package / item["path"]).read_bytes(), item["media_type"])
                     for item in manifest["artifacts"]})
    expected["index.html"] = ((package / "index.html").read_bytes(), "text/html")
    sitemap = CONFIG.with_name("sitemap.xml").read_bytes()
    (package / "sitemap.xml").write_bytes(sitemap)
    expected["sitemap.xml"] = (sitemap, "application/xml")
    (package / "_headers").write_bytes(CONFIG.with_name("latest-headers").read_bytes())
    (package / "_redirects").write_bytes(CONFIG.with_name("latest-redirects").read_bytes())
    origin = f"https://{WORKER}.{subdomain}.workers.dev"
    deploy_and_verify(commit, package, origin, expected, wrangler, Path(env["GITHUB_STEP_SUMMARY"]))


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    build = commands.add_parser("build")
    build.add_argument("--commit", required=True)
    build.add_argument("--output", required=True, type=Path)
    deploy = commands.add_parser("publish")
    deploy.add_argument("--package", required=True, type=Path)
    deploy.add_argument("--wrangler", required=True, type=Path)
    args = parser.parse_args(argv)
    try:
        if args.command == "build":
            build_snapshot(".", args.commit, args.commit, args.output)
        else:
            publish(args.package.absolute(), args.wrangler.absolute(), os.environ)
    except (Invalid, OSError, subprocess.SubprocessError) as exc:
        print(str(exc) if isinstance(exc, Invalid) else "Publication command failed", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
