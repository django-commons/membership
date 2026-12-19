"""Tests for project_status.py. Run with `just test`.

PyPI, Read the Docs and GitHub are replaced by a local HTTP server.
"""

from __future__ import annotations

import csv
import json
import os
import subprocess
import threading
import xmlrpc.client
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import pytest

import build_site_projects as bsp
import project_status as ps

TFVARS = """\
repositories = {
  "membership" = {
    description            = "Org repo."
    is_django_commons_repo = true
  }

  "django-alpha" = {
    description = "Alpha."
  }

  "django-beta" = {
    description = "Beta."
  }
}
"""


class FakeServer:
    """Serves canned responses keyed by (method, path).

    A list of responses is used in order, the last one repeating. A callable
    gets the request body. Unknown paths return 404.
    """

    def __init__(self):
        self.routes = {}
        self.unauthorized = []
        fake = self

        class Handler(BaseHTTPRequestHandler):
            def respond(self):
                body = self.rfile.read(int(self.headers.get("Content-Length") or 0))
                if self.path.startswith("/github/") and not self.headers.get("Authorization"):
                    fake.unauthorized.append(self.path)
                route = fake.routes.get((self.command, self.path), (404, ""))
                if callable(route):
                    route = route(body)
                elif isinstance(route, list):
                    route = route.pop(0) if len(route) > 1 else route[0]
                status, content, *headers = route
                if not isinstance(content, (str, bytes)):
                    content = json.dumps(content)
                if isinstance(content, str):
                    content = content.encode()
                self.send_response(status)
                for name, value in headers[0].items() if headers else ():
                    self.send_header(name, value)
                self.send_header("Content-Length", str(len(content)))
                self.end_headers()
                self.wfile.write(content)

            do_GET = do_POST = respond

            def log_message(self, *args):
                pass

        self.server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.url = f"http://127.0.0.1:{self.server.server_port}"
        threading.Thread(target=self.server.serve_forever, daemon=True).start()


@pytest.fixture(scope="module")
def server():
    fake = FakeServer()
    yield fake
    fake.server.shutdown()


@pytest.fixture
def services(server, monkeypatch):
    server.routes = {}
    server.unauthorized = []
    monkeypatch.setattr(ps, "PYPI_URL", f"{server.url}/pypi.org")
    monkeypatch.setattr(ps, "RTD_URL", f"{server.url}/rtd")
    monkeypatch.setattr(ps, "GITHUB_URL", f"{server.url}/github")
    monkeypatch.setenv("GITHUB_TOKEN", "test-token")
    return server


@pytest.fixture(scope="module")
def tfvars_repo(tmp_path_factory) -> Path:
    """A git repository whose only commit adds the projects on 2026-03-01."""
    root = tmp_path_factory.mktemp("repo")
    (root / "terraform").mkdir()
    (root / bsp.TFVARS).write_text(TFVARS)
    stamp = "2026-03-01T12:00:00+00:00"
    env = {
        **os.environ,
        "GIT_AUTHOR_NAME": "Test",
        "GIT_AUTHOR_EMAIL": "test@example.com",
        "GIT_COMMITTER_NAME": "Test",
        "GIT_COMMITTER_EMAIL": "test@example.com",
        "GIT_AUTHOR_DATE": stamp,
        "GIT_COMMITTER_DATE": stamp,
    }
    for args in (["init", "-q", "-b", "main"], ["add", "."], ["commit", "-q", "-m", "Add"]):
        subprocess.run(["git", *args], cwd=root, env=env, check=True, capture_output=True)
    return root


def roles(body: bytes):
    """PyPI's XML-RPC package_roles."""
    ((package,), method) = xmlrpc.client.loads(body)
    assert method == "package_roles"
    data = {
        "django-alpha": [["Owner", "olive"], ["Maintainer", "mia"], ["Owner", "Zed"], ["Owner", "abe"]],
        "beta-pkg": [["Owner", "bea"]],
    }[package]
    return 200, xmlrpc.client.dumps((data,), methodresponse=True)


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("Framework :: Django :: 4.2\nFramework :: Django :: 5.10\nFramework :: Django :: 5.2", "5.10"),
        ("Framework :: Django", ""),
        ("", ""),
    ],
)
def test_max_version(text, expected):
    assert ps.max_version(ps.DJANGO_RE, text) == expected


def test_main(services, tfvars_repo, monkeypatch, tmp_path):
    """django-alpha is found by its repo name; django-beta through its pyproject.toml."""
    monkeypatch.setattr(bsp, "REPO_ROOT", tfvars_repo)
    discussions = {
        "data": {
            "repository": {
                "discussions": {
                    "pageInfo": {"hasNextPage": False, "endCursor": None},
                    "nodes": [{"title": "Django-Alpha ", "url": "https://example.com/d/1"}],
                }
            }
        }
    }
    services.routes = {
        ("POST", "/github/graphql"): (200, discussions),
        ("POST", "/pypi.org/pypi"): roles,
        ("GET", "/pypi.org/pypi/django-alpha/json"): (
            200,
            {
                "info": {
                    "classifiers": [
                        "Framework :: Django :: 4.2",
                        "Framework :: Django :: 5.2",
                        "Programming Language :: Python :: 3.9",
                        "Programming Language :: Python :: 3.13",
                    ],
                    "project_urls": {"Documentation": "https://alpha-docs.readthedocs.io/en/latest/"},
                }
            },
        ),
        ("GET", "/rtd/api/v3/projects/alpha-docs/"): (
            200,
            {"users": [{"username": "olive"}, {"username": "djangocommons"}]},
        ),
        # Rate limited once, then answered.
        ("GET", "/github/repos/django-commons/django-alpha/private-vulnerability-reporting"): [
            (429, "", {"Retry-After": "0"}),
            (200, {"enabled": True}),
        ],
        ("GET", "/github/repos/django-commons/django-beta/contents/pyproject.toml"): (
            200,
            '[project]\nname = "beta-pkg"\nclassifiers = [\n'
            '  "Framework :: Django :: 5.0",\n  "Programming Language :: Python :: 3.12",\n]\n',
        ),
        ("GET", "/pypi.org/pypi/beta-pkg/json"): (200, {"info": {"classifiers": []}}),
        # Same slug as the repo but a different project, so it doesn't count.
        ("GET", "/rtd/api/v3/projects/django-beta/"): (
            200,
            {"repository": {"url": "https://github.com/someone/unrelated"}, "users": []},
        ),
        ("GET", "/github/repos/django-commons/django-beta/private-vulnerability-reporting"): (
            200,
            {"enabled": False},
        ),
    }
    output = tmp_path / "status.csv"

    assert ps.main(["--output", str(output)]) == 0

    with output.open(newline="") as f:
        rows = list(csv.reader(f))
    assert rows == [
        ps.HEADER,
        ["django-alpha", "django-alpha", "mia", "abe\nolive\nZed", "Yes", "https://example.com/d/1",
         "5.2", "3.13", "Yes", "2026-03-01"],
        ["django-beta", "beta-pkg", "", "bea", "No RTD project found", "",
         "5.0", "3.12", "No", "2026-03-01"],
    ]  # fmt: skip
    assert services.unauthorized == []


def test_rtd_not_transferred(services):
    services.routes = {
        ("GET", "/rtd/api/v3/projects/django-x/"): (
            200,
            {"repository": {"url": "https://github.com/django-commons/django-x"},
             "users": [{"username": "a"}, {"username": "b"}]},
        ),
    }  # fmt: skip
    assert ps.rtd_status("django-x", "django-x", None) == "No (django-x: a, b)"
