#!/usr/bin/env python3
"""Write a CSV with the PyPI, Read the Docs and GitHub status of each member project.

Projects come from terraform/repositories.tfvars, newest first, the same as the
site's project list. Needs a GitHub token from GITHUB_TOKEN or `gh auth token`.

    uv run python scripts/project_status.py --output project_status.csv
"""

from __future__ import annotations

import argparse
import csv
import json
import os
import re
import subprocess
import sys
import time
import urllib.error
import urllib.request
import xmlrpc.client
from concurrent.futures import ThreadPoolExecutor

from build_site_projects import build_projects

PYPI_URL = "https://pypi.org"
RTD_URL = "https://readthedocs.org"
GITHUB_URL = "https://api.github.com"
ORG = "django-commons"
# Read the Docs account that projects add as a maintainer when they join.
RTD_ACCOUNT = "djangocommons"
# The "Check-ins" discussion category in django-commons/membership. Each
# project's check-in thread is titled with its repository name.
CHECKINS_CATEGORY_ID = "DIC_kwDOLklIpM4Cje8u"

HEADER = [
    "Project",
    "PyPI package",
    "PyPI maintainers",
    "PyPI owners",
    "RTD transferred",
    "Check-in discussion",
    "Max Django",
    "Max Python",
    "Private vulnerability reporting",
    "Date Added",
]

DJANGO_RE = re.compile(r"Framework :: Django :: (\d+)\.(\d+)")
PYTHON_RE = re.compile(r"Programming Language :: Python :: (\d+)\.(\d+)\b")
RTD_SLUG_RE = re.compile(r"([a-z0-9-]+)\.readthedocs\.(?:io|org)", re.I)
PACKAGE_NAME_RE = re.compile(r'^\s*name\s*=\s*["\']?([A-Za-z0-9_.-]+)', re.M)
PACKAGING_FILES = ("pyproject.toml", "setup.cfg", "setup.py")


class RateLimited(Exception):
    pass


def request(url: str, data: bytes | None = None, headers: dict | None = None) -> bytes | None:
    """Return the response body, or None for a 4xx other than 429.

    PyPI and Read the Docs rate limit hard, so 429s are retried.
    """
    headers = {"User-Agent": "django-commons-membership", **(headers or {})}
    for attempt in range(10):
        req = urllib.request.Request(url, data=data, headers=headers)
        try:
            with urllib.request.urlopen(req, timeout=30) as resp:
                return resp.read()
        except urllib.error.HTTPError as exc:
            if exc.code != 429:
                if exc.code < 500:
                    return None
                raise
            time.sleep(float(exc.headers.get("Retry-After") or 2 * (attempt + 1)))
    raise RateLimited(url)


def get_json(url: str, headers: dict | None = None):
    body = request(url, headers=headers)
    return json.loads(body) if body else None


def github_token() -> str:
    if token := os.environ.get("GITHUB_TOKEN"):
        return token
    result = subprocess.run(["gh", "auth", "token"], capture_output=True, text=True, check=True)
    return result.stdout.strip()


class GitHub:
    def __init__(self, token: str):
        self.headers = {"Authorization": f"Bearer {token}"}

    def json(self, path: str):
        return get_json(f"{GITHUB_URL}/{path}", self.headers)

    def file(self, repo: str, path: str) -> str:
        """Return a file from the repo's default branch, or "" if it is missing."""
        headers = {**self.headers, "Accept": "application/vnd.github.raw"}
        body = request(f"{GITHUB_URL}/repos/{ORG}/{repo}/contents/{path}", headers=headers)
        return body.decode(errors="replace") if body else ""

    def packaging_text(self, repo: str) -> str:
        return "\n".join(self.file(repo, path) for path in PACKAGING_FILES)

    def checkin_discussions(self) -> dict[str, str]:
        """Map lowercased check-in thread title to its URL."""
        query = """
        query($cursor: String) {
          repository(owner: "django-commons", name: "membership") {
            discussions(first: 100, after: $cursor, categoryId: "%s") {
              pageInfo { hasNextPage endCursor }
              nodes { title url }
            }
          }
        }""" % CHECKINS_CATEGORY_ID
        found, cursor = {}, None
        while True:
            payload = json.dumps({"query": query, "variables": {"cursor": cursor}}).encode()
            body = request(f"{GITHUB_URL}/graphql", data=payload, headers=self.headers)
            discussions = json.loads(body)["data"]["repository"]["discussions"]
            for node in discussions["nodes"]:
                found.setdefault(node["title"].strip().lower(), node["url"])
            if not discussions["pageInfo"]["hasNextPage"]:
                return found
            cursor = discussions["pageInfo"]["endCursor"]

    def private_vulnerability_reporting(self, repo: str) -> str:
        data = self.json(f"repos/{ORG}/{repo}/private-vulnerability-reporting")
        if data is None:
            return "Unknown"
        return "Yes" if data.get("enabled") else "No"


