---
date: 2026-12-09
title: "Admins Meeting Notes: 2026-12-09"
description: "The public meeting notes from the Django Commons admin team."
author: Django Commons Admins
categories:
  - Meeting Notes
tags:
  - admins
attendees:
  - Ryan Cheley
  - Tim Schilling
  - Daniel Moran
apologies:
  - Daksh P. Jain
  - Tilda Udufo
  - Brian Kohan
---

## Actions

- Brian: Add to Best Practices suggested guidelines for releasing support for updated versions of Django / Python
- Brian: Look into ReadTheDocs domain hijacking for packages that don’t use RTD.
- Brian: Investigate [django-commons.org](http://django-commons.org) email address
- Tilda: Help with inbound project transfers
- [TBD]: Explore limited control for DNS records with django unicorn
- Ryan: Investigate Github Security Advisory notifications to alert admins to new reports being created
- ~~Tim: Update projects spreadsheet and do auditing of new projects~~
- Tim: Consider mentorship opportunities for GSoC and Djangonaut Space
- Daniel: Create bulk teams for members and project admins

## Agenda

- Who is posting public notes? Tim
- Transfers review
    - Need to create list of follow-up TODOs for new projects.
        - Auditing pypi
        - Starting discussion threads
        - Auditing Read the Docs
        - Enable private vulnerability reporting
        - List of max version of Django supported, then from there reach out to maintainers for their plan
            - Could go on projects spreadsheet
        - Tim will handle this if no other volunteers
    - Ryan: If someone wants help with their issues, let him know.
    - Daniel: If we see a lack of traction around transferring the entirety of the project, we may need to take PEP 541 for gaining access to PyPI.
        - Target Jan 18th-ish
- How to get notifications about security vulnerability reports as org admins
    - We didn’t get a notification for a particular project that had a report, so we’re likely missing some type of configuration.
    - [https://sethmlarson.dev/github-security-advisory-permissions-sustainability](https://sethmlarson.dev/github-security-advisory-permissions-sustainability)
    - GitHub docs: [https://blog.github.com/changelog/2026-11-20-security-advisory-permissions-are-now-generally-available/](https://blog.github.com/changelog/2026-11-20-security-advisory-permissions-are-now-generally-available/)
    - Ryan to investigate
- Creating bulk teams in github for mass communication
    - Members for all django team members
    - Project admins for all team admins
    - Daniel: Can we restrict this to to avoid abuse
        - If this becomes a problem, we can address it
- Projects that haven’t had a release in 9 months or more
    - Ryan created the GHA to create a comment in controls repo
    - [https://github.com/django-commons/controls/issues/120](https://github.com/django-commons/controls/issues/120)
    - Let’s wait until Tim completes the audit, then we can adjust these issues
    - Daniel: Can we update the github action to close an open issue if a release has occurred?
    - Tim: We should start a conversation with the maintainers about their goals/expectations since the project just transferred in and may have new maintainers.
- Djangonaut Space session 8
    - Starting up in March
    - Typically is about contributing code
        - We have github actions, tofu, our web site
        - Could also be about documentation
    - Could we find a way to help bring people into Django Commons?
        - This could serve as a pathway to becoming an admin
        - May need to restrict to Stars, to avoid people wanting to do pure code and be more open to community organizing
    - Go through controls issue, label as mentorship opportunities
- Google Summer of Code 2027 with Django
    - These need to be large-ish projects, 180-350 hours
    - They run 12-16 weeks
    - Look through controls issues to determine if we have a project open to them
    - Could make the mentorship meeting a part of the admin meetings
- Daksh’s ideas for creating more engagement
    - Central list of good first issues across all projects for letting people know where they can contribute easily
        - Would this encourage too many bots? Or how do we make sure these are used for people who want to mentor/guide other contributors
        - Can we structure things to encourage the human interaction
        - Can we extend this to include code reviews?
