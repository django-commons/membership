# New Project Onboarding Checklist (for admins)

Derived from Tim's onboarding walkthrough video:
https://www.youtube.com/watch?v=jIA3xcJT9AY

## Phase 1 — Evaluate & accept
- [ ] Maintainers agree to the transfer (check the JazzBand issue)
- [ ] New admins/maintainers identified
- [ ] Project has tests
- [ ] Project has documentation
- [ ] Project has adopted Django Commons' Code of Conduct (admins can create this for them)
- [ ] Repository requirements reviewed

## Phase 2 — Prep (before transfer)
- [ ] Post the welcome message on the issue
- [ ] Share the config block, customized for the identified people/teams
- [ ] Open a **release-workflow PR on the project repo** — switch it to the Django Commons
  `release.yaml`, migrate changelog/release notes, flip jazzband → django-commons, remove
  `twine`, update CoC if needed; link it to the issue and **review thoroughly** (the agent
  makes project-specific decisions you must verify)

## Phase 3 — Transfer in
- [ ] PyPI project transferred into the Django Commons PyPI org
- [ ] GitHub repo transferred into the Django Commons org
- [ ] Set up the PyPI **trusted publisher**: owner = `django-commons`, repo = project name,
  workflow = `release.yaml`, environment = `pypi` (do this before merging the Terraform so
  releases work on merge)

## Phase 4 — Terraform (this repo)
- [ ] Add the config block to `terraform/repositories.tfvars` (alphabetical — `w` after `v`),
  new branch, PR referencing the issue
- [ ] After the repo is in the org, (re)open the PR and review the Tofu plan — changes should
  be minimal; edit repo metadata to shrink the diff; confirm people→team swaps and that
  additions are the expected ones
- [ ] Merge → the `pypi` environment + admins-team reviewer get created automatically

## Phase 5 — Verify release
- [ ] readthedocs: invite `djangocommons@gmail.com` as maintainer
- [ ] Ask maintainers to cut a basic release to confirm the process works (approval gate blocks
  it until an admin approves)

## Phase 6 — Follow-up
- [ ] Add the project to the project check-ins doc
- [ ] Set a reminder to follow up
- [ ] Optionally create an Open Collective dashboard; ask admins to join
- [ ] At the 30-day mark, open a check-in discussion under *general commons discussions*
  (title = repo name), tag the project admins