def pypi_package(github: GitHub, repo: str) -> tuple[str, dict | None]:
    """Return the PyPI name and metadata, trying the repo name and then its packaging files."""
    if data := get_json(f"{PYPI_URL}/pypi/{repo}/json"):
        return repo, data
    if match := PACKAGE_NAME_RE.search(github.packaging_text(repo)):
        name = match.group(1)
        if data := get_json(f"{PYPI_URL}/pypi/{name}/json"):
            return name, data
    return "", None


def package_roles(package: str) -> tuple[list[str], list[str]]:
    """Return (maintainers, owners). Owners that are PyPI organizations aren't listed."""
    if not package:
        return [], []
    body = xmlrpc.client.dumps((package,), "package_roles").encode()
    for attempt in range(10):
        response = request(f"{PYPI_URL}/pypi", data=body, headers={"Content-Type": "text/xml"})
        try:
            ((roles,), _) = xmlrpc.client.loads(response)
            break
        except xmlrpc.client.Fault as exc:
            # The XML-RPC API reports its rate limit as a fault, not a 429.
            if "TooManyRequests" not in exc.faultString:
                raise
            time.sleep(2 * (attempt + 1))
    else:
        raise RateLimited(f"package_roles {package}")
    maintainers = sorted((user for role, user in roles if role == "Maintainer"), key=str.lower)
    owners = sorted((user for role, user in roles if role == "Owner"), key=str.lower)
    return maintainers, owners


def rtd_slugs(repo: str, package: str, pypi: dict | None) -> tuple[list[str], list[str]]:
    """Return (slugs linked from PyPI, slugs guessed from the names)."""
    linked = []
    if pypi:
        info = pypi["info"]
        urls = [info.get("home_page") or "", info.get("docs_url") or ""]
        urls += (info.get("project_urls") or {}).values()
        linked = [slug.lower() for slug in RTD_SLUG_RE.findall(" ".join(urls))]
    guessed = [name for name in (repo, package) if name and name not in linked]
    return list(dict.fromkeys(linked)), list(dict.fromkeys(guessed))


def rtd_status(repo: str, package: str, pypi: dict | None) -> str:
    linked, guessed = rtd_slugs(repo, package, pypi)
    for slug in linked + guessed:
        project = get_json(f"{RTD_URL}/api/v3/projects/{slug}/")
        if not project:
            continue
        repo_url = (project.get("repository") or {}).get("url") or ""
        # A guessed slug may belong to an unrelated project.
        if slug in guessed and f"/{repo.lower()}" not in repo_url.lower():
            continue
        users = [user["username"] for user in project.get("users", [])]
        return "Yes" if RTD_ACCOUNT in users else f"No ({slug}: {', '.join(users)})"
    return "No RTD project found"


def max_version(regex: re.Pattern, text: str) -> str:
    versions = {(int(major), int(minor)) for major, minor in regex.findall(text)}
    return "%d.%d" % max(versions) if versions else ""


def classifiers(github: GitHub, repo: str, pypi: dict | None) -> str:
    text = "\n".join(pypi["info"].get("classifiers") or []) if pypi else ""
    if not DJANGO_RE.search(text) or not PYTHON_RE.search(text):
        # Some releases have no classifiers; the default branch may list them.
        text += "\n" + github.packaging_text(repo)
    return text


def project_row(github: GitHub, project: dict, discussions: dict[str, str]) -> list[str]:
    repo = project["name"]
    package, pypi = pypi_package(github, repo)
    maintainers, owners = package_roles(package)
    text = classifiers(github, repo, pypi)
    return [
        repo,
        package or "Not found",
        # One name per line within the spreadsheet cell.
        "\n".join(maintainers),
        "\n".join(owners),
        rtd_status(repo, package, pypi),
        discussions.get(repo.lower(), ""),
        max_version(DJANGO_RE, text),
        max_version(PYTHON_RE, text),
        github.private_vulnerability_reporting(repo),
        project.get("joined", ""),
    ]


def build_rows(github: GitHub) -> list[list[str]]:
    projects = build_projects()
    discussions = github.checkin_discussions()
    with ThreadPoolExecutor(max_workers=4) as pool:
        return list(pool.map(lambda p: project_row(github, p, discussions), projects))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--output", help="CSV file to write. Defaults to stdout.")
    args = parser.parse_args(argv)

    rows = build_rows(GitHub(github_token()))
    out = open(args.output, "w", newline="") if args.output else sys.stdout
    try:
        writer = csv.writer(out)
        writer.writerow(HEADER)
        writer.writerows(rows)
    finally:
        if args.output:
            out.close()
            print(f"Wrote {len(rows)} projects to {args.output}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
