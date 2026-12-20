# Status — #616 django-rest-knox

https://github.com/django-commons/membership/issues/616

**Overall: far along.** Main remaining blocker is the release workflow on the repo.

| Step | State |
|---|---|
| GitHub repo in org | ✅ `django-commons/django-rest-knox` exists |
| Terraform tfvars entry | ✅ merged (#649) |
| `pypi` environment + reviewer | ✅ `pypi` + `testpypi` environments exist (Terraform applied) |
| PyPI transfer/ownership | ✅ per issue checkboxes |
| **Release workflow on repo** | ❌ **missing** — repo only has `gh-pages.yml` and `test.yml`, no `release.yml` |
| PyPI trusted publisher | ⚠️ submitted PR [#402](https://github.com/django-commons/django-rest-knox/pull/402) |
| Code of Conduct adopted | ❌ unchecked |
| readthedocs | project doesn't use RTD (likely N/A — uses gh-pages) |
| Test release cut | ❌ not yet |
| Check-ins doc / 30-day discussion / follow-up | ❌ not yet |

## Still needed
1. Open & merge the release-workflow PR on the repo (the main blocker)
2. Finish the PyPI trusted-publisher config once `release.yaml` exists
3. Confirm Code of Conduct adoption
4. Ask the maintainer to cut a basic test release
5. Add to the check-ins doc + open the 30-day discussion + set a follow-up reminder
